"""
Sensitivity Analysis Engine for Macroprudential Systemic Risk Sweeps (Phase 10.5).

Provides deterministic parameter grid sweeps across:
1. Liquidity Shock Outflows (0% to 50%)
2. Recovery Rates (0% to 100%)
3. Market Price Impact Multipliers (0.5x to 3.0x)

Maintains 100% database immutability and state isolation.
"""

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional, Sequence, Union
from sqlalchemy.orm import Session

from app.engine.assets import AssetClass
from app.engine.contagion import DEFAULT_CAPITAL_RATIO_THRESHOLD, ContagionEngine
from app.engine.scenarios import ScenarioConfig, ScenarioRunner
from app.models.bank import Bank
from app.models.exposure import Exposure


@dataclass
class SensitivityPoint:
    """Quantitative outcome of a single parameter configuration in a sensitivity sweep."""
    trigger_bank_ids: List[int]
    liquidity_shock_ratio: Decimal
    recovery_rate: Optional[Decimal]
    market_impact_multiplier: Decimal
    capital_ratio_threshold: Decimal
    total_defaults: int
    total_distressed: int
    affected_bank_count: int
    propagation_depth: int
    total_capital_loss: Decimal
    credit_loss: Decimal
    realized_liquidation_loss: Decimal
    mark_to_market_loss: Decimal
    total_liquidity_shortfall: Decimal
    total_forced_sale_value: Decimal
    debtrank_score: Decimal


@dataclass
class SensitivitySweepResult:
    """Collection of evaluated sensitivity points across a multi-dimensional parameter grid."""
    name: str
    total_evaluations: int
    points: List[SensitivityPoint]

    def to_dict_list(self) -> List[Dict[str, Any]]:
        """Serialize sweep points to list of primitive dictionaries for tabular exports/plotting."""
        return [
            {
                "trigger_bank_ids": p.trigger_bank_ids,
                "liquidity_shock_ratio": float(p.liquidity_shock_ratio),
                "recovery_rate": float(p.recovery_rate) if p.recovery_rate is not None else None,
                "market_impact_multiplier": float(p.market_impact_multiplier),
                "capital_ratio_threshold": float(p.capital_ratio_threshold),
                "total_defaults": p.total_defaults,
                "total_distressed": p.total_distressed,
                "affected_bank_count": p.affected_bank_count,
                "propagation_depth": p.propagation_depth,
                "total_capital_loss": float(p.total_capital_loss),
                "credit_loss": float(p.credit_loss),
                "realized_liquidation_loss": float(p.realized_liquidation_loss),
                "mark_to_market_loss": float(p.mark_to_market_loss),
                "total_liquidity_shortfall": float(p.total_liquidity_shortfall),
                "total_forced_sale_value": float(p.total_forced_sale_value),
                "debtrank_score": float(p.debtrank_score),
            }
            for p in self.points
        ]


class SensitivityAnalyzer:
    """
    Deterministic grid sweep engine evaluating systemic resilience across parameter variations.
    """

    def __init__(
        self,
        banks: Sequence[Bank | Dict[str, Any]],
        exposures: Sequence[Exposure | Dict[str, Any]],
        asset_holdings: Optional[Dict[int, Dict[AssetClass, Decimal]]] = None,
    ) -> None:
        self.banks = banks
        self.exposures = exposures
        self.asset_holdings = asset_holdings
        self.engine = ContagionEngine(banks=banks, exposures=exposures, asset_holdings=asset_holdings)
        self.runner = ScenarioRunner(engine=self.engine)

        # Calculate baseline total capital for DebtRank
        if banks and isinstance(banks[0], dict):
            self.total_system_capital = sum((Decimal(str(b["capital"])) for b in banks), start=Decimal("0.0000"))
        else:
            self.total_system_capital = sum((Decimal(str(b.capital)) for b in banks), start=Decimal("0.0000"))

    @classmethod
    def from_db(cls, db: Session) -> "SensitivityAnalyzer":
        """Factory constructing analyzer from active database models."""
        banks = db.query(Bank).all()
        exposures = db.query(Exposure).all()
        return cls(banks=banks, exposures=exposures)

    def run_liquidity_sweep(
        self,
        trigger_bank_ids: Union[int, List[int]],
        shocks: Optional[Sequence[Decimal]] = None,
        recovery_rate: Optional[Decimal] = None,
        market_impact_multiplier: Decimal = Decimal("1.0000"),
        capital_ratio_threshold: Decimal = DEFAULT_CAPITAL_RATIO_THRESHOLD,
    ) -> SensitivitySweepResult:
        """Evaluate sensitivity to liquidity outflow shocks (0% to 50% default)."""
        if isinstance(trigger_bank_ids, int):
            trigger_ids = [trigger_bank_ids]
        else:
            trigger_ids = list(dict.fromkeys(trigger_bank_ids))

        if shocks is None:
            shocks = [Decimal(f"{s / 100:.2f}") for s in range(0, 55, 5)]  # 0%, 5%, 10%, ..., 50%

        points: List[SensitivityPoint] = []
        for shock in shocks:
            cfg = ScenarioConfig(
                name=f"Liquidity Sweep {shock}",
                initial_default_bank_ids=trigger_ids,
                capital_ratio_threshold=capital_ratio_threshold,
                recovery_rate_override=recovery_rate,
                liquidity_shock_ratio=shock,
                market_impact_multiplier=market_impact_multiplier,
            )
            res = self.runner.run_scenario(cfg)
            m = res.metrics
            credit_loss = m.total_capital_loss - m.total_realized_loss - m.total_mark_to_market_loss
            debtrank = (
                m.total_capital_loss / self.total_system_capital
                if self.total_system_capital > Decimal("0.0000")
                else Decimal("0.0000")
            )

            points.append(
                SensitivityPoint(
                    trigger_bank_ids=trigger_ids,
                    liquidity_shock_ratio=shock,
                    recovery_rate=recovery_rate,
                    market_impact_multiplier=market_impact_multiplier,
                    capital_ratio_threshold=capital_ratio_threshold,
                    total_defaults=m.total_defaults,
                    total_distressed=m.total_distressed,
                    affected_bank_count=m.affected_bank_count,
                    propagation_depth=m.propagation_depth,
                    total_capital_loss=m.total_capital_loss,
                    credit_loss=credit_loss,
                    realized_liquidation_loss=m.total_realized_loss,
                    mark_to_market_loss=m.total_mark_to_market_loss,
                    total_liquidity_shortfall=m.total_liquidity_shortfall,
                    total_forced_sale_value=m.total_forced_sale_value,
                    debtrank_score=debtrank,
                )
            )

        return SensitivitySweepResult(
            name="Liquidity Shock Outflow Sweep",
            total_evaluations=len(points),
            points=points,
        )

    def run_recovery_sweep(
        self,
        trigger_bank_ids: Union[int, List[int]],
        recovery_rates: Optional[Sequence[Decimal]] = None,
        liquidity_shock_ratio: Decimal = Decimal("0.0000"),
        market_impact_multiplier: Decimal = Decimal("1.0000"),
        capital_ratio_threshold: Decimal = DEFAULT_CAPITAL_RATIO_THRESHOLD,
    ) -> SensitivitySweepResult:
        """Evaluate sensitivity to counterparty recovery rate assumptions (0% to 100%)."""
        if isinstance(trigger_bank_ids, int):
            trigger_ids = [trigger_bank_ids]
        else:
            trigger_ids = list(dict.fromkeys(trigger_bank_ids))

        if recovery_rates is None:
            recovery_rates = [Decimal(f"{r / 100:.2f}") for r in range(0, 110, 10)]  # 0%, 10%, ..., 100%

        points: List[SensitivityPoint] = []
        for rec in recovery_rates:
            cfg = ScenarioConfig(
                name=f"Recovery Sweep {rec}",
                initial_default_bank_ids=trigger_ids,
                capital_ratio_threshold=capital_ratio_threshold,
                recovery_rate_override=rec,
                liquidity_shock_ratio=liquidity_shock_ratio,
                market_impact_multiplier=market_impact_multiplier,
            )
            res = self.runner.run_scenario(cfg)
            m = res.metrics
            credit_loss = m.total_capital_loss - m.total_realized_loss - m.total_mark_to_market_loss
            debtrank = (
                m.total_capital_loss / self.total_system_capital
                if self.total_system_capital > Decimal("0.0000")
                else Decimal("0.0000")
            )

            points.append(
                SensitivityPoint(
                    trigger_bank_ids=trigger_ids,
                    liquidity_shock_ratio=liquidity_shock_ratio,
                    recovery_rate=rec,
                    market_impact_multiplier=market_impact_multiplier,
                    capital_ratio_threshold=capital_ratio_threshold,
                    total_defaults=m.total_defaults,
                    total_distressed=m.total_distressed,
                    affected_bank_count=m.affected_bank_count,
                    propagation_depth=m.propagation_depth,
                    total_capital_loss=m.total_capital_loss,
                    credit_loss=credit_loss,
                    realized_liquidation_loss=m.total_realized_loss,
                    mark_to_market_loss=m.total_mark_to_market_loss,
                    total_liquidity_shortfall=m.total_liquidity_shortfall,
                    total_forced_sale_value=m.total_forced_sale_value,
                    debtrank_score=debtrank,
                )
            )

        return SensitivitySweepResult(
            name="Counterparty Recovery Rate Sweep",
            total_evaluations=len(points),
            points=points,
        )

    def run_market_impact_sweep(
        self,
        trigger_bank_ids: Union[int, List[int]],
        multipliers: Optional[Sequence[Decimal]] = None,
        liquidity_shock_ratio: Decimal = Decimal("0.2000"),
        recovery_rate: Optional[Decimal] = None,
        capital_ratio_threshold: Decimal = DEFAULT_CAPITAL_RATIO_THRESHOLD,
    ) -> SensitivitySweepResult:
        """Evaluate sensitivity to asset market depth / price impact elasticity (0.5x to 3.0x)."""
        if isinstance(trigger_bank_ids, int):
            trigger_ids = [trigger_bank_ids]
        else:
            trigger_ids = list(dict.fromkeys(trigger_bank_ids))

        if multipliers is None:
            multipliers = [Decimal("0.5000"), Decimal("1.0000"), Decimal("1.5000"), Decimal("2.0000"), Decimal("2.5000"), Decimal("3.0000")]

        points: List[SensitivityPoint] = []
        for mult in multipliers:
            cfg = ScenarioConfig(
                name=f"Price Impact Sweep {mult}",
                initial_default_bank_ids=trigger_ids,
                capital_ratio_threshold=capital_ratio_threshold,
                recovery_rate_override=recovery_rate,
                liquidity_shock_ratio=liquidity_shock_ratio,
                market_impact_multiplier=mult,
            )
            res = self.runner.run_scenario(cfg)
            m = res.metrics
            credit_loss = m.total_capital_loss - m.total_realized_loss - m.total_mark_to_market_loss
            debtrank = (
                m.total_capital_loss / self.total_system_capital
                if self.total_system_capital > Decimal("0.0000")
                else Decimal("0.0000")
            )

            points.append(
                SensitivityPoint(
                    trigger_bank_ids=trigger_ids,
                    liquidity_shock_ratio=liquidity_shock_ratio,
                    recovery_rate=recovery_rate,
                    market_impact_multiplier=mult,
                    capital_ratio_threshold=capital_ratio_threshold,
                    total_defaults=m.total_defaults,
                    total_distressed=m.total_distressed,
                    affected_bank_count=m.affected_bank_count,
                    propagation_depth=m.propagation_depth,
                    total_capital_loss=m.total_capital_loss,
                    credit_loss=credit_loss,
                    realized_liquidation_loss=m.total_realized_loss,
                    mark_to_market_loss=m.total_mark_to_market_loss,
                    total_liquidity_shortfall=m.total_liquidity_shortfall,
                    total_forced_sale_value=m.total_forced_sale_value,
                    debtrank_score=debtrank,
                )
            )

        return SensitivitySweepResult(
            name="Market Price Impact Elasticity Sweep",
            total_evaluations=len(points),
            points=points,
        )
