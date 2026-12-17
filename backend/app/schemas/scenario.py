"""
Pydantic validation schemas for Scenarios, Liquidity Stress, and Fire-Sale APIs.
"""

from decimal import Decimal
from typing import Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field

from app.engine.assets import AssetClass
from app.engine.results import ContagionEventType, DefaultCause
from app.models.bank import BankStatus


class ScenarioRunRequest(BaseModel):
    """Request schema for executing a contagion scenario."""
    initial_default_bank_ids: List[int] = Field(
        ...,
        min_length=1,
        description="List of bank IDs that default initially as exogenous trigger shock",
    )
    scenario_name: str = Field(
        default="Ad-hoc Contagion Scenario",
        max_length=255,
        description="Human-readable scenario title",
    )
    capital_ratio_threshold: Decimal = Field(
        default=Decimal("0.0800"),
        gt=Decimal("0.0"),
        le=Decimal("1.0"),
        description="Regulatory capital adequacy threshold (e.g. 0.08 for 8%)",
    )
    recovery_rate_override: Optional[Decimal] = Field(
        default=None,
        ge=Decimal("0.0"),
        le=Decimal("1.0"),
        description="Optional global recovery rate applied across all exposures (0.0 to 1.0)",
    )
    liquidity_shock_ratio: Decimal = Field(
        default=Decimal("0.0000"),
        ge=Decimal("0.0"),
        le=Decimal("1.0"),
        description="Immediate liquidity outflow requirement as a fraction of short-term liabilities (0.0 to 1.0)",
    )
    market_impact_multiplier: Decimal = Field(
        default=Decimal("1.0000"),
        ge=Decimal("0.0"),
        le=Decimal("10.0"),
        description="Multiplier adjusting fire-sale market price impact sensitivity",
    )
    capital_buffer_ratio: Decimal = Field(
        default=Decimal("0.0000"),
        ge=Decimal("0.0"),
        le=Decimal("1.0"),
        description="Optional proportional capital buffer augmenting initial equity (0.0 to 1.0)",
    )
    description: Optional[str] = Field(
        default=None,
        description="Optional context or description of the stress scenario",
    )


class SystemicMetricsSchema(BaseModel):
    """Systemic risk and liquidity impact metrics."""
    total_banks: int
    total_defaults: int
    total_distressed: int
    total_capital_loss: Decimal
    propagation_depth: int
    affected_bank_count: int
    default_rate: Decimal
    distressed_rate: Decimal
    affected_rate: Decimal
    liquidity_stressed_bank_count: int = 0
    fire_sale_bank_count: int = 0
    market_affected_bank_count: int = 0
    total_liquidity_shortfall: Decimal = Decimal("0.0000")
    total_forced_sale_value: Decimal = Decimal("0.0000")
    total_realized_loss: Decimal = Decimal("0.0000")
    total_mark_to_market_loss: Decimal = Decimal("0.0000")

    model_config = ConfigDict(from_attributes=True)


class ContagionEventSchema(BaseModel):
    """Granular loss transmission and fire-sale event schema."""
    round_number: int
    affected_bank_id: int
    affected_bank_name: str
    event_type: ContagionEventType
    failed_bank_id: Optional[int] = None
    failed_bank_name: Optional[str] = None
    exposure_amount: Decimal = Decimal("0.0000")
    recovery_rate: Decimal = Decimal("0.0000")
    loss_amount: Decimal = Decimal("0.0000")
    capital_before: Decimal = Decimal("0.0000")
    capital_after: Decimal = Decimal("0.0000")
    capital_ratio_after: Decimal = Decimal("0.0000")
    resulting_status: BankStatus
    reason: str = ""
    default_cause: DefaultCause = DefaultCause.NOT_APPLICABLE
    asset_class: Optional[AssetClass] = None
    sale_amount: Decimal = Decimal("0.0000")
    price_before: Decimal = Decimal("0.0000")
    price_after: Decimal = Decimal("0.0000")
    realized_loss: Decimal = Decimal("0.0000")
    mtm_loss: Decimal = Decimal("0.0000")

    model_config = ConfigDict(from_attributes=True)


class BankContagionSummarySchema(BaseModel):
    """Institution outcome balance sheet summary."""
    bank_id: int
    name: str
    initial_capital: Decimal
    final_capital: Decimal
    initial_capital_ratio: Decimal
    final_capital_ratio: Decimal
    initial_status: BankStatus
    final_status: BankStatus
    total_loss_absorbed: Decimal
    default_round: Optional[int] = None
    default_cause: DefaultCause
    total_realized_loss: Decimal = Decimal("0.0000")
    total_mtm_loss: Decimal = Decimal("0.0000")
    remaining_cash: Decimal = Decimal("0.0000")
    final_asset_holdings: Dict[str, Decimal] = Field(default_factory=dict)

    model_config = ConfigDict(from_attributes=True)


class ScenarioResponse(BaseModel):
    """Response schema for executed contagion scenario."""
    scenario_id: str
    scenario_name: str
    initial_default_bank_ids: List[int]
    capital_ratio_threshold: Decimal
    recovery_rate_override: Optional[Decimal]
    liquidity_shock_ratio: Decimal
    total_propagation_rounds: int
    defaulted_bank_ids: List[int]
    distressed_bank_ids: List[int]
    total_capital_loss: Decimal
    total_liquidity_shortfall: Decimal
    total_forced_sale_value: Decimal
    total_realized_loss: Decimal
    total_mark_to_market_loss: Decimal
    final_asset_prices: Dict[str, Decimal]
    metrics: SystemicMetricsSchema
    events: List[ContagionEventSchema]
    bank_summaries: Dict[str, BankContagionSummarySchema]


class RecoveryRateStressTestRequest(BaseModel):
    """Request schema for recovery rate parameter sweep."""
    initial_default_bank_ids: List[int] = Field(
        ...,
        min_length=1,
        description="Bank IDs initiating the shock",
    )
    recovery_rates: List[Decimal] = Field(
        ...,
        min_length=1,
        description="List of recovery rates to evaluate (e.g. [0.50, 0.20, 0.05, 0.00])",
    )
    capital_ratio_threshold: Decimal = Field(
        default=Decimal("0.0800"),
        gt=Decimal("0.0"),
        le=Decimal("1.0"),
        description="Default solvency threshold",
    )
    scenario_name: str = Field(
        default="Recovery Rate Stress Test",
        max_length=255,
    )


class StressMatrixRowSchema(BaseModel):
    """Row in recovery rate stress testing matrix."""
    scenario_name: str
    recovery_rate: Decimal
    total_defaults: int
    total_distressed: int
    total_capital_loss: Decimal
    propagation_rounds: int
    default_rate: Decimal
    defaulted_bank_ids: List[int]
    distressed_bank_ids: List[int]

    model_config = ConfigDict(from_attributes=True)


class RecoveryRateStressTestResponse(BaseModel):
    """Response schema for recovery rate stress testing matrix."""
    base_scenario_name: str
    initial_default_bank_ids: List[int]
    rows: List[StressMatrixRowSchema]


class LiquidityStressTestRequest(BaseModel):
    """Request schema for liquidity shock parameter sweep."""
    initial_default_bank_ids: List[int] = Field(
        ...,
        min_length=1,
        description="Bank IDs initiating the shock",
    )
    liquidity_shock_ratios: List[Decimal] = Field(
        ...,
        min_length=1,
        description="List of liquidity shock outflow ratios to evaluate (e.g. [0.0, 0.10, 0.20, 0.30, 0.40])",
    )
    capital_ratio_threshold: Decimal = Field(
        default=Decimal("0.0800"),
        gt=Decimal("0.0"),
        le=Decimal("1.0"),
    )
    recovery_rate_override: Optional[Decimal] = Field(
        default=None,
        ge=Decimal("0.0"),
        le=Decimal("1.0"),
    )
    scenario_name: str = Field(
        default="Liquidity Stress Test",
        max_length=255,
    )


class LiquidityStressMatrixRowSchema(BaseModel):
    """Row in liquidity stress testing matrix."""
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

    model_config = ConfigDict(from_attributes=True)


class LiquidityStressTestResponse(BaseModel):
    """Response schema for liquidity stress testing matrix."""
    base_scenario_name: str
    initial_default_bank_ids: List[int]
    rows: List[LiquidityStressMatrixRowSchema]
