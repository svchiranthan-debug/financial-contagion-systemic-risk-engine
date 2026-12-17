"""
Deterministic financial network test fixtures.

Contains a carefully calibrated 5-bank topology demonstrating multi-round
credit contagion cascade propagation with exact mathematical verification.
"""

from decimal import Decimal
from typing import Any, Dict, List, Tuple
from app.models.bank import BankStatus


def get_deterministic_5bank_network() -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Returns (banks, exposures) for a 5-bank network designed for exact cascade testing.

    Topology & Loss Transmission:
        Bank E (Trigger) -> Defaulted in Round 0.
        Bank B lends to Bank E (₹300 Cr, rec 0.20) -> Loss ₹240 Cr -> B defaults in Round 1.
        Bank A lends to Bank B (₹500 Cr, rec 0.10) -> Loss ₹450 Cr -> A defaults in Round 2.
        Bank C lends to Bank B (₹150 Cr, rec 0.00) -> Loss ₹150 Cr -> C distressed in Round 2.
        Bank D lends to Bank A (₹200 Cr, rec 0.25) -> Loss ₹150 Cr -> D distressed in Round 3.
    """
    banks: List[Dict[str, Any]] = [
        {
            "id": 1,
            "name": "Bank A",
            "capital": Decimal("1000.0000"),
            "total_assets": Decimal("10000.0000"),
            "total_liabilities": Decimal("9000.0000"),
            "cash": Decimal("1500.0000"),
            "risk_weighted_assets": Decimal("8000.0000"),
            "status": BankStatus.ACTIVE,
        },
        {
            "id": 2,
            "name": "Bank B",
            "capital": Decimal("600.0000"),
            "total_assets": Decimal("6000.0000"),
            "total_liabilities": Decimal("5400.0000"),
            "cash": Decimal("800.0000"),
            "risk_weighted_assets": Decimal("5000.0000"),
            "status": BankStatus.ACTIVE,
        },
        {
            "id": 3,
            "name": "Bank C",
            "capital": Decimal("500.0000"),
            "total_assets": Decimal("5000.0000"),
            "total_liabilities": Decimal("4500.0000"),
            "cash": Decimal("600.0000"),
            "risk_weighted_assets": Decimal("4000.0000"),
            "status": BankStatus.ACTIVE,
        },
        {
            "id": 4,
            "name": "Bank D",
            "capital": Decimal("400.0000"),
            "total_assets": Decimal("4000.0000"),
            "total_liabilities": Decimal("3600.0000"),
            "cash": Decimal("500.0000"),
            "risk_weighted_assets": Decimal("3000.0000"),
            "status": BankStatus.ACTIVE,
        },
        {
            "id": 5,
            "name": "Bank E",
            "capital": Decimal("800.0000"),
            "total_assets": Decimal("8000.0000"),
            "total_liabilities": Decimal("7200.0000"),
            "cash": Decimal("1000.0000"),
            "risk_weighted_assets": Decimal("6000.0000"),
            "status": BankStatus.ACTIVE,
        },
    ]

    exposures: List[Dict[str, Any]] = [
        # Bank B lends to Bank E
        {
            "id": 1,
            "lender_bank_id": 2,
            "borrower_bank_id": 5,
            "amount": Decimal("300.0000"),
            "recovery_rate": Decimal("0.2000"),
        },
        # Bank A lends to Bank B
        {
            "id": 2,
            "lender_bank_id": 1,
            "borrower_bank_id": 2,
            "amount": Decimal("500.0000"),
            "recovery_rate": Decimal("0.1000"),
        },
        # Bank C lends to Bank B
        {
            "id": 3,
            "lender_bank_id": 3,
            "borrower_bank_id": 2,
            "amount": Decimal("150.0000"),
            "recovery_rate": Decimal("0.0000"),
        },
        # Bank D lends to Bank A
        {
            "id": 4,
            "lender_bank_id": 4,
            "borrower_bank_id": 1,
            "amount": Decimal("200.0000"),
            "recovery_rate": Decimal("0.2500"),
        },
    ]

    return banks, exposures
