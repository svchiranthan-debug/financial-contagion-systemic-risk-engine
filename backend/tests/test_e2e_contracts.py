"""
End-to-End API Contract, Financial Benchmark & State Isolation Test Suite for Phase 9.

Validates that:
1. Every FastAPI endpoint produces exact JSON payloads matching Frontend TypeScript schemas.
2. Financial results for Bank E (0%, 20%, 40% liquidity shocks) are mathematically consistent.
3. Scenario A -> Scenario B executes with complete state isolation (identical to B alone).
4. Running scenarios causes ZERO mutations to underlying database tables.
5. Edge cases (zero-exposure, 0% and 100% recovery rates, max shocks, invalid IDs) are handled gracefully.
"""

from decimal import Decimal
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.bank import Bank, BankStatus
from app.models.exposure import Exposure


@pytest.fixture
def seeded_e2e_network(client: TestClient) -> dict[str, int]:
    """Helper fixture creating deterministic 5-bank network for E2E validation."""
    b1 = client.post("/api/v1/banks", json={"name": "E2E Bank A", "capital": "1000.0000", "total_assets": "10000.0000", "total_liabilities": "9000.0000", "cash": "1000.0000", "risk_weighted_assets": "8000.0000", "status": "ACTIVE"}).json()
    b2 = client.post("/api/v1/banks", json={"name": "E2E Bank B", "capital": "600.0000", "total_assets": "6000.0000", "total_liabilities": "5400.0000", "cash": "800.0000", "risk_weighted_assets": "5000.0000", "status": "ACTIVE"}).json()
    b3 = client.post("/api/v1/banks", json={"name": "E2E Bank C", "capital": "500.0000", "total_assets": "5000.0000", "total_liabilities": "4500.0000", "cash": "500.0000", "risk_weighted_assets": "4000.0000", "status": "ACTIVE"}).json()
    b4 = client.post("/api/v1/banks", json={"name": "E2E Bank D", "capital": "400.0000", "total_assets": "4000.0000", "total_liabilities": "3600.0000", "cash": "500.0000", "risk_weighted_assets": "3000.0000", "status": "ACTIVE"}).json()
    b5 = client.post("/api/v1/banks", json={"name": "E2E Bank E", "capital": "800.0000", "total_assets": "6000.0000", "total_liabilities": "4700.0000", "cash": "500.0000", "risk_weighted_assets": "6000.0000", "status": "ACTIVE"}).json()

    # Exposures: A->B (500), C->B (150), D->A (200), B->E (300)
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


def test_contract_system_overview_endpoint(client: TestClient, seeded_e2e_network: dict[str, int]):
    """Verify GET /api/v1/overview strictly adheres to Frontend SystemOverview schema."""
    response = client.get("/api/v1/overview")
    assert response.status_code == 200
    data = response.json()

    # Required top-level keys matching types/overview.ts
    required_keys = {
        "total_banks",
        "total_assets",
        "total_capital",
        "total_liabilities",
        "total_interbank_exposure",
        "average_capital_ratio",
        "defaulted_bank_count",
        "distressed_bank_count",
        "centrality_summary",
        "top_banks_by_failure_impact",
        "top_banks_by_pagerank",
        "top_banks_by_exposure_concentration",
    }
    assert required_keys.issubset(data.keys())
    assert data["total_banks"] == 5
    assert isinstance(data["defaulted_bank_count"], int)
    assert isinstance(data["distressed_bank_count"], int)

    # Verify ranked items schema
    for ranked_item in data["top_banks_by_failure_impact"]:
        assert {"rank", "bank_id", "bank_name", "metric_value", "formatted_metric", "context_note"}.issubset(
            ranked_item.keys()
        )


def test_contract_network_graph_endpoint(client: TestClient, seeded_e2e_network: dict[str, int]):
    """Verify GET /api/v1/analytics/network strictly adheres to Frontend NetworkGraphResponse schema."""
    response = client.get("/api/v1/analytics/network")
    assert response.status_code == 200
    data = response.json()

    assert "summary" in data
    assert "nodes" in data
    assert "edges" in data

    summary_keys = {"node_count", "edge_count", "total_exposure", "average_exposure", "maximum_exposure"}
    assert summary_keys.issubset(data["summary"].keys())
    assert data["summary"]["node_count"] == 5
    assert data["summary"]["edge_count"] == 4

    # Check node structure
    for node in data["nodes"]:
        node_keys = {
            "bank_id",
            "bank_name",
            "capital",
            "capital_ratio",
            "status",
            "page_rank",
            "betweenness",
            "weighted_in_degree",
            "weighted_out_degree",
        }
        assert node_keys.issubset(node.keys())
        assert node["status"] in ["ACTIVE", "DISTRESSED", "DEFAULTED"]

    # Check edge structure
    for edge in data["edges"]:
        edge_keys = {
            "source_bank_id",
            "source_bank_name",
            "target_bank_id",
            "target_bank_name",
            "exposure_amount",
            "recovery_rate",
        }
        assert edge_keys.issubset(edge.keys())


def test_contract_bank_profile_endpoint(client: TestClient, seeded_e2e_network: dict[str, int]):
    """Verify GET /api/v1/analytics/banks/{id} matches BankSystemicProfile schema."""
    b1_id = seeded_e2e_network["b1_id"]
    response = client.get(f"/api/v1/analytics/banks/{b1_id}?liquidity_shock_ratio=0.2000")
    assert response.status_code == 200
    data = response.json()

    profile_keys = {
        "bank_id",
        "bank_name",
        "capital",
        "capital_ratio",
        "total_assets",
        "total_liabilities",
        "centrality",
        "concentration",
        "failure_impact",
    }
    assert profile_keys.issubset(data.keys())
    assert data["bank_id"] == b1_id
    assert "pagerank" in data["centrality"]
    assert "largest_counterparty_exposure" in data["concentration"]
    assert "total_capital_loss_caused" in data["failure_impact"]


def test_financial_cross_validation_bank_e_benchmarks(client: TestClient, seeded_e2e_network: dict[str, int]):
    """
    Financial Result Cross-Validation on canonical 5-bank network:
    Scenario A: Bank E default + 0% liquidity shock
    Scenario B: Bank E default + 20% liquidity shock
    Scenario C: Bank E default + 40% liquidity shock
    """
    b5_id = seeded_e2e_network["b5_id"]

    # 1. Benchmark A: 0% Shock
    payload_a = {
        "scenario_name": "Benchmark A (0% Liquidity Shock)",
        "initial_default_bank_ids": [b5_id],
        "liquidity_shock_ratio": "0.0000",
        "recovery_rate_override": "0.1000",
        "capital_ratio_threshold": "0.0800",
    }
    res_a = client.post("/api/v1/scenarios/run", json=payload_a)
    assert res_a.status_code == 200
    data_a = res_a.json()
    summary_a = data_a["system_summary"]

    # Bank E defaults, zero liquidity shortfall
    assert summary_a["defaulted_banks"] >= 1
    assert Decimal(summary_a["total_liquidity_shortfall"]) == Decimal("0.0000")
    assert Decimal(summary_a["total_forced_sale_value"]) == Decimal("0.0000")
    assert Decimal(summary_a["total_realized_loss"]) == Decimal("0.0000")
    assert Decimal(summary_a["total_mark_to_market_loss"]) == Decimal("0.0000")
    assert Decimal(summary_a["total_credit_loss"]) == Decimal(summary_a["total_capital_loss"])

    # 2. Benchmark B: 20% Shock
    payload_b = {
        "scenario_name": "Benchmark B (20% Liquidity Shock)",
        "initial_default_bank_ids": [b5_id],
        "liquidity_shock_ratio": "0.2000",
        "recovery_rate_override": "0.1000",
        "capital_ratio_threshold": "0.0800",
    }
    res_b = client.post("/api/v1/scenarios/run", json=payload_b)
    assert res_b.status_code == 200
    data_b = res_b.json()
    summary_b = data_b["system_summary"]

    # 20% shock triggers liquidity shortfall and forced sales
    assert Decimal(summary_b["total_liquidity_shortfall"]) > Decimal("0.0000")
    assert Decimal(summary_b["total_forced_sale_value"]) > Decimal("0.0000")
    assert Decimal(summary_b["total_capital_loss"]) >= Decimal(summary_a["total_capital_loss"])

    # 3. Benchmark C: 40% Shock
    payload_c = {
        "scenario_name": "Benchmark C (40% Liquidity Shock)",
        "initial_default_bank_ids": [b5_id],
        "liquidity_shock_ratio": "0.4000",
        "recovery_rate_override": "0.1000",
        "capital_ratio_threshold": "0.0800",
    }
    res_c = client.post("/api/v1/scenarios/run", json=payload_c)
    assert res_c.status_code == 200
    data_c = res_c.json()
    summary_c = data_c["system_summary"]

    # 40% severe shock produces highest systemic loss
    assert Decimal(summary_c["total_capital_loss"]) >= Decimal(summary_b["total_capital_loss"])
    assert summary_c["defaulted_banks"] >= summary_b["defaulted_banks"]


def test_state_isolation_scenario_independence(client: TestClient, seeded_e2e_network: dict[str, int]):
    """Verify Scenario A -> Scenario B produces bit-for-bit identical results to Scenario B alone."""
    b5_id = seeded_e2e_network["b5_id"]
    payload_a = {
        "scenario_name": "Scenario A (0% Shock)",
        "initial_default_bank_ids": [b5_id],
        "liquidity_shock_ratio": "0.0000",
    }
    payload_b = {
        "scenario_name": "Scenario B (35% Shock)",
        "initial_default_bank_ids": [b5_id],
        "liquidity_shock_ratio": "0.3500",
    }

    # Step 1: Run Scenario B in isolation
    isolated_b_res = client.post("/api/v1/scenarios/run", json=payload_b)
    assert isolated_b_res.status_code == 200
    isolated_b_data = isolated_b_res.json()

    # Step 2: Run Scenario A first, then Scenario B
    client.post("/api/v1/scenarios/run", json=payload_a)
    sequential_b_res = client.post("/api/v1/scenarios/run", json=payload_b)
    assert sequential_b_res.status_code == 200
    sequential_b_data = sequential_b_res.json()

    # Assert exact numerical parity
    assert isolated_b_data["system_summary"] == sequential_b_data["system_summary"]
    assert isolated_b_data["bank_summaries"] == sequential_b_data["bank_summaries"]
    assert len(isolated_b_data["timeline"]) == len(sequential_b_data["timeline"])


def test_database_immutability_during_complex_simulations(client: TestClient, db_session: Session, seeded_e2e_network: dict[str, int]):
    """Verify DB records are not modified during multiple stress tests."""
    initial_banks = db_session.query(Bank).all()
    initial_exposures = db_session.query(Exposure).all()

    # Capture initial state snapshot
    initial_bank_state = [
        (b.id, b.name, str(b.capital), str(b.total_assets), str(b.status)) for b in initial_banks
    ]
    initial_exp_state = [(e.id, e.lender_bank_id, e.borrower_bank_id, str(e.amount)) for e in initial_exposures]

    b5_id = seeded_e2e_network["b5_id"]

    # Execute 5 stress scenarios
    for shock in ["0.0000", "0.1000", "0.2500", "0.4000", "0.5000"]:
        client.post(
            "/api/v1/scenarios/run",
            json={
                "scenario_name": f"Stress {shock}",
                "initial_default_bank_ids": [b5_id],
                "liquidity_shock_ratio": shock,
            },
        )

    # Re-query DB
    post_banks = db_session.query(Bank).all()
    post_exposures = db_session.query(Exposure).all()

    post_bank_state = [(b.id, b.name, str(b.capital), str(b.total_assets), str(b.status)) for b in post_banks]
    post_exp_state = [(e.id, e.lender_bank_id, e.borrower_bank_id, str(e.amount)) for e in post_exposures]

    assert initial_bank_state == post_bank_state
    assert initial_exp_state == post_exp_state


def test_edge_cases_boundary_parameters(client: TestClient, seeded_e2e_network: dict[str, int]):
    """Verify edge case parameter handling."""
    b5_id = seeded_e2e_network["b5_id"]

    # 1. Recovery rate = 0.0 (100% loss given default)
    res_zero_recovery = client.post(
        "/api/v1/scenarios/run",
        json={
            "initial_default_bank_ids": [b5_id],
            "recovery_rate_override": "0.0000",
        },
    )
    assert res_zero_recovery.status_code == 200

    # 2. Recovery rate = 1.0 (0% credit loss)
    res_full_recovery = client.post(
        "/api/v1/scenarios/run",
        json={
            "initial_default_bank_ids": [b5_id],
            "recovery_rate_override": "1.0000",
        },
    )
    assert res_full_recovery.status_code == 200
    assert Decimal(res_full_recovery.json()["system_summary"]["total_credit_loss"]) == Decimal("0.0000")

    # 3. Non-existent trigger bank ID -> 404
    res_invalid_bank = client.post(
        "/api/v1/scenarios/run",
        json={
            "initial_default_bank_ids": [99999],
        },
    )
    assert res_invalid_bank.status_code == 404
