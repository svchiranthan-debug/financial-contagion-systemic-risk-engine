"""
Optional development seed script for initial testing.

Creates 3 sample financial institutions (Bank A, Bank B, Bank C)
with amounts denominated in INR Crores (₹ Cr).

Usage:
    python backend/app/database/seed.py
    python backend/app/database/seed.py --url sqlite:///dev.db
    or
    python -m app.database.seed
"""

import argparse
import logging
import sys
from decimal import Decimal
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

# Ensure backend directory is in sys.path when executed directly
_backend_dir = str(Path(__file__).resolve().parent.parent.parent)
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)

from app.database.session import SessionLocal as default_SessionLocal  # noqa: E402
from app.models.bank import Bank, BankStatus  # noqa: E402
from app.models.exposure import Exposure  # noqa: E402

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# DISCLAIMER: Synthetic demonstration data for reproducible E2E tests and demo mode.
# Not real banking institutions or actual balance sheet filings.
DEMO_SYNTHETIC_BANKS = [
    {"name": "Demo Bank A", "capital": Decimal("1000.0000"), "total_assets": Decimal("10000.0000"), "total_liabilities": Decimal("9000.0000"), "cash": Decimal("1000.0000"), "risk_weighted_assets": Decimal("8000.0000"), "status": BankStatus.ACTIVE},
    {"name": "Demo Bank B", "capital": Decimal("600.0000"), "total_assets": Decimal("6000.0000"), "total_liabilities": Decimal("5400.0000"), "cash": Decimal("800.0000"), "risk_weighted_assets": Decimal("5000.0000"), "status": BankStatus.ACTIVE},
    {"name": "Demo Bank C", "capital": Decimal("500.0000"), "total_assets": Decimal("5000.0000"), "total_liabilities": Decimal("4500.0000"), "cash": Decimal("500.0000"), "risk_weighted_assets": Decimal("4000.0000"), "status": BankStatus.ACTIVE},
    {"name": "Demo Bank D", "capital": Decimal("400.0000"), "total_assets": Decimal("4000.0000"), "total_liabilities": Decimal("3600.0000"), "cash": Decimal("500.0000"), "risk_weighted_assets": Decimal("3000.0000"), "status": BankStatus.ACTIVE},
    {"name": "Demo Bank E", "capital": Decimal("800.0000"), "total_assets": Decimal("6000.0000"), "total_liabilities": Decimal("4700.0000"), "cash": Decimal("500.0000"), "risk_weighted_assets": Decimal("6000.0000"), "status": BankStatus.ACTIVE},
]

DEMO_SYNTHETIC_EXPOSURES = [
    {"lender": "Demo Bank A", "borrower": "Demo Bank B", "amount": Decimal("500.0000"), "recovery_rate": Decimal("0.1000")},
    {"lender": "Demo Bank C", "borrower": "Demo Bank B", "amount": Decimal("150.0000"), "recovery_rate": Decimal("0.0000")},
    {"lender": "Demo Bank D", "borrower": "Demo Bank A", "amount": Decimal("200.0000"), "recovery_rate": Decimal("0.2500")},
    {"lender": "Demo Bank B", "borrower": "Demo Bank E", "amount": Decimal("300.0000"), "recovery_rate": Decimal("0.2000")},
]

SAMPLE_BANKS = [
    {
        "name": "Bank A",
        "capital": Decimal("12000.0000"),
        "total_assets": Decimal("100000.0000"),
        "total_liabilities": Decimal("88000.0000"),
        "cash": Decimal("15000.0000"),
        "risk_weighted_assets": Decimal("65000.0000"),
        "status": BankStatus.ACTIVE,
    },
    {
        "name": "Bank B",
        "capital": Decimal("8000.0000"),
        "total_assets": Decimal("75000.0000"),
        "total_liabilities": Decimal("67000.0000"),
        "cash": Decimal("9000.0000"),
        "risk_weighted_assets": Decimal("50000.0000"),
        "status": BankStatus.ACTIVE,
    },
    {
        "name": "Bank C",
        "capital": Decimal("5000.0000"),
        "total_assets": Decimal("45000.0000"),
        "total_liabilities": Decimal("40000.0000"),
        "cash": Decimal("4500.0000"),
        "risk_weighted_assets": Decimal("32000.0000"),
        "status": BankStatus.ACTIVE,
    },
]


def seed_development_banks(db: Session) -> list[Bank]:
    """Seed Bank A, Bank B, Bank C if they do not already exist."""
    created_banks: list[Bank] = []
    for bank_data in SAMPLE_BANKS:
        existing = db.query(Bank).filter(Bank.name == bank_data["name"]).first()
        if not existing:
            bank = Bank(**bank_data)
            db.add(bank)
            created_banks.append(bank)
            logger.info("Queued bank for creation: %s", bank_data["name"])
        else:
            logger.info("Bank already exists: %s (id=%d)", existing.name, existing.id)

    if created_banks:
        db.commit()
        for b in created_banks:
            db.refresh(b)
        logger.info("Successfully seeded %d banks.", len(created_banks))
    else:
        logger.info("No new banks were seeded.")

def seed_deterministic_demo_network(db: Session) -> dict[str, int]:
    """Seed synthetic 5-bank demo network and bilateral exposures."""
    bank_map: dict[str, int] = {}
    for b_data in DEMO_SYNTHETIC_BANKS:
        existing = db.query(Bank).filter(Bank.name == b_data["name"]).first()
        if not existing:
            bank = Bank(**b_data)
            db.add(bank)
            db.flush()
            bank_map[bank.name] = bank.id
        else:
            bank_map[existing.name] = existing.id

    for exp_data in DEMO_SYNTHETIC_EXPOSURES:
        lender_id = bank_map[exp_data["lender"]]
        borrower_id = bank_map[exp_data["borrower"]]
        existing_exp = db.query(Exposure).filter(
            Exposure.lender_bank_id == lender_id,
            Exposure.borrower_bank_id == borrower_id,
        ).first()
        if not existing_exp:
            exposure = Exposure(
                lender_bank_id=lender_id,
                borrower_bank_id=borrower_id,
                amount=exp_data["amount"],
                recovery_rate=exp_data["recovery_rate"],
            )
            db.add(exposure)

    db.commit()
    logger.info("Successfully seeded synthetic demo network with %d banks and %d claims.", len(DEMO_SYNTHETIC_BANKS), len(DEMO_SYNTHETIC_EXPOSURES))
    return bank_map


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed sample development banks.")
    parser.add_argument(
        "--url",
        type=str,
        default=None,
        help="Optional database URL override (e.g. sqlite:///dev.db or postgresql://...)",
    )
    args = parser.parse_args()

    if args.url:
        custom_engine = create_engine(args.url)
        session_factory = sessionmaker(bind=custom_engine)
    else:
        session_factory = default_SessionLocal

    db = session_factory()
    try:
        seed_development_banks(db)
    except Exception as exc:
        logger.error("Database seeding failed: %s", exc)
        sys.exit(1)
    finally:
        db.close()
