"""
Financial asset classes, market depth parameters, and deterministic fire-sale pricing state.

Models market price impacts from forced asset sales and mark-to-market valuations.
"""

from copy import deepcopy
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from typing import Dict, Optional, Tuple


class AssetClass(str, Enum):
    """Supported tradable asset classes for liquidity and fire-sale modeling."""
    GOVERNMENT_BONDS = "GOVERNMENT_BONDS"  # Sovereign debt (high liquidity, lowest price impact)
    CORPORATE_BONDS = "CORPORATE_BONDS"    # Private debt (medium liquidity, moderate price impact)
    EQUITIES = "EQUITIES"                  # Listed equities (lower liquidity, higher price sensitivity)


@dataclass
class AssetSpec:
    """
    Market microstructure and liquidity characteristics for an asset class.
    """
    asset_class: AssetClass
    name: str
    initial_price: Decimal = Decimal("1.0000")
    market_depth: Decimal = Decimal("5000.0000")        # Base market depth in INR Crores (₹ Cr)
    impact_coefficient: Decimal = Decimal("0.3000")     # Price elasticity sensitivity
    max_price_impact: Decimal = Decimal("0.5000")       # Maximum cumulative price depression (e.g. 50%)
    haircut: Decimal = Decimal("0.0500")                # Liquidation execution haircut (e.g. 5%)


DEFAULT_ASSET_SPECS: Dict[AssetClass, AssetSpec] = {
    AssetClass.GOVERNMENT_BONDS: AssetSpec(
        asset_class=AssetClass.GOVERNMENT_BONDS,
        name="Government Sovereign Bonds",
        initial_price=Decimal("1.0000"),
        market_depth=Decimal("10000.0000"),
        impact_coefficient=Decimal("0.2000"),
        max_price_impact=Decimal("0.4000"),
        haircut=Decimal("0.0200"),
    ),
    AssetClass.CORPORATE_BONDS: AssetSpec(
        asset_class=AssetClass.CORPORATE_BONDS,
        name="Corporate Credit Securities",
        initial_price=Decimal("1.0000"),
        market_depth=Decimal("5000.0000"),
        impact_coefficient=Decimal("0.5000"),
        max_price_impact=Decimal("0.6000"),
        haircut=Decimal("0.1000"),
    ),
    AssetClass.EQUITIES: AssetSpec(
        asset_class=AssetClass.EQUITIES,
        name="Equities & Marketable Stocks",
        initial_price=Decimal("1.0000"),
        market_depth=Decimal("2000.0000"),
        impact_coefficient=Decimal("0.8000"),
        max_price_impact=Decimal("0.7500"),
        haircut=Decimal("0.2500"),
    ),
}

# Deterministic liquidation priority order: liquidate most liquid assets first
DEFAULT_LIQUIDATION_PRIORITY = [
    AssetClass.GOVERNMENT_BONDS,
    AssetClass.CORPORATE_BONDS,
    AssetClass.EQUITIES,
]


class MarketState:
    """
    Isolated in-memory pricing state tracking asset prices, sales volumes, and market impacts.
    """

    def __init__(self, specs: Optional[Dict[AssetClass, AssetSpec]] = None) -> None:
        self._specs: Dict[AssetClass, AssetSpec] = deepcopy(specs if specs is not None else DEFAULT_ASSET_SPECS)
        self._prices: Dict[AssetClass, Decimal] = {
            ac: spec.initial_price for ac, spec in self._specs.items()
        }
        self._cumulative_sales: Dict[AssetClass, Decimal] = {
            ac: Decimal("0.0000") for ac in self._specs
        }

    def get_price(self, asset_class: AssetClass) -> Decimal:
        """Return the current market price of the specified asset class."""
        return self._prices[asset_class]

    def get_haircut(self, asset_class: AssetClass) -> Decimal:
        """Return the liquidation execution haircut for the specified asset class."""
        return self._specs[asset_class].haircut

    def get_all_prices(self) -> Dict[AssetClass, Decimal]:
        """Return a copy of all current asset prices."""
        return dict(self._prices)

    def apply_forced_sale(
        self,
        asset_class: AssetClass,
        sale_amount: Decimal,
        market_impact_multiplier: Decimal = Decimal("1.0000"),
    ) -> Tuple[Decimal, Decimal, Decimal]:
        """
        Execute a forced asset sale and calculate the resulting market price impact.

        Formula:
            price_impact = min(max_impact, impact_coefficient * multiplier * (sale_amount / market_depth))
            new_price = max(0.0000, old_price * (1 - price_impact))

        Returns:
            Tuple of (old_price, new_price, price_impact_percentage)
        """
        if sale_amount <= Decimal("0.0000"):
            price = self._prices[asset_class]
            return price, price, Decimal("0.0000")

        spec = self._specs[asset_class]
        old_price = self._prices[asset_class]

        # Calculate incremental price impact
        raw_impact = spec.impact_coefficient * market_impact_multiplier * (sale_amount / spec.market_depth)
        price_impact = min(spec.max_price_impact, raw_impact)

        # Update price and cumulative volume
        new_price = max(Decimal("0.0000"), old_price * (Decimal("1.0000") - price_impact))
        self._prices[asset_class] = new_price
        self._cumulative_sales[asset_class] += sale_amount

        return old_price, new_price, price_impact
