"""
FastAPI route endpoint for System Overview dashboard.
"""

from decimal import Decimal
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.analytics.engine import SystemicRiskAnalytics
from app.database.session import get_db
from app.models.bank import Bank, BankStatus
from app.schemas.overview import (
    CentralitySummarySchema,
    SystemOverviewResponse,
    TopRankedBankSchema,
)

router = APIRouter(tags=["System Overview"])


@router.get(
    "/overview",
    response_model=SystemOverviewResponse,
    status_code=status.HTTP_200_OK,
    summary="Get macroprudential systemic overview",
    description="Returns high-level macroprudential dashboard statistics, aggregate health metrics, and top systemic institutions.",
)
def get_system_overview_endpoint(
    db: Session = Depends(get_db),
) -> SystemOverviewResponse:
    """Provide a frontend-ready macroprudential system overview."""
    analytics = SystemicRiskAnalytics.from_db(db)
    system_wide = analytics.compute_system_wide_analytics(liquidity_shock_ratio=Decimal("0.0000"))
    rankings = analytics.get_rankings(liquidity_shock_ratio=Decimal("0.0000"))

    # Count current database statuses
    banks = db.query(Bank).all()
    defaulted_count = sum(1 for b in banks if b.status == BankStatus.DEFAULTED)
    distressed_count = sum(1 for b in banks if b.status == BankStatus.DISTRESSED)

    # Centrality summaries
    profiles = list(system_wide.profiles.values())
    avg_pagerank = (
        sum((p.centrality.pagerank for p in profiles), 0.0) / len(profiles)
        if profiles
        else 0.0
    )
    max_betweenness = max((p.centrality.betweenness_centrality for p in profiles), default=0.0)

    return SystemOverviewResponse(
        total_banks=system_wide.total_banks,
        total_assets=system_wide.total_assets,
        total_capital=system_wide.total_capital,
        total_liabilities=sum((b.total_liabilities for b in banks), Decimal("0.0000")),
        total_interbank_exposure=system_wide.total_network_exposure,
        average_capital_ratio=system_wide.average_capital_ratio,
        defaulted_bank_count=defaulted_count,
        distressed_bank_count=distressed_count,
        centrality_summary=CentralitySummarySchema(
            average_pagerank=avg_pagerank,
            max_betweenness=max_betweenness,
        ),
        top_banks_by_failure_impact=[
            TopRankedBankSchema(
                rank=r.rank,
                bank_id=r.bank_id,
                bank_name=r.bank_name,
                metric_value=r.metric_value,
                formatted_metric=r.formatted_metric,
                context_note=r.context_note,
            )
            for r in rankings.failure_impact_ranking[:5]
        ],
        top_banks_by_pagerank=[
            TopRankedBankSchema(
                rank=r.rank,
                bank_id=r.bank_id,
                bank_name=r.bank_name,
                metric_value=r.metric_value,
                formatted_metric=r.formatted_metric,
                context_note=r.context_note,
            )
            for r in rankings.centrality_ranking[:5]
        ],
        top_banks_by_exposure_concentration=[
            TopRankedBankSchema(
                rank=r.rank,
                bank_id=r.bank_id,
                bank_name=r.bank_name,
                metric_value=r.metric_value,
                formatted_metric=r.formatted_metric,
                context_note=r.context_note,
            )
            for r in rankings.concentration_ranking[:5]
        ],
    )
