"""
Data structures and metrics for systemic risk, centrality, concentration, and failure impact.
"""

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Optional, Union


@dataclass
class NetworkCentralityMetrics:
    """
    Graph-theoretic centrality metrics derived from the interbank credit network.
    """
    bank_id: int
    bank_name: str
    in_degree: int                              # Number of distinct creditor banks lending to this bank
    out_degree: int                             # Number of distinct debtor banks this bank has lent to
    weighted_in_degree: Decimal                 # Total interbank debt liabilities owed to other banks (₹ Cr)
    weighted_out_degree: Decimal                # Total interbank credit assets claims on other banks (₹ Cr)
    pagerank: float                             # Structural topological importance in directed network
    betweenness_centrality: float               # Fraction of shortest credit paths passing through bank


@dataclass
class ExposureConcentrationMetrics:
    """
    Counterparty concentration, balance sheet leverage, and bilateral exposure ratios.
    """
    bank_id: int
    bank_name: str
    total_outgoing_exposure: Decimal            # Total credit claims on all other banks (₹ Cr)
    total_incoming_exposure: Decimal            # Total interbank liabilities owed to other banks (₹ Cr)
    largest_counterparty_exposure: Decimal      # Maximum single bilateral claim (₹ Cr)
    largest_counterparty_id: Optional[int]      # Bank ID of largest counterparty exposure
    largest_counterparty_name: Optional[str]    # Name of largest counterparty
    largest_exposure_to_capital: Decimal        # Largest Single Exposure / Capital
    largest_exposure_to_assets: Decimal         # Largest Single Exposure / Total Assets
    outgoing_exposure_to_capital: Decimal       # Total Outgoing Exposure / Capital
    incoming_exposure_to_capital: Decimal       # Total Incoming Exposure / Capital


@dataclass
class BankFailureImpact:
    """
    Simulated systemic fallout triggered if this specific bank suffers an initial exogenous default.
    """
    trigger_bank_id: int
    trigger_bank_name: str
    liquidity_shock_ratio: Decimal
    additional_defaults: int                    # Number of secondary cascading defaults triggered
    distressed_count: int                       # Number of surviving banks pushed into distress
    affected_bank_count: int                    # Total affected institutions (defaults + distressed)
    total_capital_loss_caused: Decimal          # Total capital loss absorbed across network (₹ Cr)
    credit_loss_caused: Decimal                 # Losses directly from counterparty write-downs (₹ Cr)
    realized_loss_caused: Decimal               # Losses from liquidation haircuts (₹ Cr)
    mtm_loss_caused: Decimal                    # Losses from fire-sale market devaluation (₹ Cr)
    forced_sales_caused: Decimal                # Total forced liquidation volume triggered (₹ Cr)
    propagation_depth: int                      # Total contagion rounds executed
    debtrank_score: Decimal                     # Fraction of total system capital lost: Loss / Total Capital
    credit_contribution_pct: Decimal            # Credit Loss / Total Capital Loss (0.0 to 1.0)
    liquidity_contribution_pct: Decimal         # (Realized + MTM Loss) / Total Capital Loss (0.0 to 1.0)
    defaulted_bank_ids: List[int] = field(default_factory=list)
    distressed_bank_ids: List[int] = field(default_factory=list)


@dataclass
class BankSystemicProfile:
    """
    Complete macroprudential profile combining balance sheet, graph centrality,
    counterparty concentration, and simulated failure impact for a single institution.
    """
    bank_id: int
    bank_name: str
    capital: Decimal
    capital_ratio: Decimal
    total_assets: Decimal
    total_liabilities: Decimal
    centrality: NetworkCentralityMetrics
    concentration: ExposureConcentrationMetrics
    failure_impact: BankFailureImpact


@dataclass
class SystemWideAnalytics:
    """
    System-wide banking network health, aggregate exposures, and institutional profiles.
    """
    total_banks: int
    total_exposures: int
    total_capital: Decimal
    total_assets: Decimal
    total_network_exposure: Decimal
    average_capital_ratio: Decimal
    profiles: Dict[int, BankSystemicProfile] = field(default_factory=dict)


@dataclass
class RankedBankItem:
    """
    Single institution entry in a specialized systemic importance ranking table.
    """
    rank: int
    bank_id: int
    bank_name: str
    metric_value: Union[Decimal, float]
    formatted_metric: str
    context_note: str = ""


@dataclass
class SystemicRankings:
    """
    Distinct rankings across three transparent, academically defensible dimensions.
    """
    centrality_ranking: List[RankedBankItem]       # Ranked by PageRank structural influence
    concentration_ranking: List[RankedBankItem]    # Ranked by Outgoing Exposure / Capital leverage
    failure_impact_ranking: List[RankedBankItem]   # Ranked by Total Capital Loss Caused (₹ Cr)
