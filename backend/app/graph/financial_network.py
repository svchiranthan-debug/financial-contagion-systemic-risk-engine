"""
NetworkX-based financial network topology abstraction.

Represents directed interbank exposures and network connectivity.
Convention:
    A directed edge (Lender -> Borrower) indicates that Lender holds a credit
    exposure/claim against Borrower. If Borrower defaults, Lender suffers a loss.
"""

from decimal import Decimal
from typing import Any, Dict, List, Optional, Sequence, Tuple
import networkx as nx

from app.models.bank import Bank, BankStatus
from app.models.exposure import Exposure


class FinancialNetwork:
    """
    Directed graph representation of interbank credit exposures.
    
    Nodes represent banking institutions.
    Edges represent directed bilateral exposures (Lender -> Borrower).
    """

    def __init__(self) -> None:
        self._graph: nx.DiGraph = nx.DiGraph()

    @property
    def graph(self) -> nx.DiGraph:
        """Return the underlying NetworkX directed graph."""
        return self._graph

    def add_bank(
        self,
        bank_id: int,
        name: str,
        capital: Decimal,
        total_assets: Decimal,
        total_liabilities: Decimal,
        cash: Decimal,
        risk_weighted_assets: Decimal,
        status: BankStatus = BankStatus.ACTIVE,
    ) -> None:
        """Add a bank node to the graph."""
        self._graph.add_node(
            bank_id,
            id=bank_id,
            name=name,
            capital=capital,
            total_assets=total_assets,
            total_liabilities=total_liabilities,
            cash=cash,
            risk_weighted_assets=risk_weighted_assets,
            status=status,
        )

    def add_exposure(
        self,
        lender_bank_id: int,
        borrower_bank_id: int,
        amount: Decimal,
        recovery_rate: Decimal,
        exposure_id: Optional[int] = None,
    ) -> None:
        """
        Add a directed exposure edge from lender to borrower.
        
        Edge direction: Lender -> Borrower
        """
        if lender_bank_id == borrower_bank_id:
            raise ValueError(f"Self-exposure is invalid (Bank {lender_bank_id})")

        self._graph.add_edge(
            lender_bank_id,
            borrower_bank_id,
            id=exposure_id,
            amount=amount,
            recovery_rate=recovery_rate,
        )

    @classmethod
    def build_from_entities(
        cls,
        banks: Sequence[Bank | Dict[str, Any]],
        exposures: Sequence[Exposure | Dict[str, Any]],
    ) -> "FinancialNetwork":
        """
        Construct a FinancialNetwork from SQLAlchemy model instances or dictionaries.
        """
        network = cls()

        for b in banks:
            if isinstance(b, dict):
                network.add_bank(
                    bank_id=b["id"],
                    name=b["name"],
                    capital=Decimal(str(b["capital"])),
                    total_assets=Decimal(str(b["total_assets"])),
                    total_liabilities=Decimal(str(b["total_liabilities"])),
                    cash=Decimal(str(b["cash"])),
                    risk_weighted_assets=Decimal(str(b["risk_weighted_assets"])),
                    status=b.get("status", BankStatus.ACTIVE),
                )
            else:
                network.add_bank(
                    bank_id=b.id,
                    name=b.name,
                    capital=Decimal(str(b.capital)),
                    total_assets=Decimal(str(b.total_assets)),
                    total_liabilities=Decimal(str(b.total_liabilities)),
                    cash=Decimal(str(b.cash)),
                    risk_weighted_assets=Decimal(str(b.risk_weighted_assets)),
                    status=b.status,
                )

        for exp in exposures:
            if isinstance(exp, dict):
                network.add_exposure(
                    lender_bank_id=exp["lender_bank_id"],
                    borrower_bank_id=exp["borrower_bank_id"],
                    amount=Decimal(str(exp["amount"])),
                    recovery_rate=Decimal(str(exp["recovery_rate"])),
                    exposure_id=exp.get("id"),
                )
            else:
                network.add_exposure(
                    lender_bank_id=exp.lender_bank_id,
                    borrower_bank_id=exp.borrower_bank_id,
                    amount=Decimal(str(exp.amount)),
                    recovery_rate=Decimal(str(exp.recovery_rate)),
                    exposure_id=exp.id,
                )

        return network

    def get_creditors(self, borrower_bank_id: int) -> List[Tuple[int, Decimal, Decimal]]:
        """
        Find all creditors (lenders) holding claims on the specified borrower.
        
        Returns a list of tuples: (lender_bank_id, amount, recovery_rate).
        In NetworkX terms, these are the predecessors of borrower_bank_id in the DiGraph.
        """
        if borrower_bank_id not in self._graph:
            return []

        creditors: List[Tuple[int, Decimal, Decimal]] = []
        for lender_id in self._graph.predecessors(borrower_bank_id):
            edge_data = self._graph[lender_id][borrower_bank_id]
            creditors.append((lender_id, edge_data["amount"], edge_data["recovery_rate"]))
        return creditors

    def get_borrowers(self, lender_bank_id: int) -> List[Tuple[int, Decimal, Decimal]]:
        """
        Find all counterparties (borrowers) the specified lender has exposure to.
        
        Returns a list of tuples: (borrower_bank_id, amount, recovery_rate).
        In NetworkX terms, these are the successors of lender_bank_id in the DiGraph.
        """
        if lender_bank_id not in self._graph:
            return []

        borrowers: List[Tuple[int, Decimal, Decimal]] = []
        for borrower_id in self._graph.successors(lender_bank_id):
            edge_data = self._graph[lender_bank_id][borrower_id]
            borrowers.append((borrower_id, edge_data["amount"], edge_data["recovery_rate"]))
        return borrowers

    def get_total_exposure(self, lender_bank_id: int, borrower_bank_id: int) -> Optional[Decimal]:
        """Return exposure amount from lender to borrower if an edge exists."""
        if self._graph.has_edge(lender_bank_id, borrower_bank_id):
            return self._graph[lender_bank_id][borrower_bank_id]["amount"]
        return None

    def get_network_metrics(self) -> Dict[str, Any]:
        """Compute network summary and topological metrics."""
        total_exposure = sum(
            (data["amount"] for _, _, data in self._graph.edges(data=True)),
            start=Decimal("0.0000"),
        )
        return {
            "node_count": self._graph.number_of_nodes(),
            "edge_count": self._graph.number_of_edges(),
            "density": nx.density(self._graph),
            "total_exposure_amount": total_exposure,
            "is_directed_acyclic": nx.is_directed_acyclic_graph(self._graph),
        }
