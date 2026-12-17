"""
Comprehensive unit tests for the deterministic financial contagion engine.
"""

from decimal import Decimal
import pytest
from sqlalchemy.orm import Session

from app.engine.contagion import ContagionEngine, run_contagion_from_db
from app.models.bank import Bank, BankStatus
from app.models.exposure import Exposure
from tests.test_network_fixtures import get_deterministic_5bank_network


def test_no_exposure_no_contagion() -> None:
    """1. No exposure means no contagion."""
    banks = [
        {"id": 1, "name": "Bank A", "capital": Decimal("1000"), "total_assets": Decimal("10000"), "total_liabilities": Decimal("9000"), "cash": Decimal("1000"), "risk_weighted_assets": Decimal("5000"), "status": BankStatus.ACTIVE},
        {"id": 2, "name": "Bank B", "capital": Decimal("800"), "total_assets": Decimal("8000"), "total_liabilities": Decimal("7200"), "cash": Decimal("800"), "risk_weighted_assets": Decimal("4000"), "status": BankStatus.ACTIVE},
    ]
    exposures: list[dict] = []

    engine = ContagionEngine(banks=banks, exposures=exposures)
    result = engine.propagate(initial_default_bank_id=1)

    assert result.defaulted_bank_ids == [1]
    assert result.distressed_bank_ids == []
    assert result.total_capital_loss == Decimal("0.0000")
    assert result.total_propagation_rounds == 0
    assert len(result.events) == 0


def test_counterparty_loss_calculation() -> None:
    """2. A bank default causes a counterparty loss: loss = amount * (1 - recovery_rate)."""
    banks = [
        {"id": 1, "name": "Bank A (Lender)", "capital": Decimal("1000.0000"), "total_assets": Decimal("10000"), "total_liabilities": Decimal("9000"), "cash": Decimal("1000"), "risk_weighted_assets": Decimal("5000.0000"), "status": BankStatus.ACTIVE},
        {"id": 2, "name": "Bank B (Borrower)", "capital": Decimal("500.0000"), "total_assets": Decimal("5000"), "total_liabilities": Decimal("4500"), "cash": Decimal("500"), "risk_weighted_assets": Decimal("3000.0000"), "status": BankStatus.ACTIVE},
    ]
    exposures = [
        {"id": 1, "lender_bank_id": 1, "borrower_bank_id": 2, "amount": Decimal("500.0000"), "recovery_rate": Decimal("0.2000")}
    ]

    engine = ContagionEngine(banks=banks, exposures=exposures)
    result = engine.propagate(initial_default_bank_id=2)

    assert len(result.events) == 1
    event = result.events[0]
    expected_loss = Decimal("500.0000") * (Decimal("1.0000") - Decimal("0.2000"))  # ₹400 Cr
    assert event.loss_amount == expected_loss
    assert result.total_capital_loss == expected_loss


def test_recovery_rate_applied_correctly() -> None:
    """3. Recovery rate is applied correctly across boundary values (0.0 and 1.0)."""
    banks = [
        {"id": 1, "name": "Bank A", "capital": Decimal("1000"), "total_assets": Decimal("10000"), "total_liabilities": Decimal("9000"), "cash": Decimal("1000"), "risk_weighted_assets": Decimal("5000"), "status": BankStatus.ACTIVE},
        {"id": 2, "name": "Bank B", "capital": Decimal("800"), "total_assets": Decimal("8000"), "total_liabilities": Decimal("7200"), "cash": Decimal("800"), "risk_weighted_assets": Decimal("4000"), "status": BankStatus.ACTIVE},
        {"id": 3, "name": "Bank C", "capital": Decimal("500"), "total_assets": Decimal("5000"), "total_liabilities": Decimal("4500"), "cash": Decimal("500"), "risk_weighted_assets": Decimal("3000"), "status": BankStatus.ACTIVE},
    ]
    exposures = [
        # Full recovery (1.0) -> Loss = 0
        {"id": 1, "lender_bank_id": 1, "borrower_bank_id": 3, "amount": Decimal("300.0000"), "recovery_rate": Decimal("1.0000")},
        # Zero recovery (0.0) -> Loss = 300
        {"id": 2, "lender_bank_id": 2, "borrower_bank_id": 3, "amount": Decimal("300.0000"), "recovery_rate": Decimal("0.0000")},
    ]

    engine = ContagionEngine(banks=banks, exposures=exposures)
    result = engine.propagate(initial_default_bank_id=3)

    summary_a = result.bank_summaries[1]
    summary_b = result.bank_summaries[2]

    assert summary_a.total_loss_absorbed == Decimal("0.0000")
    assert summary_a.final_capital == Decimal("1000.0000")
    assert summary_b.total_loss_absorbed == Decimal("300.0000")
    assert summary_b.final_capital == Decimal("500.0000")


def test_capital_decreases_by_loss() -> None:
    """4. Capital decreases by exactly the calculated loss amount."""
    banks = [
        {"id": 1, "name": "Bank A", "capital": Decimal("1000.0000"), "total_assets": Decimal("10000"), "total_liabilities": Decimal("9000"), "cash": Decimal("1000"), "risk_weighted_assets": Decimal("5000.0000"), "status": BankStatus.ACTIVE},
        {"id": 2, "name": "Bank B", "capital": Decimal("500.0000"), "total_assets": Decimal("5000"), "total_liabilities": Decimal("4500"), "cash": Decimal("500"), "risk_weighted_assets": Decimal("3000.0000"), "status": BankStatus.ACTIVE},
    ]
    exposures = [
        {"id": 1, "lender_bank_id": 1, "borrower_bank_id": 2, "amount": Decimal("250.0000"), "recovery_rate": Decimal("0.4000")}
    ]

    engine = ContagionEngine(banks=banks, exposures=exposures)
    result = engine.propagate(initial_default_bank_id=2)

    event = result.events[0]
    assert event.capital_before == Decimal("1000.0000")
    assert event.loss_amount == Decimal("150.0000")
    assert event.capital_after == Decimal("850.0000")
    assert result.bank_summaries[1].final_capital == Decimal("850.0000")


def test_capital_ratio_recalculated_correctly() -> None:
    """5. Capital ratio is recalculated correctly: (capital - loss) / RWA."""
    banks = [
        {"id": 1, "name": "Bank A", "capital": Decimal("1000.0000"), "total_assets": Decimal("10000"), "total_liabilities": Decimal("9000"), "cash": Decimal("1000"), "risk_weighted_assets": Decimal("5000.0000"), "status": BankStatus.ACTIVE},
        {"id": 2, "name": "Bank B", "capital": Decimal("500.0000"), "total_assets": Decimal("5000"), "total_liabilities": Decimal("4500"), "cash": Decimal("500"), "risk_weighted_assets": Decimal("3000.0000"), "status": BankStatus.ACTIVE},
    ]
    exposures = [
        {"id": 1, "lender_bank_id": 1, "borrower_bank_id": 2, "amount": Decimal("500.0000"), "recovery_rate": Decimal("0.0000")}
    ]

    engine = ContagionEngine(banks=banks, exposures=exposures)
    result = engine.propagate(initial_default_bank_id=2)

    summary_a = result.bank_summaries[1]
    assert summary_a.initial_capital_ratio == Decimal("1000.0000") / Decimal("5000.0000")  # 0.20 (20%)
    assert summary_a.final_capital_ratio == Decimal("500.0000") / Decimal("5000.0000")     # 0.10 (10%)


def test_breach_threshold_becomes_defaulted() -> None:
    """6. A bank whose capital ratio drops below the threshold becomes DEFAULTED."""
    # Bank A: Capital = 600, RWA = 8000 (Init ratio = 7.5%, already below 8% or drops below)
    # Bank A: Capital = 800, RWA = 8000 (Init ratio = 10%). Threshold = 8% (Min capital = 640).
    # Loss = 200 -> Capital = 600 -> Ratio = 600 / 8000 = 7.5% < 8% -> DEFAULTED
    banks = [
        {"id": 1, "name": "Bank A", "capital": Decimal("800.0000"), "total_assets": Decimal("10000"), "total_liabilities": Decimal("9200"), "cash": Decimal("1000"), "risk_weighted_assets": Decimal("8000.0000"), "status": BankStatus.ACTIVE},
        {"id": 2, "name": "Bank B", "capital": Decimal("500.0000"), "total_assets": Decimal("5000"), "total_liabilities": Decimal("4500"), "cash": Decimal("500"), "risk_weighted_assets": Decimal("3000.0000"), "status": BankStatus.ACTIVE},
    ]
    exposures = [
        {"id": 1, "lender_bank_id": 1, "borrower_bank_id": 2, "amount": Decimal("200.0000"), "recovery_rate": Decimal("0.0000")}
    ]

    engine = ContagionEngine(banks=banks, exposures=exposures, default_capital_ratio_threshold=Decimal("0.08"))
    result = engine.propagate(initial_default_bank_id=2)

    assert 1 in result.defaulted_bank_ids
    assert result.bank_summaries[1].final_status == BankStatus.DEFAULTED
    assert result.bank_summaries[1].default_round == 1


def test_above_threshold_remains_active_or_distressed() -> None:
    """7. A bank that absorbs losses but stays above threshold becomes DISTRESSED."""
    # Bank A: Capital = 1000, RWA = 5000. Loss = 200 -> Capital = 800 -> Ratio = 16% >= 8% -> DISTRESSED
    banks = [
        {"id": 1, "name": "Bank A", "capital": Decimal("1000.0000"), "total_assets": Decimal("10000"), "total_liabilities": Decimal("9000"), "cash": Decimal("1000"), "risk_weighted_assets": Decimal("5000.0000"), "status": BankStatus.ACTIVE},
        {"id": 2, "name": "Bank B", "capital": Decimal("500.0000"), "total_assets": Decimal("5000"), "total_liabilities": Decimal("4500"), "cash": Decimal("500"), "risk_weighted_assets": Decimal("3000.0000"), "status": BankStatus.ACTIVE},
    ]
    exposures = [
        {"id": 1, "lender_bank_id": 1, "borrower_bank_id": 2, "amount": Decimal("200.0000"), "recovery_rate": Decimal("0.0000")}
    ]

    engine = ContagionEngine(banks=banks, exposures=exposures)
    result = engine.propagate(initial_default_bank_id=2)

    assert 1 not in result.defaulted_bank_ids
    assert 1 in result.distressed_bank_ids
    assert result.bank_summaries[1].final_status == BankStatus.DISTRESSED


def test_multi_round_cascade_propagation() -> None:
    """8. A default propagates across multiple rounds (Round 0 -> Round 1 -> Round 2 -> Round 3)."""
    banks, exposures = get_deterministic_5bank_network()
    engine = ContagionEngine(banks=banks, exposures=exposures, default_capital_ratio_threshold=Decimal("0.08"))

    # Initial default of Bank E (id=5)
    result = engine.propagate(initial_default_bank_id=5)

    # Verification of cascade rounds
    assert result.total_propagation_rounds == 3
    assert result.defaulted_bank_ids == [1, 2, 5]  # Bank A, Bank B, Bank E
    assert result.distressed_bank_ids == [3, 4]    # Bank C, Bank D

    # Verify default rounds
    assert result.bank_summaries[5].default_round == 0  # Initial trigger
    assert result.bank_summaries[2].default_round == 1  # Bank B failed in Round 1
    assert result.bank_summaries[1].default_round == 2  # Bank A failed in Round 2

    # Verify total loss: B loss (240) + A loss (450) + C loss (150) + D loss (150) = 990
    assert result.total_capital_loss == Decimal("990.0000")


def test_bank_never_defaulted_twice() -> None:
    """9. A bank is never processed as a newly defaulted entity more than once."""
    banks, exposures = get_deterministic_5bank_network()
    # Add an additional exposure from Bank B to Bank A
    exposures.append({
        "id": 99,
        "lender_bank_id": 2,  # Bank B
        "borrower_bank_id": 1,  # Bank A
        "amount": Decimal("100.0000"),
        "recovery_rate": Decimal("0.0000"),
    })
    engine = ContagionEngine(banks=banks, exposures=exposures)
    result = engine.propagate(initial_default_bank_id=5)

    # Bank B defaulted in round 1; when Bank A defaults in round 2, Bank B cannot default again
    defaulted_counts = [b_id for b_id in result.defaulted_bank_ids if b_id == 2]
    assert len(defaulted_counts) == 1


def test_cyclic_exposure_network_terminates() -> None:
    """10. Cyclic exposure networks (A -> B -> C -> A) terminate cleanly without infinite loops."""
    banks = [
        {"id": 1, "name": "Bank A", "capital": Decimal("500.0000"), "total_assets": Decimal("5000"), "total_liabilities": Decimal("4500"), "cash": Decimal("500"), "risk_weighted_assets": Decimal("4000.0000"), "status": BankStatus.ACTIVE},
        {"id": 2, "name": "Bank B", "capital": Decimal("500.0000"), "total_assets": Decimal("5000"), "total_liabilities": Decimal("4500"), "cash": Decimal("500"), "risk_weighted_assets": Decimal("4000.0000"), "status": BankStatus.ACTIVE},
        {"id": 3, "name": "Bank C", "capital": Decimal("500.0000"), "total_assets": Decimal("5000"), "total_liabilities": Decimal("4500"), "cash": Decimal("500"), "risk_weighted_assets": Decimal("4000.0000"), "status": BankStatus.ACTIVE},
    ]
    # Cycle: 1 -> 2 -> 3 -> 1
    exposures = [
        {"id": 1, "lender_bank_id": 1, "borrower_bank_id": 2, "amount": Decimal("400.0000"), "recovery_rate": Decimal("0.0000")},
        {"id": 2, "lender_bank_id": 2, "borrower_bank_id": 3, "amount": Decimal("400.0000"), "recovery_rate": Decimal("0.0000")},
        {"id": 3, "lender_bank_id": 3, "borrower_bank_id": 1, "amount": Decimal("400.0000"), "recovery_rate": Decimal("0.0000")},
    ]

    engine = ContagionEngine(banks=banks, exposures=exposures)
    # Initial default of Bank 2:
    # Round 1: Bank 1 (lender to 2) takes 400 loss -> Cap drops 500->100, ratio 100/4000=2.5% < 8% -> Bank 1 defaults
    # Round 2: Bank 3 (lender to 1) takes 400 loss -> Cap drops 500->100, ratio 100/4000=2.5% < 8% -> Bank 3 defaults
    # Round 3: Bank 2 (lender to 3) already defaulted -> Loop terminates!
    result = engine.propagate(initial_default_bank_id=2)

    assert set(result.defaulted_bank_ids) == {1, 2, 3}
    assert result.total_propagation_rounds <= 3


def test_exposure_direction_correctness() -> None:
    """11. Exposure direction: Lender suffers loss when Borrower defaults, NOT vice-versa."""
    # Bank A (lender) lent to Bank B (borrower).
    # If Bank A defaults, Bank B owes money (it does not lose capital as debtor).
    banks = [
        {"id": 1, "name": "Bank A (Lender)", "capital": Decimal("1000.0000"), "total_assets": Decimal("10000"), "total_liabilities": Decimal("9000"), "cash": Decimal("1000"), "risk_weighted_assets": Decimal("5000.0000"), "status": BankStatus.ACTIVE},
        {"id": 2, "name": "Bank B (Borrower)", "capital": Decimal("500.0000"), "total_assets": Decimal("5000"), "total_liabilities": Decimal("4500"), "cash": Decimal("500"), "risk_weighted_assets": Decimal("3000.0000"), "status": BankStatus.ACTIVE},
    ]
    exposures = [
        {"id": 1, "lender_bank_id": 1, "borrower_bank_id": 2, "amount": Decimal("400.0000"), "recovery_rate": Decimal("0.0000")}
    ]

    engine = ContagionEngine(banks=banks, exposures=exposures)

    # When LENDER (Bank A) defaults, BORROWER (Bank B) should suffer 0 loss and remain ACTIVE
    result = engine.propagate(initial_default_bank_id=1)

    summary_b = result.bank_summaries[2]
    assert summary_b.final_status == BankStatus.ACTIVE
    assert summary_b.total_loss_absorbed == Decimal("0.0000")
    assert summary_b.final_capital == Decimal("500.0000")
    assert result.defaulted_bank_ids == [1]


def test_deterministic_reproducibility() -> None:
    """12. Running the same contagion twice on the same initial state produces identical results."""
    banks, exposures = get_deterministic_5bank_network()
    engine = ContagionEngine(banks=banks, exposures=exposures)

    res1 = engine.propagate(initial_default_bank_id=5)
    res2 = engine.propagate(initial_default_bank_id=5)

    assert res1.defaulted_bank_ids == res2.defaulted_bank_ids
    assert res1.distressed_bank_ids == res2.distressed_bank_ids
    assert res1.total_capital_loss == res2.total_capital_loss
    assert res1.total_propagation_rounds == res2.total_propagation_rounds
    assert len(res1.events) == len(res2.events)
    for e1, e2 in zip(res1.events, res2.events):
        assert e1.loss_amount == e2.loss_amount
        assert e1.capital_after == e2.capital_after


def test_initial_default_recorded_correctly() -> None:
    """13. Initial defaulted bank is recorded correctly in result metadata."""
    banks, exposures = get_deterministic_5bank_network()
    engine = ContagionEngine(banks=banks, exposures=exposures)
    result = engine.propagate(initial_default_bank_id=5)

    assert result.initial_default_bank_id == 5
    assert result.initial_default_bank_name == "Bank E"
    assert result.bank_summaries[5].default_round == 0


def test_total_capital_loss_sum() -> None:
    """14. Total capital loss equals the sum of actual losses applied during propagation."""
    banks, exposures = get_deterministic_5bank_network()
    engine = ContagionEngine(banks=banks, exposures=exposures)
    result = engine.propagate(initial_default_bank_id=5)

    event_sum = sum((e.loss_amount for e in result.events), start=Decimal("0.0000"))
    bank_loss_sum = sum(
        (s.total_loss_absorbed for s in result.bank_summaries.values()),
        start=Decimal("0.0000"),
    )
    assert result.total_capital_loss == event_sum
    assert result.total_capital_loss == bank_loss_sum


def test_risk_weighted_assets_zero_division_safety() -> None:
    """15. Safe handling when RWA == 0."""
    banks = [
        {"id": 1, "name": "Zero RWA Bank", "capital": Decimal("500.0000"), "total_assets": Decimal("500"), "total_liabilities": Decimal("0"), "cash": Decimal("500"), "risk_weighted_assets": Decimal("0.0000"), "status": BankStatus.ACTIVE},
        {"id": 2, "name": "Failed Counterparty", "capital": Decimal("200.0000"), "total_assets": Decimal("200"), "total_liabilities": Decimal("0"), "cash": Decimal("200"), "risk_weighted_assets": Decimal("100.0000"), "status": BankStatus.ACTIVE},
    ]
    exposures = [
        {"id": 1, "lender_bank_id": 1, "borrower_bank_id": 2, "amount": Decimal("100.0000"), "recovery_rate": Decimal("0.0000")}
    ]

    engine = ContagionEngine(banks=banks, exposures=exposures)
    result = engine.propagate(initial_default_bank_id=2)

    summary = result.bank_summaries[1]
    assert summary.final_capital_ratio == Decimal("1.0000")
    assert summary.final_status == BankStatus.DISTRESSED


def test_db_remains_unmutated_after_simulation(db_session: Session) -> None:
    """16. Database rows remain unmutated after contagion execution."""
    b1 = Bank(
        name="DB Bank 1",
        capital=Decimal("1000.0000"),
        total_assets=Decimal("10000.0000"),
        total_liabilities=Decimal("9000.0000"),
        cash=Decimal("1000.0000"),
        risk_weighted_assets=Decimal("8000.0000"),
        status=BankStatus.ACTIVE,
    )
    b2 = Bank(
        name="DB Bank 2",
        capital=Decimal("500.0000"),
        total_assets=Decimal("5000.0000"),
        total_liabilities=Decimal("4500.0000"),
        cash=Decimal("500.0000"),
        risk_weighted_assets=Decimal("4000.0000"),
        status=BankStatus.ACTIVE,
    )
    db_session.add_all([b1, b2])
    db_session.commit()
    db_session.refresh(b1)
    db_session.refresh(b2)

    exp = Exposure(
        lender_bank_id=b1.id,
        borrower_bank_id=b2.id,
        amount=Decimal("400.0000"),
        recovery_rate=Decimal("0.0000"),
    )
    db_session.add(exp)
    db_session.commit()

    # Run contagion simulation from database
    result = run_contagion_from_db(db=db_session, initial_default_bank_id=b2.id)

    assert b1.id in result.defaulted_bank_ids

    # Query database to confirm raw database rows were NOT mutated
    db_b1 = db_session.query(Bank).filter(Bank.id == b1.id).first()
    db_b2 = db_session.query(Bank).filter(Bank.id == b2.id).first()

    assert db_b1 is not None and db_b1.status == BankStatus.ACTIVE
    assert db_b1.capital == Decimal("1000.0000")
    assert db_b2 is not None and db_b2.status == BankStatus.ACTIVE
    assert db_b2.capital == Decimal("500.0000")
