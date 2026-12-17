"""
Pydantic validation schemas for Systemic Risk Analytics and Rankings APIs.
"""

from decimal import Decimal
from typing import Dict, List, Optional, Union
from pydantic import BaseModel, ConfigDict, Field


class NetworkCentralitySchema(BaseModel):
    """Network centrality metrics for an institution."""
    bank_id: int
    bank_name: str
    in_degree: int
    out_degree: int
    weighted_in_degree: Decimal
    weighted_out_degree: Decimal
    pagerank: float
    betweenness_centrality: float

    model_config = ConfigDict(from_attributes=True)


class ExposureConcentrationSchema(BaseModel):
    """Counterparty exposure concentration and leverage ratios."""
    bank_id: int
    bank_name: str
    total_outgoing_exposure: Decimal
    total_incoming_exposure: Decimal
    largest_counterparty_exposure: Decimal
    largest_counterparty_id: Optional[int] = None
    largest_counterparty_name: Optional[str] = None
    largest_exposure_to_capital: Decimal
    largest_exposure_to_assets: Decimal
    outgoing_exposure_to_capital: Decimal
    incoming_exposure_to_capital: Decimal

    model_config = ConfigDict(from_attributes=True)


class BankFailureImpactSchema(BaseModel):
    """Simulated systemic fallout triggered if a bank suffers initial exogenous default."""
    trigger_bank_id: int
    trigger_bank_name: str
    liquidity_shock_ratio: Decimal
    additional_defaults: int
    distressed_count: int
    affected_bank_count: int
    total_capital_loss_caused: Decimal
    credit_loss_caused: Decimal
    realized_loss_caused: Decimal
    mtm_loss_caused: Decimal
    forced_sales_caused: Decimal
    propagation_depth: int
    debtrank_score: Decimal
    credit_contribution_pct: Decimal
    liquidity_contribution_pct: Decimal
    defaulted_bank_ids: List[int]
    distressed_bank_ids: List[int]

    model_config = ConfigDict(from_attributes=True)


class BankSystemicProfileSchema(BaseModel):
    """Comprehensive systemic risk profile for an institution."""
    bank_id: int
    bank_name: str
    capital: Decimal
    capital_ratio: Decimal
    total_assets: Decimal
    total_liabilities: Decimal
    centrality: NetworkCentralitySchema
    concentration: ExposureConcentrationSchema
    failure_impact: BankFailureImpactSchema

    model_config = ConfigDict(from_attributes=True)


class SystemWideAnalyticsResponse(BaseModel):
    """System-wide aggregate network metrics and institutional profiles."""
    total_banks: int
    total_exposures: int
    total_capital: Decimal
    total_assets: Decimal
    total_network_exposure: Decimal
    average_capital_ratio: Decimal
    profiles: Dict[str, BankSystemicProfileSchema]


class RankedBankItemSchema(BaseModel):
    """Single institution entry in a specialized systemic importance ranking table."""
    rank: int
    bank_id: int
    bank_name: str
    metric_value: Union[Decimal, float]
    formatted_metric: str
    context_note: str

    model_config = ConfigDict(from_attributes=True)


class SystemicRankingsResponse(BaseModel):
    """Rankings across Centrality, Exposure Concentration, and Failure Impact dimensions."""
    centrality_ranking: List[RankedBankItemSchema]
    concentration_ranking: List[RankedBankItemSchema]
    failure_impact_ranking: List[RankedBankItemSchema]


class FailureImpactRequest(BaseModel):
    """Request schema for evaluating single-bank failure impact."""
    bank_id: int = Field(..., description="Bank ID to simulate initial exogenous default for")
    liquidity_shock_ratio: Decimal = Field(
        default=Decimal("0.0000"),
        ge=Decimal("0.0"),
        le=Decimal("1.0"),
        description="Optional liquidity outflow shock ratio (0.0 to 1.0)",
    )
    recovery_rate_override: Optional[Decimal] = Field(
        default=None,
        ge=Decimal("0.0"),
        le=Decimal("1.0"),
        description="Optional recovery rate override",
    )


class FailureImpactResponse(BaseModel):
    """Response schema for single-bank failure impact simulation."""
    impact: BankFailureImpactSchema
