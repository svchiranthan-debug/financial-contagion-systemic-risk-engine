"""
Pydantic schemas for System Overview and Network Graph Visualization endpoints.
"""

from decimal import Decimal
from typing import List, Union
from pydantic import BaseModel, ConfigDict


class CentralitySummarySchema(BaseModel):
    """Aggregate centrality distribution metrics."""
    average_pagerank: float
    max_betweenness: float

    model_config = ConfigDict(from_attributes=True)


class TopRankedBankSchema(BaseModel):
    """Ranked institution summary item."""
    rank: int
    bank_id: int
    bank_name: str
    metric_value: Union[Decimal, float]
    formatted_metric: str
    context_note: str

    model_config = ConfigDict(from_attributes=True)


class SystemOverviewResponse(BaseModel):
    """Macroprudential systemic overview dashboard statistics."""
    total_banks: int
    total_assets: Decimal
    total_capital: Decimal
    total_liabilities: Decimal
    total_interbank_exposure: Decimal
    average_capital_ratio: Decimal
    defaulted_bank_count: int
    distressed_bank_count: int
    centrality_summary: CentralitySummarySchema
    top_banks_by_failure_impact: List[TopRankedBankSchema]
    top_banks_by_pagerank: List[TopRankedBankSchema]
    top_banks_by_exposure_concentration: List[TopRankedBankSchema]


class NetworkGraphSummarySchema(BaseModel):
    """Aggregate statistics for the financial exposure graph."""
    node_count: int
    edge_count: int
    total_exposure: Decimal
    average_exposure: Decimal
    maximum_exposure: Decimal

    model_config = ConfigDict(from_attributes=True)


class NetworkNodeSchema(BaseModel):
    """Node representation of a financial institution in the network graph."""
    bank_id: int
    bank_name: str
    capital: Decimal
    capital_ratio: Decimal
    status: str
    page_rank: float
    betweenness: float
    weighted_in_degree: Decimal
    weighted_out_degree: Decimal

    model_config = ConfigDict(from_attributes=True)


class NetworkEdgeSchema(BaseModel):
    """Directed bilateral credit exposure edge in the network graph (Lender -> Borrower)."""
    source_bank_id: int
    source_bank_name: str
    target_bank_id: int
    target_bank_name: str
    exposure_amount: Decimal
    recovery_rate: Decimal

    model_config = ConfigDict(from_attributes=True)


class NetworkGraphResponse(BaseModel):
    """Frontend-ready graph visualization payload."""
    summary: NetworkGraphSummarySchema
    nodes: List[NetworkNodeSchema]
    edges: List[NetworkEdgeSchema]
