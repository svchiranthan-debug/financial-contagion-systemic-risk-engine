"""
Unit and integration tests for Frontend-Ready Scenario Orchestration, Comparison, Timeline, and Overview APIs.
"""

from decimal import Decimal
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.bank import Bank, BankStatus
from app.models.exposure import Exposure


@pytest.fixture
def seeded_observatory_network(client: TestClient) -> dict[str, int]:
    """Helper fixture initializing a 5-bank network for observatory tests."""
    b1 = client.post("/api/v1/banks", json={"name": "Obs Bank A", "capital": "1000.0000", "total_assets": "10000.0000", "total_liabilities": "9000.0000", "cash": "1000.0000", "risk_weighted_assets": "8000.0000", "status": "ACTIVE"}).json()
    b2 = client.post("/api/v1/banks", json={"name": "Obs Bank B", "capital": "600.0000", "total_assets": "6000.0000", "total_liabilities": "5400.0000", "cash": "800.0000", "risk_weighted_assets": "5000.0000", "status": "ACTIVE"}).json()
    b3 = client.post("/api/v1/banks", json={"name": "Obs Bank C", "capital": "500.0000", "total_assets": "5000.0000", "total_liabilities": "4500.0000", "cash": "500.0000", "risk_weighted_assets": "4000.0000", "status": "ACTIVE"}).json()
    b4 = client.post("/api/v1/banks", json={"name": "Obs Bank D", "capital": "400.0000", "total_assets": "4000.0000", "total_liabilities": "3600.0000", "cash": "500.0000", "risk_weighted_assets": "3000.0000", "status": "ACTIVE"}).json()
    b5 = client.post("/api/v1/banks", json={"name": "Obs Bank E", "capital": "800.0000", "total_assets": "6000.0000", "total_liabilities": "4700.0000", "cash": "500.0000", "risk_weighted_assets": "6000.0000", "status": "ACTIVE"}).json()

    # Exposures: A->B, C->B, D->A, B->E
    client.post("/api/v1/exposures", json={"lender_bank_id": b1["id"], "borrower_bank_id": b2["id"], "amount": "500.0000", "recovery_rate": "0.1000"})
    client.post("/api/v1/exposures", json={"lender_bank_id": b3["id"], "borrower_bank_id": b2["id"], "amount": "150.0000", "recovery_rate": "0.0000"})
    client.post("/api/v1/exposures", json={"lender_bank_id": b4["id"], "borrower_bank_id": b1["id"], "amount": "200.0000", "recovery_rate": "0.2500"})
    client.post("/api/v1/exposures", json={"lender_bank_id": b2["id"], "borrower_bank_id": b5["id"], "amount": "300.0000", "recovery_rate": "0.2000"})

    return {
        "b1_id": b1["id"],
        "b2_id": b2["id"],
        "b3_id": b3["id"],
        "b4_id": b4["id"],
        "b5_id": b5["id"],
    }


def test_overview_endpoint_structure(client: TestClient, seeded_observatory_network: dict[str, int]) -> None:
    """1. GET /api/v1/overview returns complete macroprudential statistics and rankings."""
    response = client.get("/api/v1/overview")
    assert response.status_code == 200
    data = response.json()

    assert data["total_banks"] == 5
    assert Decimal(str(data["total_capital"])) == Decimal("3300.0000")
    assert Decimal(str(data["total_interbank_exposure"])) == Decimal("1150.0000")
    assert "centrality_summary" in data
    assert "top_banks_by_failure_impact" in data
    assert "top_banks_by_pagerank" in data
    assert "top_banks_by_exposure_concentration" in data
    assert len(data["top_banks_by_failure_impact"]) > 0


def test_network_graph_endpoint_structure(client: TestClient, seeded_observatory_network: dict[str, int]) -> None:
    """2. GET /api/v1/analytics/network returns {summary, nodes, edges} for graph visualization."""
    response = client.get("/api/v1/analytics/network")
    assert response.status_code == 200
    data = response.json()

    # Summary
    assert data["summary"]["node_count"] == 5
    assert data["summary"]["edge_count"] == 4
    assert Decimal(str(data["summary"]["total_exposure"])) == Decimal("1150.0000")

    # Nodes
    assert len(data["nodes"]) == 5
    node_b1 = next(n for n in data["nodes"] if n["bank_id"] == seeded_observatory_network["b1_id"])
    assert node_b1["bank_name"] == "Obs Bank A"
    assert "page_rank" in node_b1
    assert "betweenness" in node_b1

    # Edges
    assert len(data["edges"]) == 4
    edge_0 = data["edges"][0]
    assert "source_bank_id" in edge_0
    assert "target_bank_id" in edge_0
    assert "exposure_amount" in edge_0


def test_unified_scenario_run_endpoint(client: TestClient, seeded_observatory_network: dict[str, int]) -> None:
    """3. POST /api/v1/scenarios/run returns unified scenario payload with ledger and timeline."""
    payload = {
        "initial_default_bank_ids": [seeded_observatory_network["b5_id"]],
        "scenario_name": "Unified Test Run",
        "liquidity_shock_ratio": "0.2000",
    }
    response = client.post("/api/v1/scenarios/run", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["scenario"]["scenario_name"] == "Unified Test Run"
    assert data["system_summary"]["total_banks"] == 5
    assert data["system_summary"]["defaulted_banks"] == 5
    assert len(data["bank_summaries"]) == 5
    assert len(data["timeline"]) > 0

    # Verify timeline sequence numbers are strictly 1-indexed and monotonic
    seq_numbers = [e["sequence_number"] for e in data["timeline"]]
    assert seq_numbers == list(range(1, len(seq_numbers) + 1))


def test_multi_scenario_comparison_endpoint(client: TestClient, seeded_observatory_network: dict[str, int]) -> None:
    """4. POST /api/v1/scenarios/compare simulates multiple scenarios and returns structured rows."""
    b5_id = seeded_observatory_network["b5_id"]
    payload = {
        "scenarios": [
            {"scenario_name": "Scenario 0%", "initial_default_bank_ids": [b5_id], "liquidity_shock_ratio": "0.0000"},
            {"scenario_name": "Scenario 20%", "initial_default_bank_ids": [b5_id], "liquidity_shock_ratio": "0.2000"},
            {"scenario_name": "Scenario 40%", "initial_default_bank_ids": [b5_id], "liquidity_shock_ratio": "0.4000"},
        ]
    }
    response = client.post("/api/v1/scenarios/compare", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert len(data["comparisons"]) == 3
    assert data["comparisons"][0]["scenario_name"] == "Scenario 0%"
    assert data["comparisons"][0]["default_count"] == 3
    assert data["comparisons"][1]["default_count"] == 5
    assert Decimal(str(data["comparisons"][0]["total_capital_loss"])) < Decimal(str(data["comparisons"][1]["total_capital_loss"]))


def test_scenario_timeline_endpoint(client: TestClient, seeded_observatory_network: dict[str, int]) -> None:
    """5. POST /api/v1/scenarios/timeline returns only the chronological event stream."""
    payload = {
        "initial_default_bank_ids": [seeded_observatory_network["b5_id"]],
        "scenario_name": "Timeline Only Run",
        "liquidity_shock_ratio": "0.2000",
    }
    response = client.post("/api/v1/scenarios/timeline", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["scenario_name"] == "Timeline Only Run"
    assert data["total_events"] > 0
    assert len(data["events"]) == data["total_events"]


def test_failure_impact_unified_endpoint(client: TestClient, seeded_observatory_network: dict[str, int]) -> None:
    """6. POST /api/v1/analytics/failure-impact returns full unified scenario output."""
    b5_id = seeded_observatory_network["b5_id"]
    payload = {
        "bank_id": b5_id,
        "liquidity_shock_ratio": "0.2000",
    }
    response = client.post("/api/v1/analytics/failure-impact", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert "scenario" in data
    assert "system_summary" in data
    assert "bank_summaries" in data
    assert "timeline" in data


def test_bank_drilldown_endpoint(client: TestClient, seeded_observatory_network: dict[str, int]) -> None:
    """7. GET /api/v1/analytics/banks/{bank_id} returns detailed drill-down profile."""
    b1_id = seeded_observatory_network["b1_id"]
    response = client.get(f"/api/v1/analytics/banks/{b1_id}")
    assert response.status_code == 200
    data = response.json()

    assert data["bank_id"] == b1_id
    assert data["bank_name"] == "Obs Bank A"
    assert "centrality" in data
    assert "concentration" in data
    assert "failure_impact" in data


def test_invalid_inputs_return_proper_errors(client: TestClient, seeded_observatory_network: dict[str, int]) -> None:
    """8. Proper validation errors for invalid bank IDs, empty lists, and out-of-bounds shock ratios."""
    # 404 for invalid bank in run
    res = client.post("/api/v1/scenarios/run", json={"initial_default_bank_ids": [99999]})
    assert res.status_code == 404

    # 422 for empty scenario list in compare
    res = client.post("/api/v1/scenarios/compare", json={"scenarios": []})
    assert res.status_code == 422

    # 422 for invalid liquidity shock ratio
    res = client.post("/api/v1/scenarios/run", json={"initial_default_bank_ids": [seeded_observatory_network["b5_id"]], "liquidity_shock_ratio": "1.5000"})
    assert res.status_code == 422


def test_scenario_isolation_a_then_b_versus_b_alone(client: TestClient, seeded_observatory_network: dict[str, int]) -> None:
    """9. Running Scenario A then Scenario B produces identical output for Scenario B as running B alone."""
    b5_id = seeded_observatory_network["b5_id"]
    b1_id = seeded_observatory_network["b1_id"]

    req_a = {"initial_default_bank_ids": [b1_id], "liquidity_shock_ratio": "0.3000"}
    req_b = {"initial_default_bank_ids": [b5_id], "liquidity_shock_ratio": "0.2000"}

    # Run B alone
    res_b_alone = client.post("/api/v1/scenarios/run", json=req_b).json()

    # Run A then B
    client.post("/api/v1/scenarios/run", json=req_a)
    res_b_after_a = client.post("/api/v1/scenarios/run", json=req_b).json()

    assert res_b_alone["system_summary"] == res_b_after_a["system_summary"]
    assert len(res_b_alone["timeline"]) == len(res_b_after_a["timeline"])


def test_db_immutability_throughout_orchestration(db_session: Session, client: TestClient) -> None:
    """10. Verify that calling all Phase 7 endpoints never modifies database state."""
    b = Bank(
        name="Immutability Bank",
        capital=Decimal("1000.0000"),
        total_assets=Decimal("10000.0000"),
        total_liabilities=Decimal("9000.0000"),
        cash=Decimal("1000.0000"),
        risk_weighted_assets=Decimal("8000.0000"),
        status=BankStatus.ACTIVE,
    )
    db_session.add(b)
    db_session.commit()
    db_session.refresh(b)

    # Call overview, network, run, compare, timeline
    client.get("/api/v1/overview")
    client.get("/api/v1/analytics/network")
    client.post("/api/v1/scenarios/run", json={"initial_default_bank_ids": [b.id], "liquidity_shock_ratio": "0.2000"})
    client.post("/api/v1/scenarios/compare", json={"scenarios": [{"initial_default_bank_ids": [b.id], "liquidity_shock_ratio": "0.2000"}]})
    client.post("/api/v1/scenarios/timeline", json={"initial_default_bank_ids": [b.id], "liquidity_shock_ratio": "0.2000"})

    # Check DB record
    db_b = db_session.query(Bank).filter(Bank.id == b.id).first()
    assert db_b.capital == Decimal("1000.0000")
    assert db_b.status == BankStatus.ACTIVE
    assert db_b.cash == Decimal("1000.0000")
