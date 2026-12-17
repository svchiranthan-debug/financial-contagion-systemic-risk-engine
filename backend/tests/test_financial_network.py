"""
Unit tests for the NetworkX financial network topology module.
"""

from decimal import Decimal
import pytest

from app.graph.financial_network import FinancialNetwork
from app.models.bank import BankStatus
from tests.test_network_fixtures import get_deterministic_5bank_network


def test_build_network_from_fixtures() -> None:
    """Test constructing FinancialNetwork from dict fixtures."""
    banks, exposures = get_deterministic_5bank_network()
    network = FinancialNetwork.build_from_entities(banks, exposures)

    metrics = network.get_network_metrics()
    assert metrics["node_count"] == 5
    assert metrics["edge_count"] == 4
    assert metrics["total_exposure_amount"] == Decimal("1150.0000")
    assert metrics["is_directed_acyclic"] is True


def test_get_creditors_and_borrowers() -> None:
    """Test creditor (predecessor) and borrower (successor) queries."""
    banks, exposures = get_deterministic_5bank_network()
    network = FinancialNetwork.build_from_entities(banks, exposures)

    # Bank B (id=2) has incoming exposures from Bank A (id=1) and Bank C (id=3)
    creditors = network.get_creditors(borrower_bank_id=2)
    creditor_ids = [c[0] for c in creditors]
    assert set(creditor_ids) == {1, 3}

    # Bank B (id=2) has outgoing exposure to Bank E (id=5)
    borrowers = network.get_borrowers(lender_bank_id=2)
    assert len(borrowers) == 1
    assert borrowers[0][0] == 5
    assert borrowers[0][1] == Decimal("300.0000")


def test_reject_self_exposure_in_network() -> None:
    """Test that self-exposure raises ValueError in FinancialNetwork."""
    network = FinancialNetwork()
    network.add_bank(1, "Bank A", Decimal("100"), Decimal("100"), Decimal("100"), Decimal("100"), Decimal("100"))

    with pytest.raises(ValueError, match="Self-exposure is invalid"):
        network.add_exposure(1, 1, Decimal("50"), Decimal("0.2"))
