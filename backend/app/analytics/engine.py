"""
Systemic Risk Analytics Engine.

Calculates topological centrality, exposure concentration leverage,
single-bank failure impact simulation, DebtRank-style system vulnerability,
and institutional systemic importance rankings.
"""

from decimal import Decimal
from typing import Any, Dict, List, Optional, Sequence, Union
import networkx as nx
from sqlalchemy.orm import Session

from app.analytics.metrics import (
    BankFailureImpact,
    BankSystemicProfile,
    ExposureConcentrationMetrics,
    NetworkCentralityMetrics,
    RankedBankItem,
    SystemWideAnalytics,
    SystemicRankings,
)
from app.engine.assets import AssetClass
from app.engine.contagion import DEFAULT_CAPITAL_RATIO_THRESHOLD, ContagionEngine
from app.engine.results import ContagionEventType
from app.graph.financial_network import FinancialNetwork
from app.models.bank import Bank, BankStatus
from app.models.exposure import Exposure


class SystemicRiskAnalytics:
    """
    Non-destructive macroprudential analytics engine consuming network topology
    and executing isolated scenario simulations to quantify systemic importance.
    """

    def __init__(
        self,
        banks: Sequence[Bank | Dict[str, Any]],
        exposures: Sequence[Exposure | Dict[str, Any]],
        asset_holdings: Optional[Dict[int, Dict[AssetClass, Decimal]]] = None,
        capital_ratio_threshold: Decimal = DEFAULT_CAPITAL_RATIO_THRESHOLD,
    ) -> None:
        self.capital_ratio_threshold = capital_ratio_threshold
        self._banks: Dict[int, Dict[str, Any]] = {}
        self._exposures: List[Dict[str, Any]] = []

        # Load bank data
        for b in banks:
            if isinstance(b, dict):
                b_id = int(b["id"])
                cap = Decimal(str(b["capital"]))
                rwa = Decimal(str(b["risk_weighted_assets"]))
                self._banks[b_id] = {
                    "id": b_id,
                    "name": str(b["name"]),
                    "capital": cap,
                    "total_assets": Decimal(str(b["total_assets"])),
                    "total_liabilities": Decimal(str(b["total_liabilities"])),
                    "cash": Decimal(str(b["cash"])),
                    "risk_weighted_assets": rwa,
                    "status": b.get("status", BankStatus.ACTIVE),
                }
            else:
                b_id = b.id
                cap = Decimal(str(b.capital))
                rwa = Decimal(str(b.risk_weighted_assets))
                self._banks[b_id] = {
                    "id": b_id,
                    "name": str(b.name),
                    "capital": cap,
                    "total_assets": Decimal(str(b.total_assets)),
                    "total_liabilities": Decimal(str(b.total_liabilities)),
                    "cash": Decimal(str(b.cash)),
                    "risk_weighted_assets": rwa,
                    "status": b.status,
                }

        # Load exposures
        for exp in exposures:
            if isinstance(exp, dict):
                self._exposures.append({
                    "id": exp.get("id"),
                    "lender_bank_id": int(exp["lender_bank_id"]),
                    "borrower_bank_id": int(exp["borrower_bank_id"]),
                    "amount": Decimal(str(exp["amount"])),
                    "recovery_rate": Decimal(str(exp["recovery_rate"])),
                })
            else:
                self._exposures.append({
                    "id": exp.id,
                    "lender_bank_id": int(exp.lender_bank_id),
                    "borrower_bank_id": int(exp.borrower_bank_id),
                    "amount": Decimal(str(exp.amount)),
                    "recovery_rate": Decimal(str(exp.recovery_rate)),
                })

        self._asset_holdings = asset_holdings
        self._network = FinancialNetwork.build_from_entities(banks, exposures)
        self._engine = ContagionEngine(
            banks=banks,
            exposures=exposures,
            default_capital_ratio_threshold=capital_ratio_threshold,
            asset_holdings=asset_holdings,
        )

    @classmethod
    def from_db(
        cls,
        db: Session,
        capital_ratio_threshold: Decimal = DEFAULT_CAPITAL_RATIO_THRESHOLD,
    ) -> "SystemicRiskAnalytics":
        """Factory method to construct analytics from active database entities."""
        banks = db.query(Bank).all()
        exposures = db.query(Exposure).all()
        return cls(banks=banks, exposures=exposures, capital_ratio_threshold=capital_ratio_threshold)

    def compute_network_centrality(self) -> Dict[int, NetworkCentralityMetrics]:
        """
        Compute graph-theoretic metrics for every institution in the credit network.
        Edge Direction: Lender -> Borrower.
        """
        G = self._network.graph
        n_nodes = G.number_of_nodes()

        # Compute PageRank
        if n_nodes <= 1 or G.number_of_edges() == 0:
            pagerank_map = {b_id: (1.0 / n_nodes if n_nodes > 0 else 0.0) for b_id in self._banks}
        else:
            try:
                pagerank_map = nx.pagerank(G, weight="weight", alpha=0.85)
            except Exception:
                pagerank_map = {b_id: (1.0 / n_nodes) for b_id in self._banks}

        # Compute Betweenness Centrality
        if n_nodes <= 2:
            betweenness_map = {b_id: 0.0 for b_id in self._banks}
        else:
            try:
                betweenness_map = nx.betweenness_centrality(G, weight="weight")
            except Exception:
                betweenness_map = {b_id: 0.0 for b_id in self._banks}

        centrality_results: Dict[int, NetworkCentralityMetrics] = {}

        for b_id, bank in self._banks.items():
            in_deg = G.in_degree(b_id) if b_id in G else 0
            out_deg = G.out_degree(b_id) if b_id in G else 0

            # Calculate weighted in-degree (total debt liabilities to network)
            weighted_in = sum(
                (exp["amount"] for exp in self._exposures if exp["borrower_bank_id"] == b_id),
                Decimal("0.0000"),
            )
            # Calculate weighted out-degree (total credit claims on network)
            weighted_out = sum(
                (exp["amount"] for exp in self._exposures if exp["lender_bank_id"] == b_id),
                Decimal("0.0000"),
            )

            pr = float(pagerank_map.get(b_id, 0.0))
            bw = float(betweenness_map.get(b_id, 0.0))

            centrality_results[b_id] = NetworkCentralityMetrics(
                bank_id=b_id,
                bank_name=bank["name"],
                in_degree=in_deg,
                out_degree=out_deg,
                weighted_in_degree=weighted_in,
                weighted_out_degree=weighted_out,
                pagerank=pr,
                betweenness_centrality=bw,
            )

        return centrality_results

    def compute_exposure_concentration(self) -> Dict[int, ExposureConcentrationMetrics]:
        """
        Compute counterparty concentration and leverage ratios for all institutions.
        """
        concentration_results: Dict[int, ExposureConcentrationMetrics] = {}

        for b_id, bank in self._banks.items():
            cap = bank["capital"]
            tot_assets = bank["total_assets"]

            # Outgoing exposures (loans to counterparties)
            outgoing = [exp for exp in self._exposures if exp["lender_bank_id"] == b_id]
            incoming = [exp for exp in self._exposures if exp["borrower_bank_id"] == b_id]

            tot_outgoing = sum((exp["amount"] for exp in outgoing), Decimal("0.0000"))
            tot_incoming = sum((exp["amount"] for exp in incoming), Decimal("0.0000"))

            # Find largest single counterparty claim
            if outgoing:
                largest_exp = max(outgoing, key=lambda x: x["amount"])
                largest_amount = largest_exp["amount"]
                largest_cp_id = largest_exp["borrower_bank_id"]
                largest_cp_name = self._banks.get(largest_cp_id, {}).get("name")
            else:
                largest_amount = Decimal("0.0000")
                largest_cp_id = None
                largest_cp_name = None

            largest_to_cap = (largest_amount / cap) if cap > Decimal("0") else Decimal("0.0000")
            largest_to_assets = (largest_amount / tot_assets) if tot_assets > Decimal("0") else Decimal("0.0000")
            out_to_cap = (tot_outgoing / cap) if cap > Decimal("0") else Decimal("0.0000")
            in_to_cap = (tot_incoming / cap) if cap > Decimal("0") else Decimal("0.0000")

            concentration_results[b_id] = ExposureConcentrationMetrics(
                bank_id=b_id,
                bank_name=bank["name"],
                total_outgoing_exposure=tot_outgoing,
                total_incoming_exposure=tot_incoming,
                largest_counterparty_exposure=largest_amount,
                largest_counterparty_id=largest_cp_id,
                largest_counterparty_name=largest_cp_name,
                largest_exposure_to_capital=largest_to_cap,
                largest_exposure_to_assets=largest_to_assets,
                outgoing_exposure_to_capital=out_to_cap,
                incoming_exposure_to_capital=in_to_cap,
            )

        return concentration_results

    def compute_single_bank_failure_impact(
        self,
        bank_id: int,
        liquidity_shock_ratio: Decimal = Decimal("0.0000"),
        recovery_rate_override: Optional[Decimal] = None,
        market_impact_multiplier: Decimal = Decimal("1.0000"),
    ) -> BankFailureImpact:
        """
        Simulate systemic cascade if the specified bank defaults as an exogenous trigger shock.
        """
        if bank_id not in self._banks:
            raise ValueError(f"Bank with ID {bank_id} not found in network.")

        total_system_capital = sum((b["capital"] for b in self._banks.values()), Decimal("0.0000"))

        # Execute isolated contagion simulation
        res = self._engine.propagate(
            initial_default_bank_ids=[bank_id],
            capital_ratio_threshold=self.capital_ratio_threshold,
            recovery_rate_override=recovery_rate_override,
            liquidity_shock_ratio=liquidity_shock_ratio,
            market_impact_multiplier=market_impact_multiplier,
        )

        total_loss = res.total_capital_loss
        credit_loss = sum(
            (e.loss_amount for e in res.events if e.event_type == ContagionEventType.COUNTERPARTY_LOSS),
            Decimal("0.0000"),
        )
        realized_loss = res.total_realized_loss
        mtm_loss = res.total_mark_to_market_loss
        forced_sales = res.total_forced_sale_value

        # Additional defaults caused (excluding the trigger bank itself)
        total_defaults = len(res.defaulted_bank_ids)
        add_defaults = max(0, total_defaults - 1)
        distressed_count = len(res.distressed_bank_ids)
        affected_count = total_defaults + distressed_count

        # DebtRank-style measure: Fraction of total economic capital distressed/destroyed
        debtrank_score = (total_loss / total_system_capital) if total_system_capital > Decimal("0") else Decimal("0.0000")

        # Credit vs Liquidity contributions
        if total_loss > Decimal("0.0000"):
            credit_contrib = credit_loss / total_loss
            liq_contrib = (realized_loss + mtm_loss) / total_loss
        else:
            credit_contrib = Decimal("0.0000")
            liq_contrib = Decimal("0.0000")

        return BankFailureImpact(
            trigger_bank_id=bank_id,
            trigger_bank_name=self._banks[bank_id]["name"],
            liquidity_shock_ratio=liquidity_shock_ratio,
            additional_defaults=add_defaults,
            distressed_count=distressed_count,
            affected_bank_count=affected_count,
            total_capital_loss_caused=total_loss,
            credit_loss_caused=credit_loss,
            realized_loss_caused=realized_loss,
            mtm_loss_caused=mtm_loss,
            forced_sales_caused=forced_sales,
            propagation_depth=res.total_propagation_rounds,
            debtrank_score=debtrank_score,
            credit_contribution_pct=credit_contrib,
            liquidity_contribution_pct=liq_contrib,
            defaulted_bank_ids=res.defaulted_bank_ids,
            distressed_bank_ids=res.distressed_bank_ids,
        )

    def compute_system_wide_analytics(
        self,
        liquidity_shock_ratio: Decimal = Decimal("0.0000"),
        recovery_rate_override: Optional[Decimal] = None,
    ) -> SystemWideAnalytics:
        """
        Build aggregate system analytics and detailed profiles for all institutions.
        """
        centrality_map = self.compute_network_centrality()
        concentration_map = self.compute_exposure_concentration()

        profiles: Dict[int, BankSystemicProfile] = {}
        total_cap = Decimal("0.0000")
        total_assets = Decimal("0.0000")
        capital_ratios: List[Decimal] = []

        for b_id, bank in sorted(self._banks.items()):
            cap = bank["capital"]
            rwa = bank["risk_weighted_assets"]
            tot_assets = bank["total_assets"]
            tot_liab = bank["total_liabilities"]

            cap_ratio = ContagionEngine.calculate_capital_ratio(cap, rwa)
            total_cap += cap
            total_assets += tot_assets
            capital_ratios.append(cap_ratio)

            # Compute failure impact for this bank
            impact = self.compute_single_bank_failure_impact(
                bank_id=b_id,
                liquidity_shock_ratio=liquidity_shock_ratio,
                recovery_rate_override=recovery_rate_override,
            )

            profiles[b_id] = BankSystemicProfile(
                bank_id=b_id,
                bank_name=bank["name"],
                capital=cap,
                capital_ratio=cap_ratio,
                total_assets=tot_assets,
                total_liabilities=tot_liab,
                centrality=centrality_map[b_id],
                concentration=concentration_map[b_id],
                failure_impact=impact,
            )

        avg_cap_ratio = (
            sum(capital_ratios, Decimal("0.0000")) / Decimal(len(capital_ratios))
            if capital_ratios
            else Decimal("0.0000")
        )
        tot_network_exp = sum((exp["amount"] for exp in self._exposures), Decimal("0.0000"))

        return SystemWideAnalytics(
            total_banks=len(self._banks),
            total_exposures=len(self._exposures),
            total_capital=total_cap,
            total_assets=total_assets,
            total_network_exposure=tot_network_exp,
            average_capital_ratio=avg_cap_ratio,
            profiles=profiles,
        )

    def get_rankings(
        self,
        liquidity_shock_ratio: Decimal = Decimal("0.0000"),
        recovery_rate_override: Optional[Decimal] = None,
    ) -> SystemicRankings:
        """
        Rank institutions separately along three transparent dimensions.
        """
        analytics = self.compute_system_wide_analytics(
            liquidity_shock_ratio=liquidity_shock_ratio,
            recovery_rate_override=recovery_rate_override,
        )
        profiles = list(analytics.profiles.values())

        # 1. Centrality Ranking (by PageRank descending)
        sorted_by_centrality = sorted(
            profiles,
            key=lambda p: (p.centrality.pagerank, p.centrality.betweenness_centrality),
            reverse=True,
        )
        centrality_ranking = [
            RankedBankItem(
                rank=i + 1,
                bank_id=p.bank_id,
                bank_name=p.bank_name,
                metric_value=p.centrality.pagerank,
                formatted_metric=f"PageRank: {p.centrality.pagerank:.4f} (Betweenness: {p.centrality.betweenness_centrality:.4f})",
                context_note=f"In-Degree: {p.centrality.in_degree}, Out-Degree: {p.centrality.out_degree}",
            )
            for i, p in enumerate(sorted_by_centrality)
        ]

        # 2. Exposure Concentration Ranking (by Outgoing Exposure / Capital descending)
        sorted_by_concentration = sorted(
            profiles,
            key=lambda p: (p.concentration.outgoing_exposure_to_capital, p.concentration.total_outgoing_exposure),
            reverse=True,
        )
        concentration_ranking = [
            RankedBankItem(
                rank=i + 1,
                bank_id=p.bank_id,
                bank_name=p.bank_name,
                metric_value=p.concentration.outgoing_exposure_to_capital,
                formatted_metric=f"Outgoing/Capital: {p.concentration.outgoing_exposure_to_capital * 100:.1f}% (Claims: ₹{p.concentration.total_outgoing_exposure:.2f} Cr)",
                context_note=f"Largest Single Claim: ₹{p.concentration.largest_counterparty_exposure:.2f} Cr ({p.concentration.largest_exposure_to_capital * 100:.1f}% of Cap)",
            )
            for i, p in enumerate(sorted_by_concentration)
        ]

        # 3. Failure Impact Ranking (by Total Capital Loss Caused descending)
        sorted_by_impact = sorted(
            profiles,
            key=lambda p: (
                p.failure_impact.total_capital_loss_caused,
                p.failure_impact.additional_defaults,
                p.failure_impact.affected_bank_count,
            ),
            reverse=True,
        )
        impact_ranking = [
            RankedBankItem(
                rank=i + 1,
                bank_id=p.bank_id,
                bank_name=p.bank_name,
                metric_value=p.failure_impact.total_capital_loss_caused,
                formatted_metric=f"Loss Caused: ₹{p.failure_impact.total_capital_loss_caused:.2f} Cr (DebtRank: {p.failure_impact.debtrank_score * 100:.1f}%)",
                context_note=f"+{p.failure_impact.additional_defaults} Defaults, {p.failure_impact.affected_bank_count} Affected, {p.failure_impact.propagation_depth} Rounds",
            )
            for i, p in enumerate(sorted_by_impact)
        ]

        return SystemicRankings(
            centrality_ranking=centrality_ranking,
            concentration_ranking=concentration_ranking,
            failure_impact_ranking=impact_ranking,
        )

    def format_systemic_report(
        self,
        liquidity_shock_ratio: Decimal = Decimal("0.0000"),
        recovery_rate_override: Optional[Decimal] = None,
    ) -> str:
        """
        Generate a comprehensive human-readable ASCII macroprudential systemic risk report.
        """
        analytics = self.compute_system_wide_analytics(
            liquidity_shock_ratio=liquidity_shock_ratio,
            recovery_rate_override=recovery_rate_override,
        )
        rankings = self.get_rankings(
            liquidity_shock_ratio=liquidity_shock_ratio,
            recovery_rate_override=recovery_rate_override,
        )

        lines: List[str] = [
            "==================================================================================================",
            "                        SYSTEMIC RISK & INSTITUTIONAL IMPORTANCE REPORT                           ",
            "==================================================================================================",
            f"Total Institutions      : {analytics.total_banks}",
            f"Total Interbank Claims  : {analytics.total_exposures} (Volume: ₹{analytics.total_network_exposure:.2f} Cr)",
            f"Total System Capital    : ₹{analytics.total_capital:.2f} Cr",
            f"Total System Assets     : ₹{analytics.total_assets:.2f} Cr",
            f"Average Capital Ratio   : {analytics.average_capital_ratio * 100:.2f}%",
            f"Liquidity Stress Mode   : {liquidity_shock_ratio * 100:.1f}% Outflow Shock",
            "--------------------------------------------------------------------------------------------------",
            "FAILURE IMPACT MATRIX (SIMULATED SINGLE-BANK TRIGGER FAILURE):",
            f"{'Trigger Bank':<16} | {'Add Defaults':<12} | {'Distressed':<10} | {'Capital Loss Caused':<20} | {'DebtRank':<10} | {'Credit %':<8} | {'Liq %':<8}",
            "--------------------------------------------------------------------------------------------------",
        ]

        for p in analytics.profiles.values():
            imp = p.failure_impact
            loss_str = f"₹{imp.total_capital_loss_caused:.2f} Cr"
            dr_str = f"{imp.debtrank_score * 100:.1f}%"
            cr_str = f"{imp.credit_contribution_pct * 100:.1f}%"
            lq_str = f"{imp.liquidity_contribution_pct * 100:.1f}%"
            lines.append(
                f"{p.bank_name:<16} | {imp.additional_defaults:<12} | {imp.distressed_count:<10} | {loss_str:<20} | {dr_str:<10} | {cr_str:<8} | {lq_str:<8}"
            )

        lines.extend([
            "--------------------------------------------------------------------------------------------------",
            "TOP SYSTEMIC IMPORTANCE RANKINGS BY DIMENSION:",
            "  1. By Failure Impact (Systemic Destruction):",
        ])
        for r in rankings.failure_impact_ranking[:3]:
            lines.append(f"     #{r.rank} {r.bank_name:<14} -> {r.formatted_metric} [{r.context_note}]")

        lines.append("  2. By Network Centrality (Topological Interconnectivity):")
        for r in rankings.centrality_ranking[:3]:
            lines.append(f"     #{r.rank} {r.bank_name:<14} -> {r.formatted_metric} [{r.context_note}]")

        lines.append("  3. By Exposure Concentration (Counterparty Capital Leverage):")
        for r in rankings.concentration_ranking[:3]:
            lines.append(f"     #{r.rank} {r.bank_name:<14} -> {r.formatted_metric} [{r.context_note}]")

        lines.append("==================================================================================================")
        return "\n".join(lines)
