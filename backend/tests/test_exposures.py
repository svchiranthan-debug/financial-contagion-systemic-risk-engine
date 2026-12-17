from decimal import Decimal
import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def sample_banks(client: TestClient) -> dict[str, int]:
    """Helper fixture to create two test banks and return their IDs."""
    b1 = client.post(
        "/api/v1/banks",
        json={
            "name": "Lender Bank",
            "capital": "10000.0000",
            "total_assets": "80000.0000",
            "total_liabilities": "70000.0000",
            "cash": "12000.0000",
            "risk_weighted_assets": "50000.0000",
            "status": "ACTIVE",
        },
    ).json()

    b2 = client.post(
        "/api/v1/banks",
        json={
            "name": "Borrower Bank",
            "capital": "6000.0000",
            "total_assets": "50000.0000",
            "total_liabilities": "44000.0000",
            "cash": "7000.0000",
            "risk_weighted_assets": "35000.0000",
            "status": "ACTIVE",
        },
    ).json()

    return {"lender_id": b1["id"], "borrower_id": b2["id"]}


def test_create_valid_exposure(client: TestClient, sample_banks: dict[str, int]) -> None:
    """Test successful creation of a valid interbank exposure."""
    payload = {
        "lender_bank_id": sample_banks["lender_id"],
        "borrower_bank_id": sample_banks["borrower_id"],
        "amount": "500.0000",
        "recovery_rate": "0.4000",
    }
    response = client.post("/api/v1/exposures", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["id"] is not None
    assert data["lender_bank_id"] == sample_banks["lender_id"]
    assert data["borrower_bank_id"] == sample_banks["borrower_id"]
    assert Decimal(str(data["amount"])) == Decimal("500.0000")
    assert Decimal(str(data["recovery_rate"])) == Decimal("0.4000")
    assert "created_at" in data


def test_get_exposure_by_id(client: TestClient, sample_banks: dict[str, int]) -> None:
    """Test retrieving an exposure by ID."""
    payload = {
        "lender_bank_id": sample_banks["lender_id"],
        "borrower_bank_id": sample_banks["borrower_id"],
        "amount": "1200.0000",
        "recovery_rate": "0.5500",
    }
    created = client.post("/api/v1/exposures", json=payload).json()
    exposure_id = created["id"]

    response = client.get(f"/api/v1/exposures/{exposure_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == exposure_id
    assert Decimal(str(data["amount"])) == Decimal("1200.0000")
    assert Decimal(str(data["recovery_rate"])) == Decimal("0.5500")


def test_list_exposures(client: TestClient, sample_banks: dict[str, int]) -> None:
    """Test listing all interbank exposures."""
    # Create third bank
    b3 = client.post(
        "/api/v1/banks",
        json={
            "name": "Intermediary Bank",
            "capital": "4000.0000",
            "total_assets": "30000.0000",
            "total_liabilities": "26000.0000",
            "cash": "3000.0000",
            "risk_weighted_assets": "20000.0000",
            "status": "ACTIVE",
        },
    ).json()

    exp1 = {
        "lender_bank_id": sample_banks["lender_id"],
        "borrower_bank_id": sample_banks["borrower_id"],
        "amount": "300.0000",
        "recovery_rate": "0.5000",
    }
    exp2 = {
        "lender_bank_id": sample_banks["borrower_id"],
        "borrower_bank_id": b3["id"],
        "amount": "150.0000",
        "recovery_rate": "0.3000",
    }
    client.post("/api/v1/exposures", json=exp1)
    client.post("/api/v1/exposures", json=exp2)

    response = client.get("/api/v1/exposures")
    assert response.status_code == 200
    exposures = response.json()
    assert len(exposures) == 2


def test_reject_negative_exposure_amount(client: TestClient, sample_banks: dict[str, int]) -> None:
    """Test that negative or zero exposure amount is rejected with 422."""
    payload_negative = {
        "lender_bank_id": sample_banks["lender_id"],
        "borrower_bank_id": sample_banks["borrower_id"],
        "amount": "-500.0000",
        "recovery_rate": "0.4000",
    }
    res_neg = client.post("/api/v1/exposures", json=payload_negative)
    assert res_neg.status_code == 422

    payload_zero = {
        "lender_bank_id": sample_banks["lender_id"],
        "borrower_bank_id": sample_banks["borrower_id"],
        "amount": "0.0000",
        "recovery_rate": "0.4000",
    }
    res_zero = client.post("/api/v1/exposures", json=payload_zero)
    assert res_zero.status_code == 422


def test_reject_invalid_recovery_rate(client: TestClient, sample_banks: dict[str, int]) -> None:
    """Test that recovery rate outside [0, 1] is rejected with 422."""
    payload_high = {
        "lender_bank_id": sample_banks["lender_id"],
        "borrower_bank_id": sample_banks["borrower_id"],
        "amount": "500.0000",
        "recovery_rate": "1.2500",
    }
    res_high = client.post("/api/v1/exposures", json=payload_high)
    assert res_high.status_code == 422

    payload_low = {
        "lender_bank_id": sample_banks["lender_id"],
        "borrower_bank_id": sample_banks["borrower_id"],
        "amount": "500.0000",
        "recovery_rate": "-0.1000",
    }
    res_low = client.post("/api/v1/exposures", json=payload_low)
    assert res_low.status_code == 422


def test_reject_self_exposure(client: TestClient, sample_banks: dict[str, int]) -> None:
    """Test that self-exposure (lender == borrower) is rejected."""
    payload = {
        "lender_bank_id": sample_banks["lender_id"],
        "borrower_bank_id": sample_banks["lender_id"],
        "amount": "500.0000",
        "recovery_rate": "0.4000",
    }
    response = client.post("/api/v1/exposures", json=payload)
    assert response.status_code == 422


def test_reject_exposure_to_nonexistent_lender(client: TestClient, sample_banks: dict[str, int]) -> None:
    """Test that an exposure with a nonexistent lender returns 404."""
    payload = {
        "lender_bank_id": 99999,
        "borrower_bank_id": sample_banks["borrower_id"],
        "amount": "500.0000",
        "recovery_rate": "0.4000",
    }
    response = client.post("/api/v1/exposures", json=payload)
    assert response.status_code == 404
    assert "lender bank" in response.json()["detail"].lower()


def test_reject_exposure_to_nonexistent_borrower(client: TestClient, sample_banks: dict[str, int]) -> None:
    """Test that an exposure with a nonexistent borrower returns 404."""
    payload = {
        "lender_bank_id": sample_banks["lender_id"],
        "borrower_bank_id": 99999,
        "amount": "500.0000",
        "recovery_rate": "0.4000",
    }
    response = client.post("/api/v1/exposures", json=payload)
    assert response.status_code == 404
    assert "borrower bank" in response.json()["detail"].lower()


def test_get_nonexistent_exposure(client: TestClient) -> None:
    """Test that requesting a nonexistent exposure returns 404 Not Found."""
    response = client.get("/api/v1/exposures/88888")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()
