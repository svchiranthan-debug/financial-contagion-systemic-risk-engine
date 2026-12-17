"""
Unified Scenario Orchestration Service.

Composes ContagionEngine, ScenarioRunner, and MarketState into clean,
deterministic, frontend-ready payloads for the Systemic Risk Observatory.
"""

from decimal import Decimal
from typing import Dict, List, Optional
from sqlalchemy.orm import Session

from app.engine.assets import DEFAULT_ASSET_SPECS, DEFAULT_LIQUIDATION_PRIORITY
from app.engine.results import ContagionEventType
from app.engine.scenarios import ScenarioConfig, ScenarioRunner
from app.models.bank import Bank
from app.schemas.orchestration import (
    MultiScenarioComparisonRequest,
    MultiScenarioComparisonResponse,
    ScenarioComparisonItemSchema,
    ScenarioTimelineResponse,
    TimelineEventSchema,
    UnifiedBankSummarySchema,
    UnifiedScenarioConfigSchema,
    UnifiedScenarioResponse,
    UnifiedSystemSummarySchema,
)
from app.schemas.scenario import ScenarioRunRequest


class ScenarioOrchestrator:
    """
    Orchestration service composing existing contagion and analytics engines
    into unified frontend contracts without duplicating financial logic.
    """

    def __init__(self, db: Session) -> None:
        self.db = db

    def execute_unified_scenario(self, request: ScenarioRunRequest) -> UnifiedScenarioResponse:
        """
        Execute a contagion scenario and construct the complete unified response payload.
        """
        # Validate initial bank IDs
        existing_banks = (
            self.db.query(Bank)
            .filter(Bank.id.in_(request.initial_default_bank_ids))
            .all()
        )
        existing_ids = {b.id for b in existing_banks}
        missing_ids = [b_id for b_id in request.initial_default_bank_ids if b_id not in existing_ids]

        if missing_ids:
            raise ValueError(f"Initial default bank ID(s) not found: {missing_ids}")

        all_banks = self.db.query(Bank).all()
        total_system_capital = sum((b.capital for b in all_banks), Decimal("0.0000"))

        runner = ScenarioRunner.from_db(self.db)
        scenario_cfg = ScenarioConfig(
            name=request.scenario_name,
            initial_default_bank_ids=request.initial_default_bank_ids,
            description=request.description,
            capital_ratio_threshold=request.capital_ratio_threshold,
            recovery_rate_override=request.recovery_rate_override,
            liquidity_shock_ratio=request.liquidity_shock_ratio,
            market_impact_multiplier=request.market_impact_multiplier,
            capital_buffer_ratio=request.capital_buffer_ratio,
        )

        scenario_res = runner.run_scenario(scenario_cfg)
        cont_res = scenario_res.contagion_result

        # Total credit losses sum
        total_credit_loss = sum(
            (e.loss_amount for e in cont_res.events if e.event_type == ContagionEventType.COUNTERPARTY_LOSS),
            Decimal("0.0000"),
        )
        debtrank_score = (
            (cont_res.total_capital_loss / total_system_capital)
            if total_system_capital > Decimal("0.0000")
            else Decimal("0.0000")
        )

        # 1. Unified Scenario Config
        scenario_schema = UnifiedScenarioConfigSchema(
            scenario_name=request.scenario_name,
            initial_default_bank_ids=cont_res.initial_default_bank_ids,
            capital_ratio_threshold=cont_res.capital_ratio_threshold,
            recovery_rate_override=cont_res.recovery_rate_override,
            liquidity_shock_ratio=cont_res.liquidity_shock_ratio,
            capital_buffer_ratio=request.capital_buffer_ratio,
            market_impact_coefficient=DEFAULT_ASSET_SPECS[DEFAULT_LIQUIDATION_PRIORITY[0]].impact_coefficient * request.market_impact_multiplier,
            maximum_price_impact=DEFAULT_ASSET_SPECS[DEFAULT_LIQUIDATION_PRIORITY[0]].max_price_impact,
            liquidation_priority=[ac.value for ac in DEFAULT_LIQUIDATION_PRIORITY],
        )

        # 2. Unified System Summary
        system_summary_schema = UnifiedSystemSummarySchema(
            total_banks=cont_res.metrics.total_banks,
            defaulted_banks=cont_res.metrics.total_defaults,
            distressed_banks=cont_res.metrics.total_distressed,
            affected_banks=cont_res.metrics.affected_bank_count,
            propagation_rounds=cont_res.total_propagation_rounds,
            total_capital_loss=cont_res.total_capital_loss,
            total_credit_loss=total_credit_loss,
            total_liquidity_shortfall=cont_res.total_liquidity_shortfall,
            total_forced_sale_value=cont_res.total_forced_sale_value,
            total_realized_loss=cont_res.total_realized_loss,
            total_mark_to_market_loss=cont_res.total_mark_to_market_loss,
            debtrank_score=debtrank_score,
        )

        # 3. Bank Summaries (Sorted deterministically by bank_id)
        bank_summaries_list: List[UnifiedBankSummarySchema] = []
        for b_id, s in sorted(cont_res.bank_summaries.items(), key=lambda x: x[0]):
            # Sum bank specific credit losses
            b_credit_loss = sum(
                (e.loss_amount for e in cont_res.events if e.affected_bank_id == b_id and e.event_type == ContagionEventType.COUNTERPARTY_LOSS),
                Decimal("0.0000"),
            )
            # Sum bank specific shortfall and forced sales
            b_shortfall = sum(
                (e.loss_amount for e in cont_res.events if e.affected_bank_id == b_id and e.event_type == ContagionEventType.LIQUIDITY_SHORTFALL),
                Decimal("0.0000"),
            )
            b_sales = sum(
                (e.sale_amount for e in cont_res.events if e.affected_bank_id == b_id and e.event_type == ContagionEventType.FORCED_ASSET_SALE),
                Decimal("0.0000"),
            )

            bank_summaries_list.append(
                UnifiedBankSummarySchema(
                    bank_id=b_id,
                    bank_name=s.name,
                    initial_capital=s.initial_capital,
                    final_capital=s.final_capital,
                    initial_capital_ratio=s.initial_capital_ratio,
                    final_capital_ratio=s.final_capital_ratio,
                    credit_loss=b_credit_loss,
                    realized_loss=s.total_realized_loss,
                    mark_to_market_loss=s.total_mtm_loss,
                    liquidity_shortfall=b_shortfall,
                    forced_sale_value=b_sales,
                    final_status=s.final_status.value,
                    default_cause=s.default_cause.value,
                )
            )

        # 4. Event Timeline (Sorted deterministically by round_number, then original event index)
        timeline_list: List[TimelineEventSchema] = []
        for idx, e in enumerate(cont_res.events, start=1):
            p_before = e.price_before if e.price_before > Decimal("0.0000") else None
            p_after = e.price_after if e.price_after > Decimal("0.0000") else None

            timeline_list.append(
                TimelineEventSchema(
                    sequence_number=idx,
                    propagation_round=e.round_number,
                    event_type=e.event_type.value,
                    affected_bank_id=e.affected_bank_id,
                    affected_bank_name=e.affected_bank_name,
                    source_bank_id=e.failed_bank_id,
                    source_bank_name=e.failed_bank_name,
                    asset_type=e.asset_class.value if e.asset_class else None,
                    loss_amount=e.loss_amount,
                    sale_amount=e.sale_amount,
                    realized_loss=e.realized_loss,
                    mtm_loss=e.mtm_loss,
                    price_before=p_before,
                    price_after=p_after,
                    capital_before=e.capital_before,
                    capital_after=e.capital_after,
                    capital_ratio_after=e.capital_ratio_after,
                    resulting_status=e.resulting_status.value,
                    default_cause=e.default_cause.value,
                    reason=e.reason,
                )
            )

        return UnifiedScenarioResponse(
            scenario=scenario_schema,
            system_summary=system_summary_schema,
            bank_summaries=bank_summaries_list,
            timeline=timeline_list,
        )

    def compare_scenarios(self, request: MultiScenarioComparisonRequest) -> MultiScenarioComparisonResponse:
        """
        Execute multiple independent scenarios and format comparison rows for frontend charts.
        """
        comparisons: List[ScenarioComparisonItemSchema] = []

        for sc_req in request.scenarios:
            unified_res = self.execute_unified_scenario(sc_req)
            summ = unified_res.system_summary
            cfg = unified_res.scenario

            comparisons.append(
                ScenarioComparisonItemSchema(
                    scenario_name=cfg.scenario_name,
                    initial_default_bank_ids=cfg.initial_default_bank_ids,
                    liquidity_shock_ratio=cfg.liquidity_shock_ratio,
                    capital_buffer_ratio=cfg.capital_buffer_ratio,
                    default_count=summ.defaulted_banks,
                    distressed_count=summ.distressed_banks,
                    affected_count=summ.affected_banks,
                    propagation_rounds=summ.propagation_rounds,
                    total_capital_loss=summ.total_capital_loss,
                    credit_loss=summ.total_credit_loss,
                    liquidity_shortfall=summ.total_liquidity_shortfall,
                    forced_sale_value=summ.total_forced_sale_value,
                    realized_loss=summ.total_realized_loss,
                    mtm_loss=summ.total_mark_to_market_loss,
                    debtrank_score=summ.debtrank_score,
                )
            )

        return MultiScenarioComparisonResponse(comparisons=comparisons)

    def extract_timeline(self, request: ScenarioRunRequest) -> ScenarioTimelineResponse:
        """
        Extract only the chronological event timeline for a scenario.
        """
        unified_res = self.execute_unified_scenario(request)
        return ScenarioTimelineResponse(
            scenario_name=unified_res.scenario.scenario_name,
            total_events=len(unified_res.timeline),
            events=unified_res.timeline,
        )
