from decimal import Decimal
from fastapi.testclient import TestClient


def test_create_valid_bank(client: TestClient) -> None:
    """Test successful creation of a valid bank."""
    payload = {
        "name": "State Bank of Risk",
        "capital": "15000.5000",
        "total_assets": "120000.0000",
        "total_liabilities": "104999.5000",
        "cash": "18000.0000",
        "risk_weighted_assets": "80000.0000",
        "status": "ACTIVE",
    }
    response = client.post("/api/v1/banks", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["id"] is not None
    assert data["name"] == "State Bank of Risk"
    assert Decimal(str(data["capital"])) == Decimal("15000.5000")
    assert Decimal(str(data["total_assets"])) == Decimal("120000.0000")
    assert Decimal(str(data["total_liabilities"])) == Decimal("104999.5000")
    assert Decimal(str(data["cash"])) == Decimal("18000.0000")
    assert Decimal(str(data["risk_weighted_assets"])) == Decimal("80000.0000")
    assert data["status"] == "ACTIVE"
    assert "created_at" in data
    assert "updated_at" in data


def test_get_bank_by_id(client: TestClient) -> None:
    """Test retrieving an existing bank by ID."""
    create_payload = {
        "name": "Apex Central Bank",
        "capital": "25000.0000",
        "total_assets": "200000.0000",
        "total_liabilities": "175000.0000",
        "cash": "30000.0000",
        "risk_weighted_assets": "110000.0000",
        "status": "ACTIVE",
    }
    created = client.post("/api/v1/banks", json=create_payload).json()
    bank_id = created["id"]

    response = client.get(f"/api/v1/banks/{bank_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == bank_id
    assert data["name"] == "Apex Central Bank"
    assert Decimal(str(data["capital"])) == Decimal("25000.0000")


def test_list_banks(client: TestClient) -> None:
    """Test listing multiple banks."""
    b1 = {
        "name": "Bank Alpha",
        "capital": "10000.0000",
        "total_assets": "80000.0000",
        "total_liabilities": "70000.0000",
        "cash": "12000.0000",
        "risk_weighted_assets": "50000.0000",
        "status": "ACTIVE",
    }
    b2 = {
        "name": "Bank Beta",
        "capital": "6000.0000",
        "total_assets": "50000.0000",
        "total_liabilities": "44000.0000",
        "cash": "7000.0000",
        "risk_weighted_assets": "35000.0000",
        "status": "DISTRESSED",
    }
    client.post("/api/v1/banks", json=b1)
    client.post("/api/v1/banks", json=b2)

    response = client.get("/api/v1/banks")
    assert response.status_code == 200
    banks = response.json()
    assert len(banks) == 2
    names = [b["name"] for b in banks]
    assert "Bank Alpha" in names
    assert "Bank Beta" in names


def test_reject_negative_capital(client: TestClient) -> None:
    """Test that negative capital is rejected with 422 Unprocessable Entity."""
    payload = {
        "name": "Insolvent Bank",
        "capital": "-500.0000",
        "total_assets": "50000.0000",
        "total_liabilities": "50500.0000",
        "cash": "1000.0000",
        "risk_weighted_assets": "30000.0000",
        "status": "ACTIVE",
    }
    response = client.post("/api/v1/banks", json=payload)
    assert response.status_code == 422


def test_reject_invalid_bank_status(client: TestClient) -> None:
    """Test that an unrecognized status string is rejected with 422."""
    payload = {
        "name": "Unknown Status Bank",
        "capital": "5000.0000",
        "total_assets": "50000.0000",
        "total_liabilities": "45000.0000",
        "cash": "5000.0000",
        "risk_weighted_assets": "30000.0000",
        "status": "BANKRUPT_INVALID_STATUS",
    }
    response = client.post("/api/v1/banks", json=payload)
    assert response.status_code == 422


def test_reject_duplicate_bank_name(client: TestClient) -> None:
    """Test that creating a bank with an existing name returns 409 Conflict."""
    payload = {
        "name": "Unique Bank Name",
        "capital": "5000.0000",
        "total_assets": "50000.0000",
        "total_liabilities": "45000.0000",
        "cash": "5000.0000",
        "risk_weighted_assets": "30000.0000",
        "status": "ACTIVE",
    }
    res1 = client.post("/api/v1/banks", json=payload)
    assert res1.status_code == 201

    res2 = client.post("/api/v1/banks", json=payload)
    assert res2.status_code == 409
    assert "already exists" in res2.json()["detail"]


def test_get_nonexistent_bank(client: TestClient) -> None:
    """Test that requesting a nonexistent bank returns 404 Not Found."""
    response = client.get("/api/v1/banks/99999")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()
