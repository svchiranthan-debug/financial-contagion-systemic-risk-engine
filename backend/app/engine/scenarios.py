"""
Scenario and Stress Testing orchestration layer.

Encapsulates shock definitions, parameter overrides, comparison analysis,
and multi-scenario parameter sweeps across credit and liquidity contagion channels.
"""

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional, Sequence, Union
import uuid
from sqlalchemy.orm import Session

from app.engine.assets import AssetClass
from app.engine.contagion import DEFAULT_CAPITAL_RATIO_THRESHOLD, ContagionEngine
from app.engine.results import ContagionResult, SystemicMetrics
from app.models.bank import Bank
from app.models.exposure import Exposure


@dataclass
class ScenarioConfig:
    """
    Specification of a systemic shock scenario.
    """
    name: str
    initial_default_bank_ids: List[int]
    scenario_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    description: Optional[str] = None
    capital_ratio_threshold: Decimal = DEFAULT_CAPITAL_RATIO_THRESHOLD
    recovery_rate_override: Optional[Decimal] = None
    liquidity_shock_ratio: Decimal = Decimal("0.0000")
    market_impact_multiplier: Decimal = Decimal("1.0000")
    capital_buffer_ratio: Decimal = Decimal("0.0000")
    asset_holdings_override: Optional[Dict[int, Dict[AssetClass, Decimal]]] = None


@dataclass
class ScenarioResult:
    """
    Execution outcome of a specific scenario run.
    """
    scenario: ScenarioConfig
    contagion_result: ContagionResult

    @property
    def metrics(self) -> SystemicMetrics:
        """Forward systemic impact metrics."""
        return self.contagion_result.metrics

    def format_report(self) -> str:
        """Generate human-readable report."""
        return self.contagion_result.format_report()


@dataclass
class ScenarioComparisonResult:
    """
    Comparative delta quantifying systemic risk impact between two scenarios.
    """
    scenario_a_name: str
    scenario_b_name: str
    scenario_a_recovery_rate: Optional[Decimal]
    scenario_b_recovery_rate: Optional[Decimal]
    incremental_capital_loss: Decimal
    additional_defaults: int
    additional_distressed: int
    scenario_a_defaulted_ids: List[int]
    scenario_b_defaulted_ids: List[int]
    newly_defaulted_in_b_ids: List[int]
    newly_distressed_in_b_ids: List[int]

    def format_comparison(self) -> str:
        """Format an ASCII comparison breakdown between Scenario A and B."""
        lines = [
            "==================================================================",
            "               SCENARIO STRESS COMPARISON REPORT                  ",
            "==================================================================",
            f"Baseline Scenario (A)   : {self.scenario_a_name} (Rec: {self.scenario_a_recovery_rate})",
            f"Stressed Scenario (B)   : {self.scenario_b_name} (Rec: {self.scenario_b_recovery_rate})",
            "------------------------------------------------------------------",
            f"Incremental Capital Loss: ₹{self.incremental_capital_loss:+.2f} Cr",
            f"Additional Defaults     : {self.additional_defaults:+d} (Newly defaulted in B: {self.newly_defaulted_in_b_ids})",
            f"Additional Distressed   : {self.additional_distressed:+d} (Newly distressed in B: {self.newly_distressed_in_b_ids})",
            f"Baseline Defaults (A)   : {self.scenario_a_defaulted_ids}",
            f"Stressed Defaults (B)   : {self.scenario_b_defaulted_ids}",
            "==================================================================",
        ]
        return "\n".join(lines)


@dataclass
class StressMatrixRow:
    """
    Single row in a recovery rate parameter sweep.
    """
    scenario_name: str
    recovery_rate: Decimal
    total_defaults: int
    total_distressed: int
    total_capital_loss: Decimal
    propagation_rounds: int
    default_rate: Decimal
    defaulted_bank_ids: List[int]
    distressed_bank_ids: List[int]


@dataclass
class StressTestMatrixResult:
    """
    Multi-scenario evaluation across a spectrum of recovery rates.
    """
    base_scenario_name: str
    initial_default_bank_ids: List[int]
    rows: List[StressMatrixRow]

    def format_table(self) -> str:
        """Generate a formatted ASCII comparison table for the recovery rate stress matrix."""
        lines = [
            "==========================================================================================",
            "                           STRESS TEST RECOVERY RATE MATRIX                               ",
            "==========================================================================================",
            f"Base Scenario : {self.base_scenario_name}",
            f"Initial Shock : Bank IDs {self.initial_default_bank_ids}",
            "------------------------------------------------------------------------------------------",
            f"{'Recovery':<10} | {'Defaults':<10} | {'Distressed':<12} | {'Capital Loss':<16} | {'Rounds':<8} | {'Default Rate':<12}",
            "------------------------------------------------------------------------------------------",
        ]
        for r in self.rows:
            rec_pct = f"{r.recovery_rate * 100:.1f}%"
            loss_str = f"₹{r.total_capital_loss:.2f} Cr"
            def_rate_str = f"{r.default_rate * 100:.1f}%"
            lines.append(
                f"{rec_pct:<10} | {r.total_defaults:<10} | {r.total_distressed:<12} | {loss_str:<16} | {r.propagation_rounds:<8} | {def_rate_str:<12}"
            )
        lines.append("==========================================================================================")
        return "\n".join(lines)


@dataclass
class LiquidityStressMatrixRow:
    """
    Single row in a liquidity shock parameter sweep.
    """
    scenario_name: str
    liquidity_shock_ratio: Decimal
    total_defaults: int
    total_distressed: int
    total_capital_loss: Decimal
    total_liquidity_shortfall: Decimal
    total_forced_sale_value: Decimal
    total_mark_to_market_loss: Decimal
    propagation_rounds: int
    default_rate: Decimal
    defaulted_bank_ids: List[int]


@dataclass
class LiquidityStressTestMatrixResult:
    """
    Multi-scenario evaluation across a spectrum of liquidity shock outflow ratios.
    """
    base_scenario_name: str
    initial_default_bank_ids: List[int]
    rows: List[LiquidityStressMatrixRow]

    def format_table(self) -> str:
        """Generate a formatted ASCII comparison table for the liquidity stress matrix."""
        lines = [
            "==================================================================================================================",
            "                                   LIQUIDITY STRESS & FIRE-SALE MATRIX                                            ",
            "==================================================================================================================",
            f"Base Scenario : {self.base_scenario_name}",
            f"Initial Shock : Bank IDs {self.initial_default_bank_ids}",
            "------------------------------------------------------------------------------------------------------------------",
            f"{'Liq Shock':<10} | {'Defaults':<10} | {'Shortfall':<14} | {'Forced Sales':<14} | {'MTM Loss':<14} | {'Total Loss':<16} | {'Rounds':<8}",
            "------------------------------------------------------------------------------------------------------------------",
        ]
        for r in self.rows:
            shock_pct = f"{r.liquidity_shock_ratio * 100:.1f}%"
            shortfall_str = f"₹{r.total_liquidity_shortfall:.2f} Cr"
            sales_str = f"₹{r.total_forced_sale_value:.2f} Cr"
            mtm_str = f"₹{r.total_mark_to_market_loss:.2f} Cr"
            loss_str = f"₹{r.total_capital_loss:.2f} Cr"
            lines.append(
                f"{shock_pct:<10} | {r.total_defaults:<10} | {shortfall_str:<14} | {sales_str:<14} | {mtm_str:<14} | {loss_str:<16} | {r.propagation_rounds:<8}"
            )
        lines.append("==================================================================================================================")
        return "\n".join(lines)


class ScenarioRunner:
    """
    High-level orchestrator for executing, comparing, and parameter-sweeping
    systemic contagion scenarios over an isolated ContagionEngine.
    """

    def __init__(self, engine: ContagionEngine) -> None:
        self.engine = engine

    @classmethod
    def from_db(cls, db: Session) -> "ScenarioRunner":
        """Factory initializing a ScenarioRunner from active database entities."""
        banks = db.query(Bank).all()
        exposures = db.query(Exposure).all()
        engine = ContagionEngine(banks=banks, exposures=exposures)
        return cls(engine=engine)

    def run_scenario(self, scenario: ScenarioConfig) -> ScenarioResult:
        """Execute a single scenario configuration and return ScenarioResult."""
        contagion_result = self.engine.propagate(
            initial_default_bank_ids=scenario.initial_default_bank_ids,
            capital_ratio_threshold=scenario.capital_ratio_threshold,
            recovery_rate_override=scenario.recovery_rate_override,
            liquidity_shock_ratio=scenario.liquidity_shock_ratio,
            market_impact_multiplier=scenario.market_impact_multiplier,
            capital_buffer_ratio=scenario.capital_buffer_ratio,
            asset_holdings_override=scenario.asset_holdings_override,
        )
        return ScenarioResult(
            scenario=scenario,
            contagion_result=contagion_result,
        )

    def run_stress_matrix(
        self,
        initial_default_bank_ids: Union[int, Sequence[int]],
        recovery_rates: Sequence[Decimal],
        capital_ratio_threshold: Decimal = DEFAULT_CAPITAL_RATIO_THRESHOLD,
        base_name: str = "Recovery Stress Test",
    ) -> StressTestMatrixResult:
        """
        Run a deterministic parameter sweep across specified recovery rates.
        """
        if isinstance(initial_default_bank_ids, int):
            init_ids = [initial_default_bank_ids]
        else:
            init_ids = list(dict.fromkeys(initial_default_bank_ids))

        rows: List[StressMatrixRow] = []

        for rec_rate in recovery_rates:
            sc_name = f"{base_name} (Rec: {rec_rate * 100:.1f}%)"
            scenario = ScenarioConfig(
                name=sc_name,
                initial_default_bank_ids=init_ids,
                capital_ratio_threshold=capital_ratio_threshold,
                recovery_rate_override=rec_rate,
            )
            res = self.run_scenario(scenario)
            metrics = res.metrics
            rows.append(
                StressMatrixRow(
                    scenario_name=sc_name,
                    recovery_rate=rec_rate,
                    total_defaults=metrics.total_defaults,
                    total_distressed=metrics.total_distressed,
                    total_capital_loss=metrics.total_capital_loss,
                    propagation_rounds=metrics.propagation_depth,
                    default_rate=metrics.default_rate,
                    defaulted_bank_ids=res.contagion_result.defaulted_bank_ids,
                    distressed_bank_ids=res.contagion_result.distressed_bank_ids,
                )
            )

        return StressTestMatrixResult(
            base_scenario_name=base_name,
            initial_default_bank_ids=init_ids,
            rows=rows,
        )

    def run_liquidity_stress_matrix(
        self,
        initial_default_bank_ids: Union[int, Sequence[int]],
        liquidity_shock_ratios: Sequence[Decimal],
        capital_ratio_threshold: Decimal = DEFAULT_CAPITAL_RATIO_THRESHOLD,
        recovery_rate_override: Optional[Decimal] = None,
        market_impact_multiplier: Decimal = Decimal("1.0000"),
        base_name: str = "Liquidity Stress Test",
    ) -> LiquidityStressTestMatrixResult:
        """
        Run a deterministic parameter sweep across specified liquidity shock ratios.
        """
        if isinstance(initial_default_bank_ids, int):
            init_ids = [initial_default_bank_ids]
        else:
            init_ids = list(dict.fromkeys(initial_default_bank_ids))

        rows: List[LiquidityStressMatrixRow] = []

        for shock in liquidity_shock_ratios:
            sc_name = f"{base_name} (Shock: {shock * 100:.1f}%)"
            scenario = ScenarioConfig(
                name=sc_name,
                initial_default_bank_ids=init_ids,
                capital_ratio_threshold=capital_ratio_threshold,
                recovery_rate_override=recovery_rate_override,
                liquidity_shock_ratio=shock,
                market_impact_multiplier=market_impact_multiplier,
            )
            res = self.run_scenario(scenario)
            metrics = res.metrics
            rows.append(
                LiquidityStressMatrixRow(
                    scenario_name=sc_name,
                    liquidity_shock_ratio=shock,
                    total_defaults=metrics.total_defaults,
                    total_distressed=metrics.total_distressed,
                    total_capital_loss=metrics.total_capital_loss,
                    total_liquidity_shortfall=metrics.total_liquidity_shortfall,
                    total_forced_sale_value=metrics.total_forced_sale_value,
                    total_mark_to_market_loss=metrics.total_mark_to_market_loss,
                    propagation_rounds=metrics.propagation_depth,
                    default_rate=metrics.default_rate,
                    defaulted_bank_ids=res.contagion_result.defaulted_bank_ids,
                )
            )

        return LiquidityStressTestMatrixResult(
            base_scenario_name=base_name,
            initial_default_bank_ids=init_ids,
            rows=rows,
        )

    def compare(
        self,
        scenario_a: ScenarioConfig,
        scenario_b: ScenarioConfig,
    ) -> ScenarioComparisonResult:
        """
        Compare outcomes between Scenario A and Scenario B.
        """
        res_a = self.run_scenario(scenario_a)
        res_b = self.run_scenario(scenario_b)

        set_a_def = set(res_a.contagion_result.defaulted_bank_ids)
        set_b_def = set(res_b.contagion_result.defaulted_bank_ids)
        set_a_dist = set(res_a.contagion_result.distressed_bank_ids)
        set_b_dist = set(res_b.contagion_result.distressed_bank_ids)

        newly_def_in_b = sorted(list(set_b_def - set_a_def))
        newly_dist_in_b = sorted(list(set_b_dist - set_a_dist))

        return ScenarioComparisonResult(
            scenario_a_name=scenario_a.name,
            scenario_b_name=scenario_b.name,
            scenario_a_recovery_rate=scenario_a.recovery_rate_override,
            scenario_b_recovery_rate=scenario_b.recovery_rate_override,
            incremental_capital_loss=res_b.metrics.total_capital_loss - res_a.metrics.total_capital_loss,
            additional_defaults=res_b.metrics.total_defaults - res_a.metrics.total_defaults,
            additional_distressed=res_b.metrics.total_distressed - res_a.metrics.total_distressed,
            scenario_a_defaulted_ids=res_a.contagion_result.defaulted_bank_ids,
            scenario_b_defaulted_ids=res_b.contagion_result.defaulted_bank_ids,
            newly_defaulted_in_b_ids=newly_def_in_b,
            newly_distressed_in_b_ids=newly_dist_in_b,
        )
