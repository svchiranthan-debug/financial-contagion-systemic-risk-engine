"""
Pydantic schemas for Frontend-Ready Unified Scenario Orchestration, Comparison, and Timeline APIs.
"""

from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field

from app.schemas.scenario import ScenarioRunRequest


class UnifiedScenarioConfigSchema(BaseModel):
    """Configuration specification for the executed scenario."""
    scenario_name: str
    initial_default_bank_ids: List[int]
    capital_ratio_threshold: Decimal
    recovery_rate_override: Optional[Decimal] = None
    liquidity_shock_ratio: Decimal
    capital_buffer_ratio: Decimal = Decimal("0.0000")
    market_impact_coefficient: Decimal
    maximum_price_impact: Decimal
    liquidation_priority: List[str]

    model_config = ConfigDict(from_attributes=True)


class UnifiedSystemSummarySchema(BaseModel):
    """Aggregate macroprudential systemic impact metrics."""
    total_banks: int
    defaulted_banks: int
    distressed_banks: int
    affected_banks: int
    propagation_rounds: int
    total_capital_loss: Decimal
    total_credit_loss: Decimal
    total_liquidity_shortfall: Decimal
    total_forced_sale_value: Decimal
    total_realized_loss: Decimal
    total_mark_to_market_loss: Decimal
    debtrank_score: Decimal

    model_config = ConfigDict(from_attributes=True)


class UnifiedBankSummarySchema(BaseModel):
    """Bank-by-bank ledger balance sheet outcome."""
    bank_id: int
    bank_name: str
    initial_capital: Decimal
    final_capital: Decimal
    initial_capital_ratio: Decimal
    final_capital_ratio: Decimal
    credit_loss: Decimal
    realized_loss: Decimal
    mark_to_market_loss: Decimal
    liquidity_shortfall: Decimal
    forced_sale_value: Decimal
    final_status: str
    default_cause: str

    model_config = ConfigDict(from_attributes=True)


class TimelineEventSchema(BaseModel):
    """Chronologically sequenced granular contagion event."""
    sequence_number: int
    propagation_round: int
    event_type: str
    affected_bank_id: int
    affected_bank_name: str
    source_bank_id: Optional[int] = None
    source_bank_name: Optional[str] = None
    asset_type: Optional[str] = None
    loss_amount: Decimal = Decimal("0.0000")
    sale_amount: Decimal = Decimal("0.0000")
    realized_loss: Decimal = Decimal("0.0000")
    mtm_loss: Decimal = Decimal("0.0000")
    price_before: Optional[Decimal] = None
    price_after: Optional[Decimal] = None
    capital_before: Decimal
    capital_after: Decimal
    capital_ratio_after: Decimal
    resulting_status: str
    default_cause: str
    reason: str

    model_config = ConfigDict(from_attributes=True)


class UnifiedScenarioResponse(BaseModel):
    """Complete frontend-ready scenario analysis payload."""
    scenario: UnifiedScenarioConfigSchema
    system_summary: UnifiedSystemSummarySchema
    bank_summaries: List[UnifiedBankSummarySchema]
    timeline: List[TimelineEventSchema]


class MultiScenarioComparisonRequest(BaseModel):
    """Request schema for executing and comparing multiple scenarios."""
    scenarios: List[ScenarioRunRequest] = Field(
        ...,
        min_length=1,
        description="List of scenario configurations to evaluate and compare",
    )


class ScenarioComparisonItemSchema(BaseModel):
    """High-level comparative metrics for one scenario run."""
    scenario_name: str
    initial_default_bank_ids: List[int]
    liquidity_shock_ratio: Decimal
    capital_buffer_ratio: Decimal = Decimal("0.0000")
    default_count: int
    distressed_count: int
    affected_count: int
    propagation_rounds: int
    total_capital_loss: Decimal
    credit_loss: Decimal
    liquidity_shortfall: Decimal
    forced_sale_value: Decimal
    realized_loss: Decimal
    mtm_loss: Decimal
    debtrank_score: Decimal

    model_config = ConfigDict(from_attributes=True)


class MultiScenarioComparisonResponse(BaseModel):
    """Response payload for multi-scenario comparison."""
    comparisons: List[ScenarioComparisonItemSchema]


class ScenarioTimelineResponse(BaseModel):
    """Response payload containing only the chronological event stream."""
    scenario_name: str
    total_events: int
    events: List[TimelineEventSchema]
