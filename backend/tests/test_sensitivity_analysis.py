"""
Unit and property tests for Sensitivity Analysis Module (Phase 10.5).
"""

from decimal import Decimal
import pytest
from app.analytics.sensitivity import SensitivityAnalyzer
from tests.test_network_fixtures import get_deterministic_5bank_network


@pytest.fixture
def sensitivity_analyzer() -> SensitivityAnalyzer:
    banks_data, exposures_data = get_deterministic_5bank_network()
    return SensitivityAnalyzer(banks=banks_data, exposures=exposures_data)


def test_liquidity_sweep_execution(sensitivity_analyzer: SensitivityAnalyzer):
    """Verify liquidity sweep runs cleanly across 0% to 50% without database mutation."""
    sweep = sensitivity_analyzer.run_liquidity_sweep(trigger_bank_ids=[5])
    assert sweep.total_evaluations == 11
    assert len(sweep.points) == 11

    # First point: 0% shock
    p0 = sweep.points[0]
    assert p0.liquidity_shock_ratio == Decimal("0.00")
    assert p0.total_capital_loss == Decimal("990.0000")
    assert p0.total_liquidity_shortfall == Decimal("0.0000")

    # Dict serialization
    dicts = sweep.to_dict_list()
    assert len(dicts) == 11
    assert "debtrank_score" in dicts[0]


def test_recovery_sweep_execution(sensitivity_analyzer: SensitivityAnalyzer):
    """Verify recovery rate sweep runs from 0% to 100%."""
    sweep = sensitivity_analyzer.run_recovery_sweep(trigger_bank_ids=[5])
    assert sweep.total_evaluations == 11
    assert sweep.points[0].recovery_rate == Decimal("0.00")
    assert sweep.points[-1].recovery_rate == Decimal("1.00")
    assert sweep.points[-1].total_capital_loss == Decimal("0.0000")


def test_market_impact_sweep_execution(sensitivity_analyzer: SensitivityAnalyzer):
    """Verify market impact multiplier sweep runs from 0.5x to 3.0x."""
    sweep = sensitivity_analyzer.run_market_impact_sweep(trigger_bank_ids=[5], liquidity_shock_ratio=Decimal("0.2000"))
    assert sweep.total_evaluations == 6
    assert sweep.points[0].market_impact_multiplier == Decimal("0.5000")
    assert sweep.points[-1].market_impact_multiplier == Decimal("3.0000")
    # Higher multiplier produces higher MTM loss
    assert sweep.points[-1].mark_to_market_loss >= sweep.points[0].mark_to_market_loss
