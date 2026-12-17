"""
FastAPI route endpoints for Systemic Risk Analytics, Network Visualization, and Institutional Rankings.
"""

from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.analytics.engine import SystemicRiskAnalytics
from app.database.session import get_db
from app.engine.orchestration import ScenarioOrchestrator
from app.models.bank import Bank
from app.models.exposure import Exposure
from app.schemas.analytics import (
    BankFailureImpactSchema,
    BankSystemicProfileSchema,
    ExposureConcentrationSchema,
    FailureImpactRequest,
    NetworkCentralitySchema,
    RankedBankItemSchema,
    SystemicRankingsResponse,
)
from app.schemas.orchestration import UnifiedScenarioResponse
from app.schemas.overview import (
    NetworkEdgeSchema,
    NetworkGraphResponse,
    NetworkGraphSummarySchema,
    NetworkNodeSchema,
)
from app.schemas.scenario import ScenarioRunRequest

router = APIRouter(prefix="/analytics", tags=["Systemic Risk Analytics"])


@router.get(
    "/network",
    response_model=NetworkGraphResponse,
    status_code=status.HTTP_200_OK,
    summary="Get network graph visualization data",
    description="Returns interactive network graph nodes, directed edges, and topology summary for frontend visualization.",
)
def get_network_graph_endpoint(
    db: Session = Depends(get_db),
) -> NetworkGraphResponse:
    """Provide node-link graph representation of the interbank credit network."""
    analytics = SystemicRiskAnalytics.from_db(db)
    centrality_map = analytics.compute_network_centrality()

    banks = db.query(Bank).all()
    exposures = db.query(Exposure).all()
    bank_map = {b.id: b for b in banks}

    # Summary calculations
    edge_count = len(exposures)
    node_count = len(banks)
    total_exposure = sum((exp.amount for exp in exposures), Decimal("0.0000"))
    avg_exposure = (total_exposure / Decimal(edge_count)) if edge_count > 0 else Decimal("0.0000")
    max_exposure = max((exp.amount for exp in exposures), default=Decimal("0.0000"))

    summary = NetworkGraphSummarySchema(
        node_count=node_count,
        edge_count=edge_count,
        total_exposure=total_exposure,
        average_exposure=avg_exposure,
        maximum_exposure=max_exposure,
    )

    # Nodes
    nodes: list[NetworkNodeSchema] = []
    for b in sorted(banks, key=lambda x: x.id):
        c = centrality_map.get(b.id)
        pr = c.pagerank if c else 0.0
        bw = c.betweenness_centrality if c else 0.0
        win = c.weighted_in_degree if c else Decimal("0.0000")
        wout = c.weighted_out_degree if c else Decimal("0.0000")
        cap_ratio = b.capital / b.risk_weighted_assets if b.risk_weighted_assets > Decimal("0") else Decimal("1.0000")

        nodes.append(
            NetworkNodeSchema(
                bank_id=b.id,
                bank_name=b.name,
                capital=b.capital,
                capital_ratio=cap_ratio,
                status=b.status.value,
                page_rank=pr,
                betweenness=bw,
                weighted_in_degree=win,
                weighted_out_degree=wout,
            )
        )

    # Edges (Lender -> Borrower)
    edges: list[NetworkEdgeSchema] = []
    for exp in sorted(exposures, key=lambda x: x.id):
        lender = bank_map.get(exp.lender_bank_id)
        borrower = bank_map.get(exp.borrower_bank_id)
        edges.append(
            NetworkEdgeSchema(
                source_bank_id=exp.lender_bank_id,
                source_bank_name=lender.name if lender else "Unknown",
                target_bank_id=exp.borrower_bank_id,
                target_bank_name=borrower.name if borrower else "Unknown",
                exposure_amount=exp.amount,
                recovery_rate=exp.recovery_rate,
            )
        )

    return NetworkGraphResponse(
        summary=summary,
        nodes=nodes,
        edges=edges,
    )


@router.get(
    "/banks/{bank_id}",
    response_model=BankSystemicProfileSchema,
    status_code=status.HTTP_200_OK,
    summary="Get systemic profile for a single institution",
    description="Returns graph centrality, counterparty concentration, and simulated failure impact for a specific bank.",
)
def get_bank_systemic_profile(
    bank_id: int,
    liquidity_shock_ratio: Decimal = Query(
        default=Decimal("0.0000"),
        ge=Decimal("0.0"),
        le=Decimal("1.0"),
    ),
    db: Session = Depends(get_db),
) -> BankSystemicProfileSchema:
    """Retrieve systemic risk profile for one bank."""
    bank = db.query(Bank).filter(Bank.id == bank_id).first()
    if not bank:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Bank with ID {bank_id} not found.",
        )

    analytics = SystemicRiskAnalytics.from_db(db)
    system_wide = analytics.compute_system_wide_analytics(liquidity_shock_ratio=liquidity_shock_ratio)
    profile = system_wide.profiles.get(bank_id)

    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile for Bank ID {bank_id} could not be calculated.",
        )

    return BankSystemicProfileSchema(
        bank_id=profile.bank_id,
        bank_name=profile.bank_name,
        capital=profile.capital,
        capital_ratio=profile.capital_ratio,
        total_assets=profile.total_assets,
        total_liabilities=profile.total_liabilities,
        centrality=NetworkCentralitySchema.model_validate(profile.centrality),
        concentration=ExposureConcentrationSchema.model_validate(profile.concentration),
        failure_impact=BankFailureImpactSchema.model_validate(profile.failure_impact),
    )


@router.post(
    "/failure-impact",
    response_model=UnifiedScenarioResponse,
    status_code=status.HTTP_200_OK,
    summary="Simulate single-bank failure impact",
    description="Calculates the complete systemic destruction, ledger, and event timeline if a specific bank defaults.",
)
def evaluate_failure_impact(
    request: FailureImpactRequest,
    db: Session = Depends(get_db),
) -> UnifiedScenarioResponse:
    """Run single-bank failure impact simulation returning complete unified scenario result."""
    bank = db.query(Bank).filter(Bank.id == request.bank_id).first()
    if not bank:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Bank with ID {request.bank_id} not found.",
        )

    orchestrator = ScenarioOrchestrator(db=db)
    sc_req = ScenarioRunRequest(
        initial_default_bank_ids=[request.bank_id],
        scenario_name=f"Failure Impact Simulation: {bank.name}",
        liquidity_shock_ratio=request.liquidity_shock_ratio,
        recovery_rate_override=request.recovery_rate_override,
    )
    return orchestrator.execute_unified_scenario(sc_req)


@router.get(
    "/rankings",
    response_model=SystemicRankingsResponse,
    status_code=status.HTTP_200_OK,
    summary="Get systemic importance rankings across multiple dimensions",
    description="Returns institutions ranked separately by Network Centrality (PageRank), Exposure Concentration, and Failure Impact.",
)
def get_systemic_rankings(
    liquidity_shock_ratio: Decimal = Query(
        default=Decimal("0.0000"),
        ge=Decimal("0.0"),
        le=Decimal("1.0"),
    ),
    db: Session = Depends(get_db),
) -> SystemicRankingsResponse:
    """Compute and return multi-dimensional systemic rankings."""
    analytics = SystemicRiskAnalytics.from_db(db)
    rankings = analytics.get_rankings(liquidity_shock_ratio=liquidity_shock_ratio)

    return SystemicRankingsResponse(
        centrality_ranking=[RankedBankItemSchema.model_validate(r) for r in rankings.centrality_ranking],
        concentration_ranking=[RankedBankItemSchema.model_validate(r) for r in rankings.concentration_ranking],
        failure_impact_ranking=[RankedBankItemSchema.model_validate(r) for r in rankings.failure_impact_ranking],
    )
