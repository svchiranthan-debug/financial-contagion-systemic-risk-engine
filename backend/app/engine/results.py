"""
Result data models, audit trail structures, and systemic impact metrics for contagion analysis.

Tracks step-by-step transmission of credit losses, capital depletion,
liquidity shortfalls, forced asset liquidations, market price impact, mark-to-market losses,
and network-level impact metrics.
"""

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Dict, List, Optional

from app.engine.assets import AssetClass
from app.models.bank import BankStatus


class DefaultCause(str, Enum):
    """Reason for an institution's insolvency or failure."""
    EXOGENOUS_SHOCK = "EXOGENOUS_SHOCK"          # Failed initially as external trigger shock
    COUNTERPARTY_LOSS = "COUNTERPARTY_LOSS"      # Failed endogenously from counterparty credit losses
    LIQUIDITY_SHORTFALL = "LIQUIDITY_SHORTFALL"  # Failed from catastrophic liquidity run / shortfall
    MARK_TO_MARKET_LOSS = "MARK_TO_MARKET_LOSS"  # Failed from asset fire-sale MTM capital devaluation
    NOT_APPLICABLE = "NOT_APPLICABLE"            # Institution remained solvent (ACTIVE or DISTRESSED)


class ContagionEventType(str, Enum):
    """Classification of systemic transmission events."""
    COUNTERPARTY_LOSS = "COUNTERPARTY_LOSS"      # Bilateral credit default write-down
    LIQUIDITY_SHORTFALL = "LIQUIDITY_SHORTFALL"  # Cash exhaustion under outflow shock
    FORCED_ASSET_SALE = "FORCED_ASSET_SALE"      # Liquidation of securities to cover shortfall
    ASSET_PRICE_IMPACT = "ASSET_PRICE_IMPACT"    # Market price drop due to fire-sale volume
    MARK_TO_MARKET_LOSS = "MARK_TO_MARKET_LOSS"  # Balance sheet revaluation loss on common assets
    DEFAULT = "DEFAULT"                          # Solvency breach trigger


@dataclass
class SystemicMetrics:
    """
    Quantitative systemic risk, liquidity stress, and macroprudential impact metrics.
    """
    total_banks: int
    total_defaults: int
    total_distressed: int
    total_capital_loss: Decimal
    propagation_depth: int
    affected_bank_count: int
    default_rate: Decimal
    distressed_rate: Decimal
    affected_rate: Decimal
    # Liquidity & Fire-Sale Metrics
    liquidity_stressed_bank_count: int = 0
    fire_sale_bank_count: int = 0
    market_affected_bank_count: int = 0
    total_liquidity_shortfall: Decimal = Decimal("0.0000")
    total_forced_sale_value: Decimal = Decimal("0.0000")
    total_realized_loss: Decimal = Decimal("0.0000")
    total_mark_to_market_loss: Decimal = Decimal("0.0000")


@dataclass
class ContagionEvent:
    """
    Granular audit event detailing a specific credit loss or liquidity fire-sale transmission.
    """
    round_number: int
    affected_bank_id: int
    affected_bank_name: str
    event_type: ContagionEventType = ContagionEventType.COUNTERPARTY_LOSS
    failed_bank_id: Optional[int] = None
    failed_bank_name: Optional[str] = None
    exposure_amount: Decimal = Decimal("0.0000")
    recovery_rate: Decimal = Decimal("0.0000")
    loss_amount: Decimal = Decimal("0.0000")
    capital_before: Decimal = Decimal("0.0000")
    capital_after: Decimal = Decimal("0.0000")
    capital_ratio_after: Decimal = Decimal("0.0000")
    resulting_status: BankStatus = BankStatus.ACTIVE
    reason: str = ""
    default_cause: DefaultCause = DefaultCause.NOT_APPLICABLE
    # Fire-sale specific fields
    asset_class: Optional[AssetClass] = None
    sale_amount: Decimal = Decimal("0.0000")
    price_before: Decimal = Decimal("0.0000")
    price_after: Decimal = Decimal("0.0000")
    realized_loss: Decimal = Decimal("0.0000")
    mtm_loss: Decimal = Decimal("0.0000")

    def format_event(self) -> str:
        """Return a readable single-line description of the event."""
        if self.event_type == ContagionEventType.COUNTERPARTY_LOSS:
            cause_str = f" [Cause: {self.default_cause.value}]" if self.resulting_status == BankStatus.DEFAULTED else ""
            return (
                f"[Round {self.round_number} | CREDIT] Loss of ₹{self.loss_amount:.2f} Cr transmitted to "
                f"'{self.affected_bank_name}' (via default of '{self.failed_bank_name}'). "
                f"Capital: ₹{self.capital_before:.2f} Cr -> ₹{self.capital_after:.2f} Cr | "
                f"Ratio: {self.capital_ratio_after * 100:.2f}% | Status: {self.resulting_status.value}{cause_str}"
            )
        elif self.event_type == ContagionEventType.LIQUIDITY_SHORTFALL:
            return (
                f"[Round {self.round_number} | LIQUIDITY] Shortfall of ₹{self.loss_amount:.2f} Cr experienced by "
                f"'{self.affected_bank_name}'. Cash exhausted; initiating forced asset liquidation."
            )
        elif self.event_type == ContagionEventType.FORCED_ASSET_SALE:
            return (
                f"[Round {self.round_number} | FIRE-SALE] '{self.affected_bank_name}' liquidated ₹{self.sale_amount:.2f} Cr "
                f"of {self.asset_class.value if self.asset_class else 'Assets'}. Realized Haircut Loss: ₹{self.realized_loss:.2f} Cr."
            )
        elif self.event_type == ContagionEventType.ASSET_PRICE_IMPACT:
            drop_pct = (
                (self.price_before - self.price_after) / self.price_before * 100
                if self.price_before > 0
                else Decimal("0.0")
            )
            return (
                f"[Round {self.round_number} | MARKET] {self.asset_class.value if self.asset_class else 'Asset'} price dropped "
                f"{drop_pct:.2f}% ({self.price_before:.4f} -> {self.price_after:.4f}) due to fire-sale volume."
            )
        elif self.event_type == ContagionEventType.MARK_TO_MARKET_LOSS:
            cause_str = f" [Cause: {self.default_cause.value}]" if self.resulting_status == BankStatus.DEFAULTED else ""
            return (
                f"[Round {self.round_number} | MTM LOSS] '{self.affected_bank_name}' absorbed ₹{self.mtm_loss:.2f} Cr MTM loss "
                f"on {self.asset_class.value if self.asset_class else 'Holdings'}. Capital: ₹{self.capital_before:.2f} Cr -> ₹{self.capital_after:.2f} Cr | "
                f"Ratio: {self.capital_ratio_after * 100:.2f}% | Status: {self.resulting_status.value}{cause_str}"
            )
        else:
            return f"[Round {self.round_number}] {self.reason}"


@dataclass
class BankContagionSummary:
    """
    Final balance sheet snapshot and solvency state of a bank post-contagion.
    """
    bank_id: int
    name: str
    initial_capital: Decimal
    final_capital: Decimal
    initial_capital_ratio: Decimal
    final_capital_ratio: Decimal
    initial_status: BankStatus
    final_status: BankStatus
    total_loss_absorbed: Decimal
    default_round: Optional[int] = None
    default_cause: DefaultCause = DefaultCause.NOT_APPLICABLE
    # Liquidity breakdown
    total_realized_loss: Decimal = Decimal("0.0000")
    total_mtm_loss: Decimal = Decimal("0.0000")
    remaining_cash: Decimal = Decimal("0.0000")
    final_asset_holdings: Dict[AssetClass, Decimal] = field(default_factory=dict)


@dataclass
class ContagionResult:
    """
    Complete audit result of a deterministic contagion simulation run.
    """
    initial_default_bank_ids: List[int]
    initial_default_bank_names: List[str]
    capital_ratio_threshold: Decimal
    total_propagation_rounds: int
    defaulted_bank_ids: List[int]
    distressed_bank_ids: List[int]
    total_capital_loss: Decimal
    metrics: SystemicMetrics
    events: List[ContagionEvent] = field(default_factory=list)
    bank_summaries: Dict[int, BankContagionSummary] = field(default_factory=dict)
    recovery_rate_override: Optional[Decimal] = None
    liquidity_shock_ratio: Decimal = Decimal("0.0000")
    final_asset_prices: Dict[AssetClass, Decimal] = field(default_factory=dict)
    total_liquidity_shortfall: Decimal = Decimal("0.0000")
    total_forced_sale_value: Decimal = Decimal("0.0000")
    total_realized_loss: Decimal = Decimal("0.0000")
    total_mark_to_market_loss: Decimal = Decimal("0.0000")

    @property
    def initial_default_bank_id(self) -> int:
        """Backward-compatibility property for single initial default ID."""
        return self.initial_default_bank_ids[0] if self.initial_default_bank_ids else 0

    @property
    def initial_default_bank_name(self) -> str:
        """Backward-compatibility property for single initial default name."""
        return ", ".join(self.initial_default_bank_names)

    def get_events_for_bank(self, bank_id: int) -> List[ContagionEvent]:
        """Return all contagion events where the bank was affected."""
        return [e for e in self.events if e.affected_bank_id == bank_id]

    def format_report(self) -> str:
        """
        Generate a human-readable text report of the contagion execution.
        """
        trigger_str = ", ".join(
            f"{name} (ID: {b_id})"
            for b_id, name in zip(self.initial_default_bank_ids, self.initial_default_bank_names)
        )
        override_str = (
            f" (Override Applied: {self.recovery_rate_override * 100:.2f}%)"
            if self.recovery_rate_override is not None
            else " (Database Exposures)"
        )
        liq_str = f"{self.liquidity_shock_ratio * 100:.2f}% of liabilities"

        lines: List[str] = [
            "==================================================================",
            "             SYSTEMIC CONTAGION ANALYSIS REPORT                  ",
            "==================================================================",
            f"Trigger Bank(s) [Exogenous]    : {trigger_str}",
            f"Capital Ratio Default Threshold: {self.capital_ratio_threshold * 100:.2f}%",
            f"Recovery Rate Configuration    : {override_str}",
            f"Liquidity Outflow Shock        : {liq_str}",
            f"Total Propagation Rounds       : {self.total_propagation_rounds}",
            f"Total Systemic Capital Loss    : ₹{self.total_capital_loss:.2f} Cr",
            f"  - Realized Liquidation Loss  : ₹{self.total_realized_loss:.2f} Cr",
            f"  - Mark-to-Market Loss        : ₹{self.total_mark_to_market_loss:.2f} Cr",
            f"Total Forced Asset Sales       : ₹{self.total_forced_sale_value:.2f} Cr",
            f"Total Defaulted Institutions   : {self.metrics.total_defaults} / {self.metrics.total_banks} ({self.metrics.default_rate * 100:.1f}%)",
            f"Total Distressed Institutions  : {self.metrics.total_distressed} / {self.metrics.total_banks} ({self.metrics.distressed_rate * 100:.1f}%)",
            f"Total Affected Institutions    : {self.metrics.affected_bank_count} / {self.metrics.total_banks} ({self.metrics.affected_rate * 100:.1f}%)",
            "------------------------------------------------------------------",
            "CHRONOLOGICAL CONTAGION EVENTS:",
        ]

        if not self.events:
            lines.append("  (No secondary contagion events occurred)")
        else:
            for event in self.events:
                lines.append(f"  {event.format_event()}")

        if self.final_asset_prices:
            lines.extend([
                "------------------------------------------------------------------",
                "FINAL ASSET MARKET PRICES:",
            ])
            for ac, p in sorted(self.final_asset_prices.items(), key=lambda x: x[0].value):
                lines.append(f"  [{ac.value}] Market Price: {p:.4f} (Base: 1.0000)")

        lines.extend([
            "------------------------------------------------------------------",
            "FINAL INSTITUTION STATES:",
        ])

        for bank_id, summary in sorted(self.bank_summaries.items()):
            default_info = ""
            if summary.final_status == BankStatus.DEFAULTED:
                default_info = f" [Defaulted Round {summary.default_round} | Cause: {summary.default_cause.value}]"
            elif summary.final_status == BankStatus.DISTRESSED:
                default_info = " [DISTRESSED]"

            lines.append(
                f"  [{summary.name} (ID: {bank_id})] Status: {summary.final_status.value}{default_info} | "
                f"Capital: ₹{summary.initial_capital:.2f} Cr -> ₹{summary.final_capital:.2f} Cr (Loss: ₹{summary.total_loss_absorbed:.2f} Cr) | "
                f"Ratio: {summary.initial_capital_ratio * 100:.2f}% -> {summary.final_capital_ratio * 100:.2f}% | Cash: ₹{summary.remaining_cash:.2f} Cr"
            )

        lines.append("==================================================================")
        return "\n".join(lines)
