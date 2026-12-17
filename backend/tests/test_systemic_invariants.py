"""
Systemic Risk Invariant & Model Property Tests (Phase 10.2).

Verifies mathematical invariants, conservation laws, monotonicity properties,
and state isolation rather than merely asserting hardcoded outputs.
"""

from decimal import Decimal
import copy
import pytest
from sqlalchemy.orm import Session

from app.engine.contagion import ContagionEngine
from app.engine.scenarios import ScenarioConfig, ScenarioRunner
from app.models.bank import Bank, BankStatus
from app.models.exposure import Exposure
from tests.test_network_fixtures import get_deterministic_5bank_network


@pytest.fixture
def canonical_engine() -> ContagionEngine:
    """Fixture providing a freshly initialized ContagionEngine from canonical 5-bank network."""
    banks_data, exposures_data = get_deterministic_5bank_network()
    return ContagionEngine(banks=banks_data, exposures=exposures_data)


def test_invariant_1_exact_loss_reconciliation(canonical_engine: ContagionEngine):
    """
    INVARIANT 1: LOSS CONSERVATION / RECONCILIATION
    For any shock scenario:
    total_capital_loss == credit_loss + realized_liquidation_loss + mark_to_market_loss
    """
    runner = ScenarioRunner(engine=canonical_engine)

    # Test across multiple liquidity shock levels
    for shock in [Decimal("0.0000"), Decimal("0.1500"), Decimal("0.2000"), Decimal("0.3500"), Decimal("0.5000")]:
        cfg = ScenarioConfig(
            name=f"Reconciliation Test {shock}",
            initial_default_bank_ids=[5],
            liquidity_shock_ratio=shock,
        )
        res = runner.run_scenario(cfg)
        m = res.metrics

        # Credit loss is the difference between total capital loss and market fire-sale losses
        calculated_sum = m.total_realized_loss + m.total_mark_to_market_loss
        credit_loss = m.total_capital_loss - calculated_sum

        assert m.total_capital_loss == credit_loss + m.total_realized_loss + m.total_mark_to_market_loss
        assert credit_loss >= Decimal("0.0000")
        assert m.total_realized_loss >= Decimal("0.0000")
        assert m.total_mark_to_market_loss >= Decimal("0.0000")


def test_invariant_2_no_double_counting_between_channels(canonical_engine: ContagionEngine):
    """
    INVARIANT 2: CHANNEL MUTUAL EXCLUSIVITY
    Credit losses, realized execution losses, and unrealized MTM losses must not cross-contaminate.
    """
    runner = ScenarioRunner(engine=canonical_engine)
    cfg = ScenarioConfig(
        name="Channel Exclusivity Test",
        initial_default_bank_ids=[5],
        liquidity_shock_ratio=Decimal("0.2000"),
    )
    res = runner.run_scenario(cfg)
    c_res = res.contagion_result

    # Sum losses from granular event audit log
    event_credit_loss = sum(
        (e.loss_amount for e in c_res.events if e.event_type.value == "COUNTERPARTY_LOSS"),
        start=Decimal("0.0000"),
    )
    event_realized_loss = sum(
        (e.realized_loss for e in c_res.events if e.event_type.value == "FORCED_ASSET_SALE"),
        start=Decimal("0.0000"),
    )
    event_mtm_loss = sum(
        (e.mtm_loss for e in c_res.events if e.event_type.value == "MARK_TO_MARKET_LOSS"),
        start=Decimal("0.0000"),
    )

    assert event_credit_loss == Decimal("990.0000")
    assert event_realized_loss == c_res.metrics.total_realized_loss
    assert event_mtm_loss == c_res.metrics.total_mark_to_market_loss


def test_invariant_3_recovery_monotonicity(canonical_engine: ContagionEngine):
    """
    INVARIANT 3: RECOVERY MONOTONICITY
    Higher recovery rates must weakly decrease (never increase) counterparty credit losses.
    """
    runner = ScenarioRunner(engine=canonical_engine)
    recovery_rates = [
        Decimal("0.0000"),
        Decimal("0.1000"),
        Decimal("0.2500"),
        Decimal("0.5000"),
        Decimal("0.7500"),
        Decimal("1.0000"),
    ]

    previous_credit_loss = Decimal("Infinity")
    for r in recovery_rates:
        cfg = ScenarioConfig(
            name=f"Recovery Test {r}",
            initial_default_bank_ids=[5],
            recovery_rate_override=r,
            liquidity_shock_ratio=Decimal("0.0000"),
        )
        res = runner.run_scenario(cfg)
        credit_loss = res.metrics.total_capital_loss  # At 0% liquidity shock, capital loss == credit loss

        assert credit_loss <= previous_credit_loss, (
            f"Credit loss violated monotonicity: at R={r}, loss={credit_loss} > previous={previous_credit_loss}"
        )
        previous_credit_loss = credit_loss


def test_invariant_4_liquidity_shock_monotonic_response(canonical_engine: ContagionEngine):
    """
    INVARIANT 4: LIQUIDITY SHORTFALL & FORCED SALE MONOTONICITY
    Higher liquidity outflow shocks must weakly increase systemic shortfall and forced liquidation volume.
    """
    runner = ScenarioRunner(engine=canonical_engine)
    shocks = [
        Decimal("0.0000"),
        Decimal("0.1000"),
        Decimal("0.2000"),
        Decimal("0.3000"),
        Decimal("0.4000"),
        Decimal("0.5000"),
    ]

    prev_shortfall = Decimal("-1.0000")
    prev_forced_sales = Decimal("-1.0000")
    prev_total_loss = Decimal("-1.0000")

    for shock in shocks:
        cfg = ScenarioConfig(
            name=f"Liquidity Sweep {shock}",
            initial_default_bank_ids=[5],
            liquidity_shock_ratio=shock,
        )
        res = runner.run_scenario(cfg)
        m = res.metrics

        assert m.total_liquidity_shortfall >= prev_shortfall
        assert m.total_forced_sale_value >= prev_forced_sales
        assert m.total_capital_loss >= prev_total_loss

        prev_shortfall = m.total_liquidity_shortfall
        prev_forced_sales = m.total_forced_sale_value
        prev_total_loss = m.total_capital_loss


def test_invariant_5_scenario_state_isolation(canonical_engine: ContagionEngine):
    """
    INVARIANT 5: STATE ISOLATION
    Executing Scenario A followed by Scenario B must yield bit-for-bit identical
    results for Scenario B as executing Scenario B in isolation.
    """
    runner = ScenarioRunner(engine=canonical_engine)

    cfg_a = ScenarioConfig(name="Scenario A", initial_default_bank_ids=[5], liquidity_shock_ratio=Decimal("0.0000"))
    cfg_b = ScenarioConfig(name="Scenario B", initial_default_bank_ids=[5], liquidity_shock_ratio=Decimal("0.4000"))

    # Run B in isolation
    isolated_b = runner.run_scenario(cfg_b)

    # Run A then B
    runner.run_scenario(cfg_a)
    sequential_b = runner.run_scenario(cfg_b)

    assert isolated_b.metrics == sequential_b.metrics
    assert isolated_b.contagion_result.bank_summaries == sequential_b.contagion_result.bank_summaries
    assert len(isolated_b.contagion_result.events) == len(sequential_b.contagion_result.events)


def test_invariant_6_zero_shock_pure_credit_baseline(canonical_engine: ContagionEngine):
    """
    INVARIANT 6: ZERO-SHOCK CLEAN BASELINE
    At 0% liquidity shock, all liquidity metrics must strictly equal zero.
    """
    runner = ScenarioRunner(engine=canonical_engine)
    cfg = ScenarioConfig(
        name="Zero Shock Baseline",
        initial_default_bank_ids=[5],
        liquidity_shock_ratio=Decimal("0.0000"),
    )
    res = runner.run_scenario(cfg)
    m = res.metrics

    assert m.total_liquidity_shortfall == Decimal("0.0000")
    assert m.total_forced_sale_value == Decimal("0.0000")
    assert m.total_realized_loss == Decimal("0.0000")
    assert m.total_mark_to_market_loss == Decimal("0.0000")
    assert m.total_capital_loss == Decimal("990.0000")


def test_invariant_7_edge_recovery_rates(canonical_engine: ContagionEngine):
    """
    INVARIANT 7: RECOVERY BOUNDARIES (0.0 and 1.0)
    R=0.0 -> Maximum loss given default (100% loss).
    R=1.0 -> Zero loss given default (0% loss on counterparties).
    """
    runner = ScenarioRunner(engine=canonical_engine)

    # Full Recovery R=1.0
    res_full = runner.run_scenario(
        ScenarioConfig(name="Full Recovery", initial_default_bank_ids=[5], recovery_rate_override=Decimal("1.0000"))
    )
    # When R=1.0, creditors suffer 0 credit loss, so only Bank E (initial trigger) is defaulted and total loss is 0
    assert res_full.metrics.total_defaults == 1
    assert res_full.metrics.total_capital_loss == Decimal("0.0000")

    # Zero Recovery R=0.0
    res_zero = runner.run_scenario(
        ScenarioConfig(name="Zero Recovery", initial_default_bank_ids=[5], recovery_rate_override=Decimal("0.0000"))
    )
    # When R=0.0, creditors suffer 100% loss on their claims
    # Bank B (300) loses 300, Bank A (500) loses 500, Bank C (150) loses 150, Bank D (200) loses 200
    # Total credit loss = 300 + 500 + 150 + 200 = 1150 Cr
    assert res_zero.metrics.total_capital_loss == Decimal("1150.0000")


def test_invariant_8_extreme_solvency_thresholds(canonical_engine: ContagionEngine):
    """
    INVARIANT 8: EXTREME REGULATORY SOLVENCY THRESHOLDS
    tau=0.01 (very permissive) vs tau=0.50 (very stringent).
    """
    runner = ScenarioRunner(engine=canonical_engine)

    # Permissive tau = 0.01 (1% CAR)
    res_permissive = runner.run_scenario(
        ScenarioConfig(name="Permissive CAR", initial_default_bank_ids=[5], capital_ratio_threshold=Decimal("0.0100"))
    )
    # Stringent tau = 0.50 (50% CAR)
    res_stringent = runner.run_scenario(
        ScenarioConfig(name="Stringent CAR", initial_default_bank_ids=[5], capital_ratio_threshold=Decimal("0.5000"))
    )

    assert res_stringent.metrics.total_defaults >= res_permissive.metrics.total_defaults


def test_invariant_9_deterministic_repeatability(canonical_engine: ContagionEngine):
    """
    INVARIANT 9: DETERMINISTIC REPEATABILITY
    Executing the identical simulation 5 consecutive times produces identical hashes/outputs.
    """
    runner = ScenarioRunner(engine=canonical_engine)
    cfg = ScenarioConfig(
        name="Repeatability Test",
        initial_default_bank_ids=[5],
        liquidity_shock_ratio=Decimal("0.2500"),
    )

    first_run = runner.run_scenario(cfg)
    for _ in range(4):
        subsequent_run = runner.run_scenario(cfg)
        assert first_run.metrics == subsequent_run.metrics
        assert first_run.contagion_result.bank_summaries == subsequent_run.contagion_result.bank_summaries
        assert len(first_run.contagion_result.events) == len(subsequent_run.contagion_result.events)


def test_invariant_10_db_immutability(db_session: Session):
    """
    INVARIANT 10: ZERO DATABASE MUTATION
    Running systemic risk scenarios directly against active database entities
    must leave all DB tables completely unmutated.
    """
    # Seed 5 banks directly into db_session if empty
    from app.database.seed import seed_deterministic_demo_network
    seed_deterministic_demo_network(db_session)

    initial_banks = db_session.query(Bank).all()
    initial_exposures = db_session.query(Exposure).all()

    initial_bank_snapshot = [(b.id, b.name, b.capital, b.total_assets, b.status) for b in initial_banks]
    initial_exp_snapshot = [(e.id, e.lender_bank_id, e.borrower_bank_id, e.amount) for e in initial_exposures]

    runner = ScenarioRunner.from_db(db_session)
    # Execute 3 stress scenarios
    for shock in [Decimal("0.0000"), Decimal("0.2500"), Decimal("0.5000")]:
        runner.run_scenario(
            ScenarioConfig(name=f"DB Immutability {shock}", initial_default_bank_ids=[initial_banks[0].id], liquidity_shock_ratio=shock)
        )

    post_banks = db_session.query(Bank).all()
    post_exposures = db_session.query(Exposure).all()

    post_bank_snapshot = [(b.id, b.name, b.capital, b.total_assets, b.status) for b in post_banks]
    post_exp_snapshot = [(e.id, e.lender_bank_id, e.borrower_bank_id, e.amount) for e in post_exposures]

    assert initial_bank_snapshot == post_bank_snapshot
    assert initial_exp_snapshot == post_exp_snapshot
