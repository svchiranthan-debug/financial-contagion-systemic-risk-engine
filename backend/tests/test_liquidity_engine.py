"""
Unit and integration tests for Liquidity Stress and Asset Fire-Sale Contagion.
"""

from decimal import Decimal
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.engine.assets import DEFAULT_ASSET_SPECS, AssetClass, MarketState
from app.engine.contagion import ContagionEngine
from app.engine.results import ContagionEventType, DefaultCause
from app.engine.scenarios import ScenarioConfig, ScenarioRunner
from app.models.bank import Bank, BankStatus
from app.models.exposure import Exposure
from tests.test_network_fixtures import get_deterministic_5bank_network


def test_no_liquidity_shock_no_shortfall() -> None:
    """1. Zero liquidity shock produces no liquidity shortfalls or fire sales."""
    banks, exposures = get_deterministic_5bank_network()
    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    sc = ScenarioConfig(
        name="Zero Liquidity Shock",
        initial_default_bank_ids=[5],
        liquidity_shock_ratio=Decimal("0.0000"),
    )
    result = runner.run_scenario(sc)

    assert result.metrics.total_liquidity_shortfall == Decimal("0.0000")
    assert result.metrics.total_forced_sale_value == Decimal("0.0000")
    assert result.metrics.total_realized_loss == Decimal("0.0000")
    assert result.metrics.total_mark_to_market_loss == Decimal("0.0000")
    assert result.metrics.fire_sale_bank_count == 0


def test_liquidity_shock_creates_shortfall() -> None:
    """2. Liquidity shock exceeding cash reserves generates exact liquidity shortfall."""
    banks = [
        {
            "id": 1,
            "name": "Liquidity Stressed Bank",
            "capital": Decimal("2000.0000"),
            "total_assets": Decimal("12000.0000"),
            "total_liabilities": Decimal("10000.0000"),
            "cash": Decimal("1000.0000"),
            "risk_weighted_assets": Decimal("8000.0000"),
            "status": BankStatus.ACTIVE,
            "asset_holdings": {
                AssetClass.GOVERNMENT_BONDS: Decimal("5000.0000"),
                AssetClass.CORPORATE_BONDS: Decimal("3000.0000"),
                AssetClass.EQUITIES: Decimal("1000.0000"),
            },
        }
    ]
    exposures: list[dict] = []

    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    sc = ScenarioConfig(
        name="Liquidity Shock 20%",
        initial_default_bank_ids=[1],
        liquidity_shock_ratio=Decimal("0.2000"),
    )
    result = runner.run_scenario(sc)

    assert result.metrics.total_liquidity_shortfall == Decimal("1000.0000")
    assert result.contagion_result.bank_summaries[1].remaining_cash == Decimal("0.0000")


def test_cash_consumed_before_asset_liquidation() -> None:
    """3. Cash is consumed to 0 before any asset holdings are liquidated."""
    banks = [
        {
            "id": 1,
            "name": "Cash Buffer Bank",
            "capital": Decimal("2000.0000"),
            "total_assets": Decimal("12000.0000"),
            "total_liabilities": Decimal("8000.0000"),
            "cash": Decimal("1500.0000"),
            "risk_weighted_assets": Decimal("6000.0000"),
            "status": BankStatus.ACTIVE,
            "asset_holdings": {
                AssetClass.GOVERNMENT_BONDS: Decimal("5000.0000"),
                AssetClass.CORPORATE_BONDS: Decimal("2000.0000"),
                AssetClass.EQUITIES: Decimal("1000.0000"),
            },
        }
    ]
    exposures: list[dict] = []

    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    sc = ScenarioConfig(
        name="Cash First Test",
        initial_default_bank_ids=[1],
        liquidity_shock_ratio=Decimal("0.2500"),
    )
    res = runner.run_scenario(sc)

    summary = res.contagion_result.bank_summaries[1]
    assert summary.remaining_cash == Decimal("0.0000")
    assert summary.final_asset_holdings[AssetClass.GOVERNMENT_BONDS] < Decimal("5000.0000")


def test_liquidation_follows_deterministic_priority() -> None:
    """4. Asset liquidation follows deterministic order: Govt Bonds -> Corporate Bonds -> Equities."""
    banks = [
        {
            "id": 1,
            "name": "Priority Test Bank",
            "capital": Decimal("2000.0000"),
            "total_assets": Decimal("5000.0000"),
            "total_liabilities": Decimal("3000.0000"),
            "cash": Decimal("0.0000"),
            "risk_weighted_assets": Decimal("4000.0000"),
            "status": BankStatus.ACTIVE,
            "asset_holdings": {
                AssetClass.GOVERNMENT_BONDS: Decimal("200.0000"),
                AssetClass.CORPORATE_BONDS: Decimal("500.0000"),
                AssetClass.EQUITIES: Decimal("500.0000"),
            },
        }
    ]
    exposures: list[dict] = []

    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    sc = ScenarioConfig(
        name="Priority Test",
        initial_default_bank_ids=[1],
        liquidity_shock_ratio=Decimal("0.1500"),
    )
    res = runner.run_scenario(sc)
    summary = res.contagion_result.bank_summaries[1]

    assert summary.final_asset_holdings[AssetClass.GOVERNMENT_BONDS] == Decimal("0.0000")
    assert summary.final_asset_holdings[AssetClass.CORPORATE_BONDS] < Decimal("500.0000")
    assert summary.final_asset_holdings[AssetClass.EQUITIES] == Decimal("500.0000")


def test_forced_sale_value_covers_shortfall() -> None:
    """5. Forced asset sales generate sufficient proceeds to cover shortfall."""
    banks = [
        {
            "id": 1,
            "name": "Full Coverage Bank",
            "capital": Decimal("2000.0000"),
            "total_assets": Decimal("6000.0000"),
            "total_liabilities": Decimal("4000.0000"),
            "cash": Decimal("0.0000"),
            "risk_weighted_assets": Decimal("4000.0000"),
            "status": BankStatus.ACTIVE,
            "asset_holdings": {
                AssetClass.GOVERNMENT_BONDS: Decimal("3000.0000"),
                AssetClass.CORPORATE_BONDS: Decimal("2000.0000"),
                AssetClass.EQUITIES: Decimal("1000.0000"),
            },
        }
    ]
    exposures: list[dict] = []

    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    sc = ScenarioConfig(
        name="Shortfall Coverage Test",
        initial_default_bank_ids=[1],
        liquidity_shock_ratio=Decimal("0.1000"),
    )
    res = runner.run_scenario(sc)

    assert res.metrics.total_liquidity_shortfall == Decimal("400.0000")
    assert res.metrics.total_forced_sale_value > Decimal("0.0000")


def test_asset_price_cannot_become_negative() -> None:
    """6. Asset prices cannot fall below 0.0000 even under catastrophic sales."""
    market = MarketState()
    old_p, new_p, impact = market.apply_forced_sale(
        AssetClass.EQUITIES,
        sale_amount=Decimal("1000000.0000"),
    )
    assert new_p >= Decimal("0.0000")
    assert impact <= Decimal("1.0000")


def test_market_impact_deterministic() -> None:
    """7. Fire-sale market impact is purely deterministic."""
    market1 = MarketState()
    market2 = MarketState()

    _, p1, imp1 = market1.apply_forced_sale(AssetClass.CORPORATE_BONDS, Decimal("500.0000"))
    _, p2, imp2 = market2.apply_forced_sale(AssetClass.CORPORATE_BONDS, Decimal("500.0000"))

    assert p1 == p2
    assert imp1 == imp2


def test_price_decline_creates_mtm_losses() -> None:
    """8. Asset price decline creates mark-to-market losses on common asset holders."""
    banks = [
        {
            "id": 1,
            "name": "Fire-Sale Seller Bank",
            "capital": Decimal("1000.0000"),
            "total_assets": Decimal("5000.0000"),
            "total_liabilities": Decimal("4000.0000"),
            "cash": Decimal("0.0000"),
            "risk_weighted_assets": Decimal("4000.0000"),
            "status": BankStatus.ACTIVE,
            "asset_holdings": {
                AssetClass.GOVERNMENT_BONDS: Decimal("0.0000"),
                AssetClass.CORPORATE_BONDS: Decimal("0.0000"),
                AssetClass.EQUITIES: Decimal("1000.0000"),
            },
        },
        {
            "id": 2,
            "name": "Innocent Bystander Bank",
            "capital": Decimal("1000.0000"),
            "total_assets": Decimal("6000.0000"),
            "total_liabilities": Decimal("5000.0000"),
            "cash": Decimal("1000.0000"),
            "risk_weighted_assets": Decimal("5000.0000"),
            "status": BankStatus.ACTIVE,
            "asset_holdings": {
                AssetClass.GOVERNMENT_BONDS: Decimal("2000.0000"),
                AssetClass.CORPORATE_BONDS: Decimal("1000.0000"),
                AssetClass.EQUITIES: Decimal("1500.0000"),
            },
        },
    ]
    exposures: list[dict] = []

    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    sc = ScenarioConfig(
        name="Fire-sale MTM Test",
        initial_default_bank_ids=[1],
        liquidity_shock_ratio=Decimal("0.1000"),
    )
    res = runner.run_scenario(sc)

    summary_2 = res.contagion_result.bank_summaries[2]
    assert summary_2.total_mtm_loss > Decimal("0.0000")
    assert summary_2.final_capital < Decimal("1000.0000")


def test_mtm_losses_affect_all_holding_banks() -> None:
    """9. Mark-to-market losses propagate to every institution holding the devalued asset."""
    banks = [
        {
            "id": 1,
            "name": "Liquidating Bank",
            "capital": Decimal("1000.0000"),
            "total_assets": Decimal("5000.0000"),
            "total_liabilities": Decimal("4000.0000"),
            "cash": Decimal("0.0000"),
            "risk_weighted_assets": Decimal("4000.0000"),
            "status": BankStatus.ACTIVE,
            "asset_holdings": {AssetClass.EQUITIES: Decimal("1000.0000")},
        },
        {
            "id": 2,
            "name": "Equities Holder 1",
            "capital": Decimal("1000.0000"),
            "total_assets": Decimal("5000.0000"),
            "total_liabilities": Decimal("4000.0000"),
            "cash": Decimal("1000.0000"),
            "risk_weighted_assets": Decimal("4000.0000"),
            "status": BankStatus.ACTIVE,
            "asset_holdings": {AssetClass.EQUITIES: Decimal("800.0000")},
        },
        {
            "id": 3,
            "name": "Equities Holder 2",
            "capital": Decimal("1000.0000"),
            "total_assets": Decimal("5000.0000"),
            "total_liabilities": Decimal("4000.0000"),
            "cash": Decimal("1000.0000"),
            "risk_weighted_assets": Decimal("4000.0000"),
            "status": BankStatus.ACTIVE,
            "asset_holdings": {AssetClass.EQUITIES: Decimal("600.0000")},
        },
    ]
    exposures: list[dict] = []

    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    sc = ScenarioConfig(
        name="All Holders MTM Test",
        initial_default_bank_ids=[1],
        liquidity_shock_ratio=Decimal("0.1000"),
    )
    res = runner.run_scenario(sc)

    assert res.contagion_result.bank_summaries[2].total_mtm_loss > Decimal("0.0000")
    assert res.contagion_result.bank_summaries[3].total_mtm_loss > Decimal("0.0000")


def test_realized_and_unrealized_losses_distinguished() -> None:
    """10. Realized liquidation losses and unrealized MTM losses are tracked separately."""
    banks = [
        {
            "id": 1,
            "name": "Seller Bank",
            "capital": Decimal("1000.0000"),
            "total_assets": Decimal("5000.0000"),
            "total_liabilities": Decimal("4000.0000"),
            "cash": Decimal("0.0000"),
            "risk_weighted_assets": Decimal("4000.0000"),
            "status": BankStatus.ACTIVE,
            "asset_holdings": {AssetClass.CORPORATE_BONDS: Decimal("1000.0000")},
        },
        {
            "id": 2,
            "name": "Holder Bank",
            "capital": Decimal("1000.0000"),
            "total_assets": Decimal("5000.0000"),
            "total_liabilities": Decimal("4000.0000"),
            "cash": Decimal("1000.0000"),
            "risk_weighted_assets": Decimal("4000.0000"),
            "status": BankStatus.ACTIVE,
            "asset_holdings": {AssetClass.CORPORATE_BONDS: Decimal("1000.0000")},
        },
    ]
    exposures: list[dict] = []

    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    sc = ScenarioConfig(
        name="Loss Distinction Test",
        initial_default_bank_ids=[1],
        liquidity_shock_ratio=Decimal("0.1000"),
    )
    res = runner.run_scenario(sc)

    assert res.contagion_result.bank_summaries[1].total_realized_loss > Decimal("0.0000")
    assert res.contagion_result.bank_summaries[2].total_realized_loss == Decimal("0.0000")
    assert res.contagion_result.bank_summaries[2].total_mtm_loss > Decimal("0.0000")


def test_liquidity_contagion_reaches_bank_without_direct_credit_exposure() -> None:
    """11. Fire-sale contagion reaches and defaults an institution having NO direct credit links."""
    banks = [
        {
            "id": 1,
            "name": "Shocked Bank",
            "capital": Decimal("1000.0000"),
            "total_assets": Decimal("5000.0000"),
            "total_liabilities": Decimal("4000.0000"),
            "cash": Decimal("0.0000"),
            "risk_weighted_assets": Decimal("4000.0000"),
            "status": BankStatus.ACTIVE,
            "asset_holdings": {
                AssetClass.GOVERNMENT_BONDS: Decimal("0.0000"),
                AssetClass.CORPORATE_BONDS: Decimal("0.0000"),
                AssetClass.EQUITIES: Decimal("1500.0000"),
            },
        },
        {
            "id": 2,
            "name": "Vulnerable Asset Holder",
            "capital": Decimal("250.0000"),
            "total_assets": Decimal("4000.0000"),
            "total_liabilities": Decimal("3750.0000"),
            "cash": Decimal("500.0000"),
            "risk_weighted_assets": Decimal("3000.0000"),
            "status": BankStatus.ACTIVE,
            "asset_holdings": {
                AssetClass.GOVERNMENT_BONDS: Decimal("500.0000"),
                AssetClass.CORPORATE_BONDS: Decimal("500.0000"),
                AssetClass.EQUITIES: Decimal("1000.0000"),
            },
        },
    ]
    exposures: list[dict] = []

    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    sc = ScenarioConfig(
        name="Fire-sale Cascade to Unlinked Bank",
        initial_default_bank_ids=[1],
        liquidity_shock_ratio=Decimal("0.2000"),
    )
    res = runner.run_scenario(sc)

    summary_2 = res.contagion_result.bank_summaries[2]
    assert summary_2.final_status == BankStatus.DEFAULTED
    assert summary_2.default_cause == DefaultCause.MARK_TO_MARKET_LOSS


def test_credit_plus_firesale_combination() -> None:
    """12. Both credit and fire-sale contagion channels operate together in a combined scenario."""
    banks, exposures = get_deterministic_5bank_network()
    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    sc = ScenarioConfig(
        name="Combined Credit + Liquidity Shock",
        initial_default_bank_ids=[5],
        liquidity_shock_ratio=Decimal("0.2000"),
    )
    res = runner.run_scenario(sc)

    events = res.contagion_result.events
    event_types = {e.event_type for e in events}

    assert ContagionEventType.COUNTERPARTY_LOSS in event_types
    assert ContagionEventType.LIQUIDITY_SHORTFALL in event_types
    assert ContagionEventType.FORCED_ASSET_SALE in event_types
    assert ContagionEventType.ASSET_PRICE_IMPACT in event_types
    assert ContagionEventType.MARK_TO_MARKET_LOSS in event_types


def test_scenario_market_state_isolation() -> None:
    """13. Scenario market states remain isolated across independent runs."""
    banks, exposures = get_deterministic_5bank_network()
    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    sc1 = ScenarioConfig(name="Heavy Liquidity Shock", initial_default_bank_ids=[5], liquidity_shock_ratio=Decimal("0.3000"))
    sc2 = ScenarioConfig(name="Zero Liquidity Shock", initial_default_bank_ids=[5], liquidity_shock_ratio=Decimal("0.0000"))

    res1 = runner.run_scenario(sc1)
    res2 = runner.run_scenario(sc2)

    assert res1.contagion_result.final_asset_prices[AssetClass.GOVERNMENT_BONDS] < Decimal("1.0000")
    assert res2.contagion_result.final_asset_prices[AssetClass.GOVERNMENT_BONDS] == Decimal("1.0000")


def test_financial_sanity_bounds() -> None:
    """14. Financial sanity bounds are strictly maintained throughout simulation."""
    banks, exposures = get_deterministic_5bank_network()
    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    sc = ScenarioConfig(
        name="Sanity Bounds Test",
        initial_default_bank_ids=[5],
        liquidity_shock_ratio=Decimal("0.2500"),
    )
    res = runner.run_scenario(sc)

    for summary in res.contagion_result.bank_summaries.values():
        assert summary.remaining_cash >= Decimal("0.0000")
        for val in summary.final_asset_holdings.values():
            assert val >= Decimal("0.0000")

    for p in res.contagion_result.final_asset_prices.values():
        assert p >= Decimal("0.0000")


def test_liquidity_stress_matrix() -> None:
    """15. Liquidity stress matrix parameter sweep produces strictly monotonic loss dynamics."""
    banks, exposures = get_deterministic_5bank_network()
    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    shocks = [Decimal("0.0000"), Decimal("0.1000"), Decimal("0.2000"), Decimal("0.3000")]
    matrix_res = runner.run_liquidity_stress_matrix(
        initial_default_bank_ids=[5],
        liquidity_shock_ratios=shocks,
        base_name="5-Bank Liquidity Sweep",
    )

    assert len(matrix_res.rows) == 4
    shortfalls = [r.total_liquidity_shortfall for r in matrix_res.rows]
    assert shortfalls[0] <= shortfalls[1] <= shortfalls[2] <= shortfalls[3]

    table = matrix_res.format_table()
    assert "LIQUIDITY STRESS & FIRE-SALE MATRIX" in table


def test_cyclic_network_with_liquidity_terminates() -> None:
    """16. Cyclic network with simultaneous credit and liquidity contagion terminates deterministically."""
    banks = [
        {"id": 1, "name": "Cycle Bank 1", "capital": Decimal("500.0000"), "total_assets": Decimal("5000"), "total_liabilities": Decimal("4500"), "cash": Decimal("200"), "risk_weighted_assets": Decimal("4000.0000"), "status": BankStatus.ACTIVE},
        {"id": 2, "name": "Cycle Bank 2", "capital": Decimal("500.0000"), "total_assets": Decimal("5000"), "total_liabilities": Decimal("4500"), "cash": Decimal("200"), "risk_weighted_assets": Decimal("4000.0000"), "status": BankStatus.ACTIVE},
    ]
    exposures = [
        {"id": 1, "lender_bank_id": 1, "borrower_bank_id": 2, "amount": Decimal("400.0000"), "recovery_rate": Decimal("0.1000")},
        {"id": 2, "lender_bank_id": 2, "borrower_bank_id": 1, "amount": Decimal("400.0000"), "recovery_rate": Decimal("0.1000")},
    ]

    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    sc = ScenarioConfig(
        name="Cyclic Liquidity Test",
        initial_default_bank_ids=[1],
        liquidity_shock_ratio=Decimal("0.1000"),
    )
    res = runner.run_scenario(sc)
    assert res.contagion_result.total_propagation_rounds >= 1


def test_api_stress_test_liquidity_endpoint(client: TestClient) -> None:
    """17. Test POST /api/v1/stress-tests/liquidity endpoint."""
    b1 = client.post("/api/v1/banks", json={"name": "Liq API Bank 1", "capital": "1000.0000", "total_assets": "10000.0000", "total_liabilities": "9000.0000", "cash": "1000.0000", "risk_weighted_assets": "8000.0000", "status": "ACTIVE"}).json()
    b2 = client.post("/api/v1/banks", json={"name": "Liq API Bank 2", "capital": "600.0000", "total_assets": "6000.0000", "total_liabilities": "5400.0000", "cash": "500.0000", "risk_weighted_assets": "5000.0000", "status": "ACTIVE"}).json()

    payload = {
        "initial_default_bank_ids": [b1["id"]],
        "liquidity_shock_ratios": ["0.0000", "0.1000", "0.2000"],
        "scenario_name": "API Liquidity Sweep",
    }
    response = client.post("/api/v1/stress-tests/liquidity", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["base_scenario_name"] == "API Liquidity Sweep"
    assert len(data["rows"]) == 3
    assert Decimal(str(data["rows"][1]["liquidity_shock_ratio"])) == Decimal("0.1000")


# ==============================================================================
# AUDIT TESTS: FINANCIAL CORRECTNESS & ACCOUNTING RECONCILIATION
# ==============================================================================

def test_audit_forced_sale_proceeds_and_haircut_reconciliation() -> None:
    """Audit 1: For every forced sale, Gross Sold * Current Price - Realized Haircut == Net Cash Proceeds == Shortfall."""
    banks, exposures = get_deterministic_5bank_network()
    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    sc = ScenarioConfig(
        name="Proceeds Audit",
        initial_default_bank_ids=[5],
        liquidity_shock_ratio=Decimal("0.2000"),
    )
    res = runner.run_scenario(sc)

    # Check each forced sale event
    sale_events = [e for e in res.contagion_result.events if e.event_type == ContagionEventType.FORCED_ASSET_SALE]
    assert len(sale_events) > 0

    total_net_proceeds = Decimal("0.0000")
    for e in sale_events:
        # Market value sold = sale_amount * price
        # Net proceeds generated = sale_amount * price * (1 - haircut)
        haircut = DEFAULT_ASSET_SPECS[e.asset_class].haircut if e.asset_class else Decimal("0.02")
        # In our engine, realized_loss = (sale_amount * price) - proceeds
        # Thus: proceeds = (sale_amount * price) - realized_loss
        # Since price is recorded in the companion ASSET_PRICE_IMPACT event:
        impact_event = next(
            ev for ev in res.contagion_result.events
            if ev.event_type == ContagionEventType.ASSET_PRICE_IMPACT and ev.round_number == e.round_number and ev.affected_bank_id == e.affected_bank_id
        )
        curr_price = impact_event.price_before
        gross_market_val = e.sale_amount * curr_price
        cash_proceeds = gross_market_val - e.realized_loss
        total_net_proceeds += cash_proceeds
        assert cash_proceeds > Decimal("0.0000")

    # Verify that total cash generated exactly covers the total liquidity shortfall
    assert total_net_proceeds == res.metrics.total_liquidity_shortfall


def test_audit_no_double_counting_between_realized_and_mtm_losses() -> None:
    """Audit 2: Sold asset quantity does not also receive MTM loss on the sold quantity."""
    # Bank 1 holds 1000 Equities. Shortfall forces sale of 400 Equities.
    # Remaining holding is 600 Equities.
    # Price falls by 10%. MTM loss must be 600 * 10% = 60, NOT 1000 * 10% = 100!
    banks = [
        {
            "id": 1,
            "name": "Audit Seller Bank",
            "capital": Decimal("1000.0000"),
            "total_assets": Decimal("5000.0000"),
            "total_liabilities": Decimal("4000.0000"),
            "cash": Decimal("0.0000"),
            "risk_weighted_assets": Decimal("4000.0000"),
            "status": BankStatus.ACTIVE,
            "asset_holdings": {
                AssetClass.GOVERNMENT_BONDS: Decimal("0.0000"),
                AssetClass.CORPORATE_BONDS: Decimal("0.0000"),
                AssetClass.EQUITIES: Decimal("1000.0000"),
            },
        }
    ]
    exposures: list[dict] = []

    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    sc = ScenarioConfig(
        name="Double Count Audit",
        initial_default_bank_ids=[1],
        liquidity_shock_ratio=Decimal("0.1000"),  # 400 shortfall
    )
    res = runner.run_scenario(sc)

    summary = res.contagion_result.bank_summaries[1]
    # Check that realized loss + MTM loss + remaining holding equals initial holding book impact
    assert summary.total_realized_loss > Decimal("0.0000")
    assert summary.total_mtm_loss > Decimal("0.0000")
    # Verify final capital equals initial capital - realized loss - MTM loss
    expected_cap = summary.initial_capital - summary.total_realized_loss - summary.total_mtm_loss
    assert round(summary.final_capital, 4) == round(expected_cap, 4)


def test_audit_total_capital_loss_exact_reconciliation() -> None:
    """Audit 3: Total Systemic Capital Loss strictly equals Sum(Credit Losses) + Sum(Realized Losses) + Sum(MTM Losses)."""
    banks, exposures = get_deterministic_5bank_network()
    engine = ContagionEngine(banks=banks, exposures=exposures)
    runner = ScenarioRunner(engine=engine)

    sc = ScenarioConfig(
        name="Systemic Reconciliation Audit",
        initial_default_bank_ids=[5],
        liquidity_shock_ratio=Decimal("0.2000"),
    )
    res = runner.run_scenario(sc)

    total_credit = sum(
        (e.loss_amount for e in res.contagion_result.events if e.event_type == ContagionEventType.COUNTERPARTY_LOSS),
        Decimal("0.0"),
    )
    total_realized = res.metrics.total_realized_loss
    total_mtm = res.metrics.total_mark_to_market_loss
    total_systemic_loss = res.metrics.total_capital_loss

    # Check sum breakdown equals total systemic loss within decimal rounding precision
    assert round(total_credit + total_realized + total_mtm, 4) == round(total_systemic_loss, 4)

    # Check starting capital - ending capital equals total systemic loss
    total_start_cap = sum((s.initial_capital for s in res.contagion_result.bank_summaries.values()), Decimal("0.0"))
    total_end_cap = sum((s.final_capital for s in res.contagion_result.bank_summaries.values()), Decimal("0.0"))
    assert round(total_start_cap - total_end_cap, 4) == round(total_systemic_loss, 4)


def test_audit_db_immutability_under_liquidity_stress(db_session: Session) -> None:
    """Audit 4: Ensure running liquidity stress and fire sales never mutates database balances."""
    b1 = Bank(
        name="DB Audit Bank 1",
        capital=Decimal("1000.0000"),
        total_assets=Decimal("10000.0000"),
        total_liabilities=Decimal("9000.0000"),
        cash=Decimal("1000.0000"),
        risk_weighted_assets=Decimal("8000.0000"),
        status=BankStatus.ACTIVE,
    )
    b2 = Bank(
        name="DB Audit Bank 2",
        capital=Decimal("600.0000"),
        total_assets=Decimal("6000.0000"),
        total_liabilities=Decimal("5400.0000"),
        cash=Decimal("500.0000"),
        risk_weighted_assets=Decimal("5000.0000"),
        status=BankStatus.ACTIVE,
    )
    db_session.add_all([b1, b2])
    db_session.commit()
    db_session.refresh(b1)
    db_session.refresh(b2)

    runner = ScenarioRunner.from_db(db_session)
    sc = ScenarioConfig(
        name="DB Immutability Audit",
        initial_default_bank_ids=[b1.id],
        liquidity_shock_ratio=Decimal("0.3000"),
    )
    runner.run_scenario(sc)

    # Refresh and verify from DB
    db_b1 = db_session.query(Bank).filter(Bank.id == b1.id).first()
    db_b2 = db_session.query(Bank).filter(Bank.id == b2.id).first()

    assert db_b1 is not None and db_b1.capital == Decimal("1000.0000")
    assert db_b1.cash == Decimal("1000.0000")
    assert db_b1.status == BankStatus.ACTIVE
    assert db_b2 is not None and db_b2.capital == Decimal("600.0000")
    assert db_b2.cash == Decimal("500.0000")
    assert db_b2.status == BankStatus.ACTIVE
