"""
Unit and integration tests for Systemic Risk Analytics, Centrality, and Institutional Importance Engine.
"""

from decimal import Decimal
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.analytics.engine import SystemicRiskAnalytics
from app.models.bank import Bank, BankStatus
from app.models.exposure import Exposure
from tests.test_network_fixtures import get_deterministic_5bank_network


def test_network_graph_construction_and_weights() -> None:
    """1. Network graph correctly constructs directed edges (Lender -> Borrower) with exposure amounts."""
    banks, exposures = get_deterministic_5bank_network()
    analytics = SystemicRiskAnalytics(banks=banks, exposures=exposures)

    G = analytics._network.graph
    assert G.number_of_nodes() == 5
    assert G.number_of_edges() == 4

    # Bank A (1) lends to Bank B (2) amount 500
    assert G.has_edge(1, 2)
    assert G[1][2]["amount"] == Decimal("500.0000")


def test_centrality_calculations() -> None:
    """2. Centrality metrics (in/out degree, PageRank, betweenness) calculate accurately."""
    banks, exposures = get_deterministic_5bank_network()
    analytics = SystemicRiskAnalytics(banks=banks, exposures=exposures)

    centrality_map = analytics.compute_network_centrality()
    assert len(centrality_map) == 5

    # Bank B owes Bank A (500) and Bank C (150) -> weighted_in_degree = 650
    assert centrality_map[2].weighted_in_degree == Decimal("650.0000")
    # Bank B has lent to Bank E (300) -> weighted_out_degree = 300
    assert centrality_map[2].weighted_out_degree == Decimal("300.0000")

    # PageRank and Betweenness must be non-negative
    for c in centrality_map.values():
        assert c.pagerank >= 0.0
        assert c.betweenness_centrality >= 0.0


def test_exposure_concentration_metrics() -> None:
    """3. Exposure concentration and capital leverage ratios calculate correctly."""
    banks, exposures = get_deterministic_5bank_network()
    analytics = SystemicRiskAnalytics(banks=banks, exposures=exposures)

    concentration_map = analytics.compute_exposure_concentration()

    # Bank A (Capital 1000): Lent 500 to Bank B -> Outgoing/Cap = 50%
    conc_a = concentration_map[1]
    assert conc_a.total_outgoing_exposure == Decimal("500.0000")
    assert conc_a.largest_counterparty_exposure == Decimal("500.0000")
    assert conc_a.largest_counterparty_id == 2
    assert conc_a.outgoing_exposure_to_capital == Decimal("0.5000")


def test_failure_impact_analysis_single_bank() -> None:
    """4. Single-bank failure impact correctly simulates cascade fallout and DebtRank score."""
    banks, exposures = get_deterministic_5bank_network()
    analytics = SystemicRiskAnalytics(banks=banks, exposures=exposures)

    # Bank E failure
    impact_e = analytics.compute_single_bank_failure_impact(bank_id=5)

    assert impact_e.trigger_bank_id == 5
    assert impact_e.trigger_bank_name == "Bank E"
    assert impact_e.additional_defaults == 2  # Bank B and Bank A default
    assert impact_e.total_capital_loss_caused == Decimal("990.0000")
    assert impact_e.debtrank_score == Decimal("990.0000") / Decimal("3300.0000")  # 30% system capital loss
    assert impact_e.credit_contribution_pct == Decimal("1.0000")  # 100% credit loss under 0% liquidity shock


def test_every_bank_can_be_initial_failure() -> None:
    """5. Every bank in the network can be evaluated as an initial failure without error."""
    banks, exposures = get_deterministic_5bank_network()
    analytics = SystemicRiskAnalytics(banks=banks, exposures=exposures)

    for b in banks:
        impact = analytics.compute_single_bank_failure_impact(bank_id=b["id"])
        assert impact.trigger_bank_id == b["id"]
        assert impact.total_capital_loss_caused >= Decimal("0.0000")
        assert impact.debtrank_score >= Decimal("0.0000")


def test_failure_scenarios_do_not_contaminate_each_other() -> None:
    """6. Simulating failure of Bank E does not contaminate subsequent simulation of Bank A."""
    banks, exposures = get_deterministic_5bank_network()
    analytics = SystemicRiskAnalytics(banks=banks, exposures=exposures)

    impact_e1 = analytics.compute_single_bank_failure_impact(bank_id=5)
    impact_a = analytics.compute_single_bank_failure_impact(bank_id=1)
    impact_e2 = analytics.compute_single_bank_failure_impact(bank_id=5)

    assert impact_e1.total_capital_loss_caused == impact_e2.total_capital_loss_caused
    assert impact_e1.additional_defaults == impact_e2.additional_defaults
    # Bank A (pure creditor in network) defaulting as debtor does not transmit credit loss to Bank B
    assert impact_a.additional_defaults == 0


def test_liquidity_shock_amplifies_failure_impact() -> None:
    """7. Liquidity outflow shock amplifies systemic capital loss and DebtRank."""
    banks, exposures = get_deterministic_5bank_network()
    analytics = SystemicRiskAnalytics(banks=banks, exposures=exposures)

    impact_pure_credit = analytics.compute_single_bank_failure_impact(bank_id=5, liquidity_shock_ratio=Decimal("0.0000"))
    impact_with_liquidity = analytics.compute_single_bank_failure_impact(bank_id=5, liquidity_shock_ratio=Decimal("0.2000"))

    assert impact_with_liquidity.total_capital_loss_caused > impact_pure_credit.total_capital_loss_caused
    assert impact_with_liquidity.debtrank_score > impact_pure_credit.debtrank_score
    assert impact_with_liquidity.additional_defaults >= impact_pure_credit.additional_defaults


def test_credit_vs_liquidity_contribution_sum() -> None:
    """8. Credit contribution + Liquidity contribution decomposes to 100% of total capital loss."""
    banks, exposures = get_deterministic_5bank_network()
    analytics = SystemicRiskAnalytics(banks=banks, exposures=exposures)

    impact = analytics.compute_single_bank_failure_impact(bank_id=5, liquidity_shock_ratio=Decimal("0.2000"))

    assert impact.total_capital_loss_caused > Decimal("0.0000")
    sum_contrib = impact.credit_contribution_pct + impact.liquidity_contribution_pct
    assert round(sum_contrib, 4) == Decimal("1.0000")


def test_ranking_dimensions_are_distinct_and_deterministic() -> None:
    """9. Systemic rankings provide separate, deterministic rankings across all three dimensions."""
    banks, exposures = get_deterministic_5bank_network()
    analytics = SystemicRiskAnalytics(banks=banks, exposures=exposures)

    rankings1 = analytics.get_rankings(liquidity_shock_ratio=Decimal("0.0000"))
    rankings2 = analytics.get_rankings(liquidity_shock_ratio=Decimal("0.0000"))

    assert len(rankings1.centrality_ranking) == 5
    assert len(rankings1.concentration_ranking) == 5
    assert len(rankings1.failure_impact_ranking) == 5

    # Determinism
    for r1, r2 in zip(rankings1.failure_impact_ranking, rankings2.failure_impact_ranking):
        assert r1.bank_id == r2.bank_id
        assert r1.metric_value == r2.metric_value

    # Bank E is #1 in Failure Impact (causes ₹990 Cr loss)
    assert rankings1.failure_impact_ranking[0].bank_id == 5


def test_zero_exposure_and_disconnected_banks() -> None:
    """10. Isolated / zero-exposure banks are handled safely without divide-by-zero or crash."""
    banks = [
        {"id": 1, "name": "Connected Bank A", "capital": Decimal("1000"), "total_assets": Decimal("5000"), "total_liabilities": Decimal("4000"), "cash": Decimal("500"), "risk_weighted_assets": Decimal("4000"), "status": BankStatus.ACTIVE},
        {"id": 2, "name": "Connected Bank B", "capital": Decimal("1000"), "total_assets": Decimal("5000"), "total_liabilities": Decimal("4000"), "cash": Decimal("500"), "risk_weighted_assets": Decimal("4000"), "status": BankStatus.ACTIVE},
        {"id": 3, "name": "Isolated Bank C", "capital": Decimal("1000"), "total_assets": Decimal("5000"), "total_liabilities": Decimal("4000"), "cash": Decimal("500"), "risk_weighted_assets": Decimal("4000"), "status": BankStatus.ACTIVE},
    ]
    exposures = [
        {"id": 1, "lender_bank_id": 1, "borrower_bank_id": 2, "amount": Decimal("300"), "recovery_rate": Decimal("0.10")},
    ]

    analytics = SystemicRiskAnalytics(banks=banks, exposures=exposures)
    system_wide = analytics.compute_system_wide_analytics()

    assert len(system_wide.profiles) == 3
    # Isolated Bank C has 0 in/out degree and 0 failure loss caused
    profile_c = system_wide.profiles[3]
    assert profile_c.centrality.in_degree == 0
    assert profile_c.centrality.out_degree == 0
    assert profile_c.failure_impact.total_capital_loss_caused == Decimal("0.0000")


def test_single_bank_network() -> None:
    """11. Single-bank network calculates analytics cleanly."""
    banks = [
        {"id": 1, "name": "Solo Bank", "capital": Decimal("1000"), "total_assets": Decimal("5000"), "total_liabilities": Decimal("4000"), "cash": Decimal("500"), "risk_weighted_assets": Decimal("4000"), "status": BankStatus.ACTIVE},
    ]
    exposures: list[dict] = []

    analytics = SystemicRiskAnalytics(banks=banks, exposures=exposures)
    rankings = analytics.get_rankings()

    assert len(rankings.failure_impact_ranking) == 1
    assert rankings.failure_impact_ranking[0].bank_id == 1


def test_analytics_report_formatting() -> None:
    """12. ASCII systemic risk report formats properly."""
    banks, exposures = get_deterministic_5bank_network()
    analytics = SystemicRiskAnalytics(banks=banks, exposures=exposures)

    report = analytics.format_systemic_report()
    assert "SYSTEMIC RISK & INSTITUTIONAL IMPORTANCE REPORT" in report
    assert "FAILURE IMPACT MATRIX" in report
    assert "TOP SYSTEMIC IMPORTANCE RANKINGS BY DIMENSION" in report


def test_db_immutability_during_analytics(db_session: Session) -> None:
    """13. Running full analytics and failure impact simulations does not mutate database records."""
    b1 = Bank(
        name="DB Analytics Bank 1",
        capital=Decimal("1000.0000"),
        total_assets=Decimal("10000.0000"),
        total_liabilities=Decimal("9000.0000"),
        cash=Decimal("1000.0000"),
        risk_weighted_assets=Decimal("8000.0000"),
        status=BankStatus.ACTIVE,
    )
    b2 = Bank(
        name="DB Analytics Bank 2",
        capital=Decimal("600.0000"),
        total_assets=Decimal("6000.0000"),
        total_liabilities=Decimal("5400.0000"),
        cash=Decimal("500.0000"),
        risk_weighted_assets=Decimal("5000.0000"),
        status=BankStatus.ACTIVE,
    )
    db_session.add_all([b1, b2])
    db_session.commit()

    exp = Exposure(
        lender_bank_id=b1.id,
        borrower_bank_id=b2.id,
        amount=Decimal("400.0000"),
        recovery_rate=Decimal("0.1000"),
    )
    db_session.add(exp)
    db_session.commit()

    analytics = SystemicRiskAnalytics.from_db(db_session)
    analytics.get_rankings(liquidity_shock_ratio=Decimal("0.2000"))

    # Verify DB objects
    db_b1 = db_session.query(Bank).filter(Bank.id == b1.id).first()
    db_b2 = db_session.query(Bank).filter(Bank.id == b2.id).first()
    assert db_b1.capital == Decimal("1000.0000")
    assert db_b1.status == BankStatus.ACTIVE
    assert db_b2.capital == Decimal("600.0000")
    assert db_b2.status == BankStatus.ACTIVE


def test_api_get_network_analytics(client: TestClient) -> None:
    """14. Test GET /api/v1/analytics/network."""
    b1 = client.post("/api/v1/banks", json={"name": "Net Bank 1", "capital": "1000.0000", "total_assets": "10000.0000", "total_liabilities": "9000.0000", "cash": "1000.0000", "risk_weighted_assets": "8000.0000", "status": "ACTIVE"}).json()
    b2 = client.post("/api/v1/banks", json={"name": "Net Bank 2", "capital": "600.0000", "total_assets": "6000.0000", "total_liabilities": "5400.0000", "cash": "500.0000", "risk_weighted_assets": "5000.0000", "status": "ACTIVE"}).json()
    client.post("/api/v1/exposures", json={"lender_bank_id": b1["id"], "borrower_bank_id": b2["id"], "amount": "300.0000", "recovery_rate": "0.1000"})

    response = client.get("/api/v1/analytics/network")
    assert response.status_code == 200
    data = response.json()

    assert data["summary"]["node_count"] >= 2
    assert len(data["nodes"]) >= 2
    assert len(data["edges"]) >= 1


def test_api_get_bank_systemic_profile(client: TestClient) -> None:
    """15. Test GET /api/v1/analytics/banks/{bank_id}."""
    b1 = client.post("/api/v1/banks", json={"name": "Profile Bank 1", "capital": "1000.0000", "total_assets": "10000.0000", "total_liabilities": "9000.0000", "cash": "1000.0000", "risk_weighted_assets": "8000.0000", "status": "ACTIVE"}).json()

    response = client.get(f"/api/v1/analytics/banks/{b1['id']}")
    assert response.status_code == 200
    data = response.json()

    assert data["bank_id"] == b1["id"]
    assert "centrality" in data
    assert "concentration" in data
    assert "failure_impact" in data


def test_api_post_failure_impact(client: TestClient) -> None:
    """16. Test POST /api/v1/analytics/failure-impact returning complete unified scenario result."""
    b1 = client.post("/api/v1/banks", json={"name": "Impact Bank 1", "capital": "1000.0000", "total_assets": "10000.0000", "total_liabilities": "9000.0000", "cash": "1000.0000", "risk_weighted_assets": "8000.0000", "status": "ACTIVE"}).json()
    b2 = client.post("/api/v1/banks", json={"name": "Impact Bank 2", "capital": "600.0000", "total_assets": "6000.0000", "total_liabilities": "5400.0000", "cash": "500.0000", "risk_weighted_assets": "5000.0000", "status": "ACTIVE"}).json()
    client.post("/api/v1/exposures", json={"lender_bank_id": b1["id"], "borrower_bank_id": b2["id"], "amount": "400.0000", "recovery_rate": "0.1000"})

    payload = {"bank_id": b2["id"], "liquidity_shock_ratio": "0.1000"}
    response = client.post("/api/v1/analytics/failure-impact", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["scenario"]["initial_default_bank_ids"] == [b2["id"]]
    assert Decimal(str(data["system_summary"]["total_capital_loss"])) >= Decimal("0.0000")
    assert "timeline" in data
    assert len(data["bank_summaries"]) >= 2


def test_api_get_rankings(client: TestClient) -> None:
    """17. Test GET /api/v1/analytics/rankings."""
    response = client.get("/api/v1/analytics/rankings")
    assert response.status_code == 200
    data = response.json()

    assert "centrality_ranking" in data
    assert "concentration_ranking" in data
    assert "failure_impact_ranking" in data
