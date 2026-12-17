"""
Deterministic Financial Contagion & Credit + Liquidity Risk Propagation Engine.

Models sequential round-by-round credit losses, liquidity shortfalls,
forced asset fire-sales, market price impacts, mark-to-market valuations,
and systemic cascade failures.
"""

from copy import deepcopy
from decimal import Decimal
from typing import Any, Dict, List, Optional, Sequence, Set, Union
from sqlalchemy.orm import Session

from app.engine.assets import (
    DEFAULT_LIQUIDATION_PRIORITY,
    AssetClass,
    MarketState,
)
from app.engine.results import (
    BankContagionSummary,
    ContagionEvent,
    ContagionEventType,
    ContagionResult,
    DefaultCause,
    SystemicMetrics,
)
from app.graph.financial_network import FinancialNetwork
from app.models.bank import Bank, BankStatus
from app.models.exposure import Exposure

DEFAULT_CAPITAL_RATIO_THRESHOLD = Decimal("0.08")


class ContagionEngine:
    """
    Engine executing deterministic credit contagion and liquidity fire-sale simulations
    on an isolated in-memory representation of banking network state.
    """

    def __init__(
        self,
        banks: Sequence[Bank | Dict[str, Any]],
        exposures: Sequence[Exposure | Dict[str, Any]],
        default_capital_ratio_threshold: Decimal = DEFAULT_CAPITAL_RATIO_THRESHOLD,
        asset_holdings: Optional[Dict[int, Dict[AssetClass, Decimal]]] = None,
    ) -> None:
        self.default_capital_ratio_threshold = default_capital_ratio_threshold
        self._banks: Dict[int, Dict[str, Any]] = {}
        self._exposures: List[Dict[str, Any]] = []

        # Load banks into internal dictionary map
        for b in banks:
            if isinstance(b, dict):
                bank_id = int(b["id"])
                cap = Decimal(str(b["capital"]))
                rwa = Decimal(str(b["risk_weighted_assets"]))
                tot_assets = Decimal(str(b["total_assets"]))
                cash = Decimal(str(b["cash"]))
                liab = Decimal(str(b["total_liabilities"]))

                # Establish initial asset holdings
                if asset_holdings and bank_id in asset_holdings:
                    holdings = {ac: Decimal(str(val)) for ac, val in asset_holdings[bank_id].items()}
                elif "asset_holdings" in b:
                    holdings = {
                        AssetClass(ac) if isinstance(ac, str) else ac: Decimal(str(val))
                        for ac, val in b["asset_holdings"].items()
                    }
                else:
                    # Default calibrated portfolio distribution from non-cash assets
                    non_cash = max(Decimal("0.0000"), tot_assets - cash)
                    holdings = {
                        AssetClass.GOVERNMENT_BONDS: non_cash * Decimal("0.5000"),
                        AssetClass.CORPORATE_BONDS: non_cash * Decimal("0.3500"),
                        AssetClass.EQUITIES: non_cash * Decimal("0.1500"),
                    }

                self._banks[bank_id] = {
                    "id": bank_id,
                    "name": str(b["name"]),
                    "capital": cap,
                    "total_assets": tot_assets,
                    "total_liabilities": liab,
                    "cash": cash,
                    "risk_weighted_assets": rwa,
                    "status": b.get("status", BankStatus.ACTIVE),
                    "asset_holdings": holdings,
                }
            else:
                bank_id = b.id
                cap = Decimal(str(b.capital))
                rwa = Decimal(str(b.risk_weighted_assets))
                tot_assets = Decimal(str(b.total_assets))
                cash = Decimal(str(b.cash))
                liab = Decimal(str(b.total_liabilities))

                if asset_holdings and bank_id in asset_holdings:
                    holdings = {ac: Decimal(str(val)) for ac, val in asset_holdings[bank_id].items()}
                else:
                    non_cash = max(Decimal("0.0000"), tot_assets - cash)
                    holdings = {
                        AssetClass.GOVERNMENT_BONDS: non_cash * Decimal("0.5000"),
                        AssetClass.CORPORATE_BONDS: non_cash * Decimal("0.3500"),
                        AssetClass.EQUITIES: non_cash * Decimal("0.1500"),
                    }

                self._banks[bank_id] = {
                    "id": bank_id,
                    "name": str(b.name),
                    "capital": cap,
                    "total_assets": tot_assets,
                    "total_liabilities": liab,
                    "cash": cash,
                    "risk_weighted_assets": rwa,
                    "status": b.status,
                    "asset_holdings": holdings,
                }

        # Load exposures into internal list
        for exp in exposures:
            if isinstance(exp, dict):
                self._exposures.append({
                    "id": exp.get("id"),
                    "lender_bank_id": int(exp["lender_bank_id"]),
                    "borrower_bank_id": int(exp["borrower_bank_id"]),
                    "amount": Decimal(str(exp["amount"])),
                    "recovery_rate": Decimal(str(exp["recovery_rate"])),
                })
            else:
                self._exposures.append({
                    "id": exp.id,
                    "lender_bank_id": int(exp.lender_bank_id),
                    "borrower_bank_id": int(exp.borrower_bank_id),
                    "amount": Decimal(str(exp.amount)),
                    "recovery_rate": Decimal(str(exp.recovery_rate)),
                })

        # Build NetworkX representation
        self._network = FinancialNetwork.build_from_entities(banks, exposures)

    @property
    def network(self) -> FinancialNetwork:
        """Return the underlying NetworkX financial network abstraction."""
        return self._network

    @staticmethod
    def calculate_capital_ratio(capital: Decimal, risk_weighted_assets: Decimal) -> Decimal:
        """
        Compute capital ratio: Capital / Risk-Weighted Assets.
        Guarantees safe division by zero handling.
        """
        if risk_weighted_assets <= Decimal("0"):
            return Decimal("1.0000") if capital >= Decimal("0") else Decimal("0.0000")
        return capital / risk_weighted_assets

    def propagate(
        self,
        initial_default_bank_ids: Optional[Union[int, Sequence[int]]] = None,
        capital_ratio_threshold: Optional[Decimal] = None,
        recovery_rate_override: Optional[Decimal] = None,
        liquidity_shock_ratio: Decimal = Decimal("0.0000"),
        market_impact_multiplier: Decimal = Decimal("1.0000"),
        capital_buffer_ratio: Decimal = Decimal("0.0000"),
        asset_holdings_override: Optional[Dict[int, Dict[AssetClass, Decimal]]] = None,
        initial_default_bank_id: Optional[Union[int, Sequence[int]]] = None,
    ) -> ContagionResult:
        """
        Execute deterministic round-based credit and liquidity fire-sale contagion simulation.
        """
        # Resolve argument alias
        raw_ids = initial_default_bank_ids if initial_default_bank_ids is not None else initial_default_bank_id

        if raw_ids is None:
            raise ValueError("At least one initial default bank ID must be provided.")

        if isinstance(raw_ids, int):
            init_ids = [raw_ids]
        else:
            init_ids = list(dict.fromkeys(raw_ids))

        if not init_ids:
            raise ValueError("At least one initial default bank ID must be provided.")

        for b_id in init_ids:
            if b_id not in self._banks:
                raise ValueError(f"Bank with ID {b_id} not found in financial network.")

        threshold = (
            capital_ratio_threshold
            if capital_ratio_threshold is not None
            else self.default_capital_ratio_threshold
        )

        # Create isolated working copies of bank balances and market state
        working_banks: Dict[int, Dict[str, Any]] = deepcopy(self._banks)
        market = MarketState()

        # Apply asset holdings override if supplied
        if asset_holdings_override:
            for b_id, override in asset_holdings_override.items():
                if b_id in working_banks:
                    working_banks[b_id]["asset_holdings"] = {
                        ac: Decimal(str(val)) for ac, val in override.items()
                    }

        # Initialize tracking metrics on working state
        for bank_id, state in working_banks.items():
            init_cap = state["capital"] * (Decimal("1.0000") + capital_buffer_ratio)
            state["capital"] = init_cap
            rwa = state["risk_weighted_assets"]
            state["initial_capital"] = init_cap
            state["initial_capital_ratio"] = self.calculate_capital_ratio(init_cap, rwa)
            state["initial_status"] = state["status"]
            state["total_loss_absorbed"] = Decimal("0.0000")
            state["total_realized_loss"] = Decimal("0.0000")
            state["total_mtm_loss"] = Decimal("0.0000")
            state["default_round"] = None
            state["default_cause"] = DefaultCause.NOT_APPLICABLE

        # Round 0: Mark initial exogenous defaults
        defaulted_banks_set: Set[int] = set()
        newly_defaulted_queue: List[int] = []

        for b_id in init_ids:
            trigger_bank = working_banks[b_id]
            trigger_bank["status"] = BankStatus.DEFAULTED
            trigger_bank["default_round"] = 0
            trigger_bank["default_cause"] = DefaultCause.EXOGENOUS_SHOCK
            defaulted_banks_set.add(b_id)
            newly_defaulted_queue.append(b_id)

        events: List[ContagionEvent] = []
        total_capital_loss = Decimal("0.0000")
        total_liquidity_shortfall = Decimal("0.0000")
        total_forced_sale_value = Decimal("0.0000")
        total_realized_loss = Decimal("0.0000")
        total_mark_to_market_loss = Decimal("0.0000")

        liquidity_stressed_bank_ids: Set[int] = set()
        fire_sale_bank_ids: Set[int] = set()
        market_affected_bank_ids: Set[int] = set()
        liquidity_processed_bank_ids: Set[int] = set()

        current_round = 1

        # Propagation Loop
        while newly_defaulted_queue or (current_round == 1 and liquidity_shock_ratio > Decimal("0.0000")):
            round_new_defaults: List[int] = []

            # ----------------------------------------------------
            # STEP 1: Counterparty Credit Losses
            # ----------------------------------------------------
            for failed_bank_id in newly_defaulted_queue:
                failed_bank_name = working_banks[failed_bank_id]["name"]

                for exp in self._exposures:
                    if exp["borrower_bank_id"] != failed_bank_id:
                        continue

                    lender_id = exp["lender_bank_id"]
                    lender_state = working_banks[lender_id]
                    lender_name = lender_state["name"]

                    exp_amount = exp["amount"]
                    rec_rate = (
                        recovery_rate_override
                        if recovery_rate_override is not None
                        else exp["recovery_rate"]
                    )
                    loss = exp_amount * (Decimal("1.0000") - rec_rate)

                    cap_before = lender_state["capital"]
                    cap_after = cap_before - loss
                    lender_state["capital"] = cap_after
                    lender_state["total_loss_absorbed"] += loss
                    total_capital_loss += loss

                    rwa = lender_state["risk_weighted_assets"]
                    ratio_after = self.calculate_capital_ratio(cap_after, rwa)

                    if lender_id in defaulted_banks_set:
                        resulting_status = BankStatus.DEFAULTED
                        default_cause = lender_state["default_cause"]
                        reason = (
                            f"Institution was already DEFAULTED ({default_cause.value}); absorbed additional "
                            f"credit loss of ₹{loss:.2f} Cr from borrower '{failed_bank_name}'."
                        )
                    elif ratio_after < threshold:
                        resulting_status = BankStatus.DEFAULTED
                        default_cause = DefaultCause.COUNTERPARTY_LOSS
                        lender_state["status"] = BankStatus.DEFAULTED
                        lender_state["default_round"] = current_round
                        lender_state["default_cause"] = default_cause
                        defaulted_banks_set.add(lender_id)
                        if lender_id not in round_new_defaults:
                            round_new_defaults.append(lender_id)
                        reason = (
                            f"Capital ratio dropped to {ratio_after * 100:.2f}% (below threshold "
                            f"{threshold * 100:.2f}%) after credit loss of ₹{loss:.2f} Cr from borrower '{failed_bank_name}'."
                        )
                    else:
                        resulting_status = BankStatus.DISTRESSED
                        default_cause = DefaultCause.NOT_APPLICABLE
                        lender_state["status"] = BankStatus.DISTRESSED
                        reason = (
                            f"Capital ratio dropped to {ratio_after * 100:.2f}% (remains above threshold "
                            f"{threshold * 100:.2f}%) after credit loss of ₹{loss:.2f} Cr from borrower '{failed_bank_name}'."
                        )

                    events.append(
                        ContagionEvent(
                            round_number=current_round,
                            affected_bank_id=lender_id,
                            affected_bank_name=lender_name,
                            event_type=ContagionEventType.COUNTERPARTY_LOSS,
                            failed_bank_id=failed_bank_id,
                            failed_bank_name=failed_bank_name,
                            exposure_amount=exp_amount,
                            recovery_rate=rec_rate,
                            loss_amount=loss,
                            capital_before=cap_before,
                            capital_after=cap_after,
                            capital_ratio_after=ratio_after,
                            resulting_status=resulting_status,
                            reason=reason,
                            default_cause=default_cause,
                        )
                    )

            # ----------------------------------------------------
            # STEP 2: Liquidity Stress, Shortfall & Fire Sales
            # ----------------------------------------------------
            if liquidity_shock_ratio > Decimal("0.0000"):
                # In Round 1, all distressed/defaulted or trigger institutions experience liquidity stress
                # In later rounds, newly distressed/defaulted institutions experience stress
                stressed_candidates = [
                    b_id for b_id in sorted(working_banks.keys())
                    if b_id not in liquidity_processed_bank_ids
                    and (working_banks[b_id]["status"] in (BankStatus.DEFAULTED, BankStatus.DISTRESSED) or b_id in init_ids)
                ]

                for b_id in stressed_candidates:
                    liquidity_processed_bank_ids.add(b_id)
                    b_state = working_banks[b_id]
                    b_name = b_state["name"]
                    liab = b_state["total_liabilities"]

                    required_liquidity = liab * liquidity_shock_ratio
                    avail_cash = b_state["cash"]

                    if avail_cash >= required_liquidity:
                        b_state["cash"] -= required_liquidity
                    else:
                        # Cash shortfall occurs
                        shortfall = required_liquidity - avail_cash
                        b_state["cash"] = Decimal("0.0000")
                        total_liquidity_shortfall += shortfall
                        liquidity_stressed_bank_ids.add(b_id)

                        events.append(
                            ContagionEvent(
                                round_number=current_round,
                                affected_bank_id=b_id,
                                affected_bank_name=b_name,
                                event_type=ContagionEventType.LIQUIDITY_SHORTFALL,
                                loss_amount=shortfall,
                                capital_before=b_state["capital"],
                                capital_after=b_state["capital"],
                                capital_ratio_after=self.calculate_capital_ratio(b_state["capital"], b_state["risk_weighted_assets"]),
                                resulting_status=b_state["status"],
                                reason=f"Liquidity shortfall of ₹{shortfall:.2f} Cr under {liquidity_shock_ratio * 100:.1f}% outflow shock.",
                            )
                        )

                        # Liquidate assets in deterministic priority order
                        rem_shortfall = shortfall
                        for asset_class in DEFAULT_LIQUIDATION_PRIORITY:
                            if rem_shortfall <= Decimal("0.0000"):
                                break

                            avail_holding = b_state["asset_holdings"].get(asset_class, Decimal("0.0000"))
                            if avail_holding <= Decimal("0.0000"):
                                continue

                            curr_price = market.get_price(asset_class)
                            haircut = market.get_haircut(asset_class)
                            if curr_price <= Decimal("0.0000"):
                                continue

                            net_unit_proceeds = curr_price * (Decimal("1.0000") - haircut)
                            max_proceeds = avail_holding * net_unit_proceeds

                            if max_proceeds <= rem_shortfall:
                                sold_amount = avail_holding
                                proceeds = max_proceeds
                                rem_shortfall -= proceeds
                            else:
                                sold_amount = rem_shortfall / net_unit_proceeds
                                proceeds = rem_shortfall
                                rem_shortfall = Decimal("0.0000")

                            b_state["asset_holdings"][asset_class] -= sold_amount
                            realized_loss = (sold_amount * curr_price) - proceeds
                            b_state["capital"] -= realized_loss
                            b_state["total_realized_loss"] += realized_loss
                            b_state["total_loss_absorbed"] += realized_loss
                            total_realized_loss += realized_loss
                            total_capital_loss += realized_loss
                            total_forced_sale_value += sold_amount
                            fire_sale_bank_ids.add(b_id)

                            events.append(
                                ContagionEvent(
                                    round_number=current_round,
                                    affected_bank_id=b_id,
                                    affected_bank_name=b_name,
                                    event_type=ContagionEventType.FORCED_ASSET_SALE,
                                    asset_class=asset_class,
                                    sale_amount=sold_amount,
                                    realized_loss=realized_loss,
                                    capital_before=b_state["capital"] + realized_loss,
                                    capital_after=b_state["capital"],
                                    capital_ratio_after=self.calculate_capital_ratio(b_state["capital"], b_state["risk_weighted_assets"]),
                                    resulting_status=b_state["status"],
                                    reason=f"Liquidated ₹{sold_amount:.2f} Cr of {asset_class.value} with ₹{realized_loss:.2f} Cr realized haircut loss.",
                                )
                            )

                            # Apply market price impact
                            old_p, new_p, impact = market.apply_forced_sale(
                                asset_class=asset_class,
                                sale_amount=sold_amount,
                                market_impact_multiplier=market_impact_multiplier,
                            )

                            events.append(
                                ContagionEvent(
                                    round_number=current_round,
                                    affected_bank_id=b_id,
                                    affected_bank_name=b_name,
                                    event_type=ContagionEventType.ASSET_PRICE_IMPACT,
                                    asset_class=asset_class,
                                    sale_amount=sold_amount,
                                    price_before=old_p,
                                    price_after=new_p,
                                    reason=f"{asset_class.value} price fell from {old_p:.4f} to {new_p:.4f} (-{impact * 100:.2f}%).",
                                )
                            )

                            # Transmit Mark-to-Market losses to ALL holders of this asset class
                            if old_p > new_p:
                                drop_pct = (old_p - new_p) / old_p
                                for holder_id, holder_state in sorted(working_banks.items()):
                                    holder_name = holder_state["name"]
                                    holding_val = holder_state["asset_holdings"].get(asset_class, Decimal("0.0000"))

                                    if holding_val > Decimal("0.0000"):
                                        mtm_loss = holding_val * drop_pct
                                        cap_before_mtm = holder_state["capital"]
                                        cap_after_mtm = cap_before_mtm - mtm_loss
                                        holder_state["capital"] = cap_after_mtm
                                        holder_state["total_mtm_loss"] += mtm_loss
                                        holder_state["total_loss_absorbed"] += mtm_loss
                                        holder_state["asset_holdings"][asset_class] -= mtm_loss
                                        total_mark_to_market_loss += mtm_loss
                                        total_capital_loss += mtm_loss
                                        market_affected_bank_ids.add(holder_id)

                                        rwa_holder = holder_state["risk_weighted_assets"]
                                        ratio_holder = self.calculate_capital_ratio(cap_after_mtm, rwa_holder)

                                        if holder_id in defaulted_banks_set:
                                            resulting_st = BankStatus.DEFAULTED
                                            cause = holder_state["default_cause"]
                                            mtm_reason = f"Absorbed ₹{mtm_loss:.2f} Cr MTM loss on {asset_class.value} (already DEFAULTED)."
                                        elif ratio_holder < threshold:
                                            resulting_st = BankStatus.DEFAULTED
                                            cause = DefaultCause.MARK_TO_MARKET_LOSS
                                            holder_state["status"] = BankStatus.DEFAULTED
                                            holder_state["default_round"] = current_round
                                            holder_state["default_cause"] = cause
                                            defaulted_banks_set.add(holder_id)
                                            if holder_id not in round_new_defaults:
                                                round_new_defaults.append(holder_id)
                                            mtm_reason = (
                                                f"Capital ratio dropped to {ratio_holder * 100:.2f}% (below threshold "
                                                f"{threshold * 100:.2f}%) due to ₹{mtm_loss:.2f} Cr fire-sale MTM loss on {asset_class.value}."
                                            )
                                        else:
                                            resulting_st = BankStatus.DISTRESSED
                                            cause = DefaultCause.NOT_APPLICABLE
                                            holder_state["status"] = BankStatus.DISTRESSED
                                            mtm_reason = (
                                                f"Capital ratio dropped to {ratio_holder * 100:.2f}% after ₹{mtm_loss:.2f} Cr "
                                                f"fire-sale MTM loss on {asset_class.value}."
                                            )

                                        events.append(
                                            ContagionEvent(
                                                round_number=current_round,
                                                affected_bank_id=holder_id,
                                                affected_bank_name=holder_name,
                                                event_type=ContagionEventType.MARK_TO_MARKET_LOSS,
                                                asset_class=asset_class,
                                                mtm_loss=mtm_loss,
                                                capital_before=cap_before_mtm,
                                                capital_after=cap_after_mtm,
                                                capital_ratio_after=ratio_holder,
                                                resulting_status=resulting_st,
                                                reason=mtm_reason,
                                                default_cause=cause,
                                            )
                                        )

            # Advance round loop
            if round_new_defaults:
                newly_defaulted_queue = round_new_defaults
                current_round += 1
            else:
                newly_defaulted_queue = []
                # If round 1 executed without defaults, advance round counter
                if current_round == 1:
                    current_round += 1
                break

        # Compile summaries & systemic impact metrics
        bank_summaries: Dict[int, BankContagionSummary] = {}
        distressed_bank_ids: List[int] = []

        for bank_id, state in working_banks.items():
            final_cap = state["capital"]
            rwa = state["risk_weighted_assets"]
            final_ratio = self.calculate_capital_ratio(final_cap, rwa)
            final_status = state["status"]

            if final_status == BankStatus.DISTRESSED:
                distressed_bank_ids.append(bank_id)

            bank_summaries[bank_id] = BankContagionSummary(
                bank_id=bank_id,
                name=state["name"],
                initial_capital=state["initial_capital"],
                final_capital=final_cap,
                initial_capital_ratio=state["initial_capital_ratio"],
                final_capital_ratio=final_ratio,
                initial_status=state["initial_status"],
                final_status=final_status,
                total_loss_absorbed=state["total_loss_absorbed"],
                default_round=state["default_round"],
                default_cause=state["default_cause"],
                total_realized_loss=state["total_realized_loss"],
                total_mtm_loss=state["total_mtm_loss"],
                remaining_cash=state["cash"],
                final_asset_holdings=dict(state["asset_holdings"]),
            )

        max_round_executed = max((e.round_number for e in events), default=0)
        total_banks = len(working_banks)
        total_defaults = len(defaulted_banks_set)
        total_distressed = len(distressed_bank_ids)
        affected_count = total_defaults + total_distressed

        metrics = SystemicMetrics(
            total_banks=total_banks,
            total_defaults=total_defaults,
            total_distressed=total_distressed,
            total_capital_loss=total_capital_loss,
            propagation_depth=max_round_executed,
            affected_bank_count=affected_count,
            default_rate=Decimal(total_defaults) / Decimal(total_banks),
            distressed_rate=Decimal(total_distressed) / Decimal(total_banks),
            affected_rate=Decimal(affected_count) / Decimal(total_banks),
            liquidity_stressed_bank_count=len(liquidity_stressed_bank_ids),
            fire_sale_bank_count=len(fire_sale_bank_ids),
            market_affected_bank_count=len(market_affected_bank_ids),
            total_liquidity_shortfall=total_liquidity_shortfall,
            total_forced_sale_value=total_forced_sale_value,
            total_realized_loss=total_realized_loss,
            total_mark_to_market_loss=total_mark_to_market_loss,
        )

        init_names = [working_banks[b_id]["name"] for b_id in init_ids]

        return ContagionResult(
            initial_default_bank_ids=init_ids,
            initial_default_bank_names=init_names,
            capital_ratio_threshold=threshold,
            total_propagation_rounds=max_round_executed,
            defaulted_bank_ids=sorted(list(defaulted_banks_set)),
            distressed_bank_ids=sorted(distressed_bank_ids),
            total_capital_loss=total_capital_loss,
            metrics=metrics,
            events=events,
            bank_summaries=bank_summaries,
            recovery_rate_override=recovery_rate_override,
            liquidity_shock_ratio=liquidity_shock_ratio,
            final_asset_prices=market.get_all_prices(),
            total_liquidity_shortfall=total_liquidity_shortfall,
            total_forced_sale_value=total_forced_sale_value,
            total_realized_loss=total_realized_loss,
            total_mark_to_market_loss=total_mark_to_market_loss,
        )


def run_contagion_from_db(
    db: Session,
    initial_default_bank_id: Union[int, Sequence[int]],
    capital_ratio_threshold: Optional[Decimal] = None,
    recovery_rate_override: Optional[Decimal] = None,
    liquidity_shock_ratio: Decimal = Decimal("0.0000"),
    market_impact_multiplier: Decimal = Decimal("1.0000"),
) -> ContagionResult:
    """
    Convenience helper to fetch current active state from database and execute contagion simulation.
    Does NOT mutate database records.
    """
    banks = db.query(Bank).all()
    exposures = db.query(Exposure).all()
    engine = ContagionEngine(banks=banks, exposures=exposures)
    return engine.propagate(
        initial_default_bank_ids=initial_default_bank_id,
        capital_ratio_threshold=capital_ratio_threshold,
        recovery_rate_override=recovery_rate_override,
        liquidity_shock_ratio=liquidity_shock_ratio,
        market_impact_multiplier=market_impact_multiplier,
    )
