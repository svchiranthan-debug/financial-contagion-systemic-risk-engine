"""
Unit tests for Scenario orchestration, stress testing matrices, and comparisons.
"""

from decimal import Decimal
import pytest
from sqlalchemy.orm import Session

from app.engine.contagion import ContagionEngine
from app.engine.results import DefaultCause
from app.engine.scenarios import ScenarioConfig, ScenarioRunner
from app.models.bank import Bank, BankStatus
from app.models.exposure import Exposure
from tests.test_network_fixtures import get_deterministic_5bank_network


def test_single_bank_default_scenario() -> None:
    """1. Single-bank default scenario executes correctly."""
    banks, exposures = get_deterministic_5bank_network()
    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    scenario = ScenarioConfig(
        name="Single Bank E Default",
        initial_default_bank_ids=[5],
    )
    result = runner.run_scenario(scenario)

    assert result.metrics.total_defaults == 3
    assert result.contagion_result.defaulted_bank_ids == [1, 2, 5]
    assert result.metrics.total_capital_loss == Decimal("990.0000")


def test_multiple_simultaneous_initial_defaults() -> None:
    """2. Multiple simultaneous initial defaults belonging to the same initial shock round (Round 0)."""
    banks, exposures = get_deterministic_5bank_network()
    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    # Trigger simultaneous default of Bank C (id=3) and Bank E (id=5) in Round 0
    scenario = ScenarioConfig(
        name="Joint Default Shock C + E",
        initial_default_bank_ids=[3, 5],
    )
    result = runner.run_scenario(scenario)

    summaries = result.contagion_result.bank_summaries
    assert summaries[3].default_round == 0
    assert summaries[3].default_cause == DefaultCause.EXOGENOUS_SHOCK
    assert summaries[5].default_round == 0
    assert summaries[5].default_cause == DefaultCause.EXOGENOUS_SHOCK
    assert set(result.contagion_result.defaulted_bank_ids) >= {3, 5}


def test_exogenous_default_cause_recorded() -> None:
    """3. Exogenous shock cause is explicitly recorded for trigger banks."""
    banks, exposures = get_deterministic_5bank_network()
    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    scenario = ScenarioConfig(
        name="Exogenous Tag Test",
        initial_default_bank_ids=[5],
    )
    result = runner.run_scenario(scenario)

    summary_e = result.contagion_result.bank_summaries[5]
    assert summary_e.default_cause == DefaultCause.EXOGENOUS_SHOCK
    assert summary_e.final_status == BankStatus.DEFAULTED


def test_contagion_induced_default_cause_recorded() -> None:
    """4. Contagion-induced default cause is explicitly recorded for secondary cascade failures."""
    banks, exposures = get_deterministic_5bank_network()
    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    scenario = ScenarioConfig(
        name="Cascade Cause Test",
        initial_default_bank_ids=[5],
    )
    result = runner.run_scenario(scenario)

    # Bank B (failed in Round 1) and Bank A (failed in Round 2)
    summary_b = result.contagion_result.bank_summaries[2]
    summary_a = result.contagion_result.bank_summaries[1]

    assert summary_b.default_cause == DefaultCause.COUNTERPARTY_LOSS
    assert summary_b.default_round == 1
    assert summary_a.default_cause == DefaultCause.COUNTERPARTY_LOSS
    assert summary_a.default_round == 2


def test_recovery_rate_scenario_override() -> None:
    """5. Recovery-rate scenario override applies to calculations without modifying original exposures."""
    banks, exposures = get_deterministic_5bank_network()
    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    # Scenario 1: High recovery (100% recovery -> 0 loss)
    sc_high = ScenarioConfig(
        name="Full Recovery Override",
        initial_default_bank_ids=[5],
        recovery_rate_override=Decimal("1.0000"),
    )
    res_high = runner.run_scenario(sc_high)
    assert res_high.metrics.total_capital_loss == Decimal("0.0000")
    assert res_high.metrics.total_defaults == 1  # Only trigger bank E

    # Scenario 2: Zero recovery (0% recovery -> maximum loss)
    sc_zero = ScenarioConfig(
        name="Zero Recovery Override",
        initial_default_bank_ids=[5],
        recovery_rate_override=Decimal("0.0000"),
    )
    res_zero = runner.run_scenario(sc_zero)
    # B takes full 300 loss -> Cap drops 600->300 (ratio 6.0%) -> B defaults
    # A takes full 500 loss -> Cap drops 1000->500 (ratio 6.25%) -> A defaults
    # C takes full 150 loss -> Cap drops 500->350 (ratio 8.75%) -> C distressed
    # D takes full 200 loss -> Cap drops 400->200 (ratio 6.67% < 8%) -> D DEFAULTS in Round 3 under 0% recovery!
    assert res_zero.metrics.total_defaults == 4  # A, B, D, E default under 0% recovery!
    assert 4 in res_zero.contagion_result.defaulted_bank_ids


def test_stored_exposure_recovery_rate_remains_unchanged() -> None:
    """6. Original stored exposure list is not modified when recovery override is applied."""
    banks, exposures = get_deterministic_5bank_network()
    orig_exp_0_rate = exposures[0]["recovery_rate"]  # 0.2000

    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    sc = ScenarioConfig(
        name="Override Test",
        initial_default_bank_ids=[5],
        recovery_rate_override=Decimal("0.0100"),
    )
    runner.run_scenario(sc)

    # Verify original exposure fixture and engine internal exposure remain intact
    assert exposures[0]["recovery_rate"] == orig_exp_0_rate
    assert engine._exposures[0]["recovery_rate"] == Decimal("0.2000")


def test_capital_ratio_threshold_override() -> None:
    """7. Capital ratio threshold override adjusts default sensitivity."""
    banks, exposures = get_deterministic_5bank_network()
    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    # Lenient threshold (5.00%): Bank B ratio is 7.20% (>= 5.00%), so Bank B does NOT default!
    sc_lenient = ScenarioConfig(
        name="Lenient Solvency Threshold",
        initial_default_bank_ids=[5],
        capital_ratio_threshold=Decimal("0.0500"),
    )
    res_lenient = runner.run_scenario(sc_lenient)
    assert res_lenient.metrics.total_defaults == 1  # Only Bank E defaults
    assert res_lenient.contagion_result.bank_summaries[2].final_status == BankStatus.DISTRESSED


def test_two_scenarios_run_independently() -> None:
    """8. Two scenarios run sequentially on the same runner operate with complete independence."""
    banks, exposures = get_deterministic_5bank_network()
    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    sc_a = ScenarioConfig(name="Shock Bank E", initial_default_bank_ids=[5])
    sc_b = ScenarioConfig(name="Shock Bank D", initial_default_bank_ids=[4])

    res_a1 = runner.run_scenario(sc_a)
    res_b = runner.run_scenario(sc_b)
    res_a2 = runner.run_scenario(sc_a)

    assert res_a1.metrics.total_defaults == res_a2.metrics.total_defaults
    assert res_a1.metrics.total_capital_loss == res_a2.metrics.total_capital_loss
    assert res_b.contagion_result.initial_default_bank_ids == [4]


def test_scenario_comparison_metrics_and_deltas() -> None:
    """9. Scenario comparison quantifies incremental loss and additional defaults."""
    banks, exposures = get_deterministic_5bank_network()
    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    # Baseline (50% recovery) vs Stressed (0% recovery)
    sc_base = ScenarioConfig(
        name="Baseline (50% Rec)",
        initial_default_bank_ids=[5],
        recovery_rate_override=Decimal("0.5000"),
    )
    sc_stress = ScenarioConfig(
        name="Stressed (0% Rec)",
        initial_default_bank_ids=[5],
        recovery_rate_override=Decimal("0.0000"),
    )

    comparison = runner.compare(sc_base, sc_stress)

    assert comparison.scenario_a_name == "Baseline (50% Rec)"
    assert comparison.scenario_b_name == "Stressed (0% Rec)"
    assert comparison.incremental_capital_loss > Decimal("0.0000")
    assert comparison.additional_defaults >= 1
    assert 4 in comparison.newly_defaulted_in_b_ids  # Bank D defaults in B but not A
    assert "SCENARIO STRESS COMPARISON REPORT" in comparison.format_comparison()


def test_stress_test_matrix_runner() -> None:
    """10. Stress-test matrix produces structured deterministic results across parameter sweeps."""
    banks, exposures = get_deterministic_5bank_network()
    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    rates = [Decimal("0.5000"), Decimal("0.2000"), Decimal("0.0500"), Decimal("0.0000")]
    matrix_res = runner.run_stress_matrix(
        initial_default_bank_ids=[5],
        recovery_rates=rates,
        base_name="Bank E Stress Test",
    )

    assert len(matrix_res.rows) == 4
    assert matrix_res.rows[0].recovery_rate == Decimal("0.5000")
    assert matrix_res.rows[3].recovery_rate == Decimal("0.0000")

    # Capital loss must strictly increase as recovery rate drops
    losses = [r.total_capital_loss for r in matrix_res.rows]
    assert losses[0] <= losses[1] <= losses[2] <= losses[3]

    table = matrix_res.format_table()
    assert "STRESS TEST RECOVERY RATE MATRIX" in table


def test_systemic_impact_metrics_calculation() -> None:
    """11. Quantitative systemic risk metrics match explicit definitions."""
    banks, exposures = get_deterministic_5bank_network()
    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    scenario = ScenarioConfig(name="Metric Test", initial_default_bank_ids=[5])
    res = runner.run_scenario(scenario)
    metrics = res.metrics

    assert metrics.total_banks == 5
    assert metrics.total_defaults == 3
    assert metrics.total_distressed == 2
    assert metrics.affected_bank_count == 5
    assert metrics.default_rate == Decimal("3") / Decimal("5")  # 0.60 (60%)
    assert metrics.distressed_rate == Decimal("2") / Decimal("5")  # 0.40 (40%)
    assert metrics.affected_rate == Decimal("5") / Decimal("5")  # 1.00 (100%)


def test_db_remains_unmutated_across_scenarios(db_session: Session) -> None:
    """12. Stored DB records remain unchanged across multiple scenario runs."""
    b1 = Bank(
        name="DB Test Bank 1",
        capital=Decimal("1000.0000"),
        total_assets=Decimal("10000.0000"),
        total_liabilities=Decimal("9000.0000"),
        cash=Decimal("1000.0000"),
        risk_weighted_assets=Decimal("8000.0000"),
        status=BankStatus.ACTIVE,
    )
    b2 = Bank(
        name="DB Test Bank 2",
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
        recovery_rate=Decimal("0.2000"),
    )
    db_session.add(exp)
    db_session.commit()

    runner = ScenarioRunner.from_db(db_session)
    sc = ScenarioConfig(
        name="DB Non-mutation Test",
        initial_default_bank_ids=[b2.id],
        recovery_rate_override=Decimal("0.0000"),
    )
    runner.run_scenario(sc)

    # Verify database objects remain unmutated
    db_b1 = db_session.query(Bank).filter(Bank.id == b1.id).first()
    db_exp = db_session.query(Exposure).filter(Exposure.id == exp.id).first()

    assert db_b1 is not None and db_b1.status == BankStatus.ACTIVE
    assert db_b1.capital == Decimal("1000.0000")
    assert db_exp is not None and db_exp.recovery_rate == Decimal("0.2000")


def test_same_scenario_deterministic_runs() -> None:
    """13. Running the same scenario twice produces identical results."""
    banks, exposures = get_deterministic_5bank_network()
    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    sc = ScenarioConfig(name="Deterministic Test", initial_default_bank_ids=[5])
    res1 = runner.run_scenario(sc)
    res2 = runner.run_scenario(sc)

    assert res1.metrics == res2.metrics
    assert res1.contagion_result.total_capital_loss == res2.contagion_result.total_capital_loss
    assert len(res1.contagion_result.events) == len(res2.contagion_result.events)


def test_capital_buffer_cascade_termination() -> None:
    """14. Capital buffer sweeps demonstrate non-linear cascade termination at Bank B."""
    banks, exposures = get_deterministic_5bank_network()
    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    # 0% buffer: Bank E default + 20% shock -> 5 defaults, ₹1,440.47 Cr loss
    sc_0 = ScenarioConfig(
        name="0% Buffer Stress",
        initial_default_bank_ids=[5],
        liquidity_shock_ratio=Decimal("0.2000"),
        capital_buffer_ratio=Decimal("0.0000"),
    )
    res_0 = runner.run_scenario(sc_0)
    assert res_0.metrics.total_defaults == 5
    assert round(res_0.contagion_result.total_capital_loss, 2) == Decimal("1440.47")

    # 10% buffer: Bank B still breaches CAR 8.0% -> cascade continues with 4 defaults
    sc_10 = ScenarioConfig(
        name="10% Buffer Stress",
        initial_default_bank_ids=[5],
        liquidity_shock_ratio=Decimal("0.2000"),
        capital_buffer_ratio=Decimal("0.1000"),
    )
    res_10 = runner.run_scenario(sc_10)
    assert res_10.metrics.total_defaults == 4

    # 20% buffer: Bank B remains above CAR 8.0% -> Cascade halts at Bank B!
    sc_20 = ScenarioConfig(
        name="20% Buffer Stress",
        initial_default_bank_ids=[5],
        liquidity_shock_ratio=Decimal("0.2000"),
        capital_buffer_ratio=Decimal("0.2000"),
    )
    res_20 = runner.run_scenario(sc_20)
    assert res_20.metrics.total_defaults == 1  # Only Bank E defaults!
    assert round(res_20.contagion_result.total_capital_loss, 2) == Decimal("456.54")  # Drastic reduction from ₹1,440.47 Cr!

