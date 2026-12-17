"""
API integration tests for Scenario execution and Stress Testing endpoints.
"""

from decimal import Decimal
import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def populated_network(client: TestClient) -> dict[str, int]:
    """Helper fixture creating a 3-bank network with exposures."""
    b1 = client.post(
        "/api/v1/banks",
        json={
            "name": "API Bank 1",
            "capital": "1000.0000",
            "total_assets": "10000.0000",
            "total_liabilities": "9000.0000",
            "cash": "1000.0000",
            "risk_weighted_assets": "8000.0000",
            "status": "ACTIVE",
        },
    ).json()

    b2 = client.post(
        "/api/v1/banks",
        json={
            "name": "API Bank 2",
            "capital": "600.0000",
            "total_assets": "6000.0000",
            "total_liabilities": "5400.0000",
            "cash": "800.0000",
            "risk_weighted_assets": "5000.0000",
            "status": "ACTIVE",
        },
    ).json()

    b3 = client.post(
        "/api/v1/banks",
        json={
            "name": "API Bank 3",
            "capital": "400.0000",
            "total_assets": "4000.0000",
            "total_liabilities": "3600.0000",
            "cash": "500.0000",
            "risk_weighted_assets": "3000.0000",
            "status": "ACTIVE",
        },
    ).json()

    # b1 lends to b2
    client.post(
        "/api/v1/exposures",
        json={
            "lender_bank_id": b1["id"],
            "borrower_bank_id": b2["id"],
            "amount": "400.0000",
            "recovery_rate": "0.1000",
        },
    )

    # b2 lends to b3
    client.post(
        "/api/v1/exposures",
        json={
            "lender_bank_id": b2["id"],
            "borrower_bank_id": b3["id"],
            "amount": "300.0000",
            "recovery_rate": "0.2000",
        },
    )

    return {"b1_id": b1["id"], "b2_id": b2["id"], "b3_id": b3["id"]}


def test_api_run_scenario_success(client: TestClient, populated_network: dict[str, int]) -> None:
    """Test POST /api/v1/scenarios/run executes successfully."""
    payload = {
        "initial_default_bank_ids": [populated_network["b3_id"]],
        "scenario_name": "API Contagion Run",
        "capital_ratio_threshold": "0.0800",
    }
    response = client.post("/api/v1/scenarios/run", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["scenario"]["scenario_name"] == "API Contagion Run"
    assert data["scenario"]["initial_default_bank_ids"] == [populated_network["b3_id"]]
    assert "system_summary" in data
    assert data["system_summary"]["total_banks"] == 3
    assert "timeline" in data
    assert "bank_summaries" in data


def test_api_run_scenario_multiple_initial_defaults(client: TestClient, populated_network: dict[str, int]) -> None:
    """Test POST /api/v1/scenarios/run with multiple initial shock banks."""
    payload = {
        "initial_default_bank_ids": [populated_network["b1_id"], populated_network["b3_id"]],
        "scenario_name": "Joint Shock API Test",
    }
    response = client.post("/api/v1/scenarios/run", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert set(data["scenario"]["initial_default_bank_ids"]) == {populated_network["b1_id"], populated_network["b3_id"]}


def test_api_run_scenario_invalid_bank_id_404(client: TestClient, populated_network: dict[str, int]) -> None:
    """Test POST /api/v1/scenarios/run returns 404 for nonexistent bank ID."""
    payload = {
        "initial_default_bank_ids": [99999],
        "scenario_name": "Invalid Bank Scenario",
    }
    response = client.post("/api/v1/scenarios/run", json=payload)
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_api_run_scenario_invalid_recovery_rate_422(client: TestClient, populated_network: dict[str, int]) -> None:
    """Test POST /api/v1/scenarios/run returns 422 for out-of-bounds recovery rate."""
    payload = {
        "initial_default_bank_ids": [populated_network["b3_id"]],
        "recovery_rate_override": "1.5000",
    }
    response = client.post("/api/v1/scenarios/run", json=payload)
    assert response.status_code == 422


def test_api_stress_test_recovery_rate_matrix(client: TestClient, populated_network: dict[str, int]) -> None:
    """Test POST /api/v1/stress-tests/recovery-rate runs parameter sweep."""
    payload = {
        "initial_default_bank_ids": [populated_network["b3_id"]],
        "recovery_rates": ["0.5000", "0.2000", "0.0000"],
        "scenario_name": "API Recovery Stress Test",
    }
    response = client.post("/api/v1/stress-tests/recovery-rate", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["base_scenario_name"] == "API Recovery Stress Test"
    assert len(data["rows"]) == 3
    assert Decimal(str(data["rows"][0]["recovery_rate"])) == Decimal("0.5000")
    assert Decimal(str(data["rows"][2]["recovery_rate"])) == Decimal("0.0000")


def test_api_stress_test_invalid_bank_404(client: TestClient) -> None:
    """Test POST /api/v1/stress-tests/recovery-rate returns 404 for nonexistent bank ID."""
    payload = {
        "initial_default_bank_ids": [99999],
        "recovery_rates": ["0.5000", "0.2000"],
    }
    response = client.post("/api/v1/stress-tests/recovery-rate", json=payload)
    assert response.status_code == 404
