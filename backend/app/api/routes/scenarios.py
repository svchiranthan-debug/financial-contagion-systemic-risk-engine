"""
FastAPI route endpoints for scenario execution, orchestration, comparison, and stress testing.
"""

from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.engine.orchestration import ScenarioOrchestrator
from app.engine.scenarios import ScenarioRunner
from app.models.bank import Bank
from app.schemas.orchestration import (
    MultiScenarioComparisonRequest,
    MultiScenarioComparisonResponse,
    ScenarioTimelineResponse,
    UnifiedScenarioResponse,
)
from app.schemas.scenario import (
    LiquidityStressMatrixRowSchema,
    LiquidityStressTestRequest,
    LiquidityStressTestResponse,
    RecoveryRateStressTestRequest,
    RecoveryRateStressTestResponse,
    ScenarioRunRequest,
    StressMatrixRowSchema,
)

router = APIRouter(tags=["Scenarios & Stress Testing"])


@router.post(
    "/scenarios/run",
    response_model=UnifiedScenarioResponse,
    status_code=status.HTTP_200_OK,
    summary="Execute unified contagion scenario",
    description="Simulates combined credit contagion and liquidity fire-sales, returning system summary, bank ledger, and event timeline.",
)
def run_scenario_endpoint(
    request: ScenarioRunRequest,
    db: Session = Depends(get_db),
) -> UnifiedScenarioResponse:
    """Run an isolated in-memory contagion scenario with unified frontend payload."""
    orchestrator = ScenarioOrchestrator(db=db)
    try:
        return orchestrator.execute_unified_scenario(request)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.post(
    "/scenarios/compare",
    response_model=MultiScenarioComparisonResponse,
    status_code=status.HTTP_200_OK,
    summary="Compare multiple scenario configurations",
    description="Simulates and compares multiple independent scenarios, returning structured comparison metrics for charts.",
)
def compare_scenarios_endpoint(
    request: MultiScenarioComparisonRequest,
    db: Session = Depends(get_db),
) -> MultiScenarioComparisonResponse:
    """Run and compare multiple scenarios in isolated sessions."""
    orchestrator = ScenarioOrchestrator(db=db)
    try:
        return orchestrator.compare_scenarios(request)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.post(
    "/scenarios/timeline",
    response_model=ScenarioTimelineResponse,
    status_code=status.HTTP_200_OK,
    summary="Extract contagion event timeline",
    description="Executes a scenario and returns only the deterministically sequenced event stream.",
)
def get_scenario_timeline_endpoint(
    request: ScenarioRunRequest,
    db: Session = Depends(get_db),
) -> ScenarioTimelineResponse:
    """Extract deterministic contagion event timeline."""
    orchestrator = ScenarioOrchestrator(db=db)
    try:
        return orchestrator.extract_timeline(request)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.post(
    "/stress-tests/recovery-rate",
    response_model=RecoveryRateStressTestResponse,
    status_code=status.HTTP_200_OK,
    summary="Execute recovery rate stress matrix",
    description="Evaluates systemic vulnerability across a spectrum of recovery rates under identical initial shock conditions.",
)
def run_recovery_stress_matrix_endpoint(
    request: RecoveryRateStressTestRequest,
    db: Session = Depends(get_db),
) -> RecoveryRateStressTestResponse:
    """Run parameter sweep across specified recovery rates."""
    existing_banks = (
        db.query(Bank)
        .filter(Bank.id.in_(request.initial_default_bank_ids))
        .all()
    )
    existing_ids = {b.id for b in existing_banks}
    missing_ids = [b_id for b_id in request.initial_default_bank_ids if b_id not in existing_ids]

    if missing_ids:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Initial default bank ID(s) not found: {missing_ids}",
        )

    for rate in request.recovery_rates:
        if rate < 0 or rate > 1:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid recovery rate {rate}. Must be between 0.0 and 1.0",
            )

    runner = ScenarioRunner.from_db(db)
    matrix_result = runner.run_stress_matrix(
        initial_default_bank_ids=request.initial_default_bank_ids,
        recovery_rates=request.recovery_rates,
        capital_ratio_threshold=request.capital_ratio_threshold,
        base_name=request.scenario_name,
    )

    return RecoveryRateStressTestResponse(
        base_scenario_name=matrix_result.base_scenario_name,
        initial_default_bank_ids=matrix_result.initial_default_bank_ids,
        rows=[StressMatrixRowSchema.model_validate(r) for r in matrix_result.rows],
    )


@router.post(
    "/stress-tests/liquidity",
    response_model=LiquidityStressTestResponse,
    status_code=status.HTTP_200_OK,
    summary="Execute liquidity outflow stress matrix",
    description="Evaluates systemic vulnerability and fire-sale dynamics across a spectrum of liquidity shock ratios.",
)
def run_liquidity_stress_matrix_endpoint(
    request: LiquidityStressTestRequest,
    db: Session = Depends(get_db),
) -> LiquidityStressTestResponse:
    """Run parameter sweep across specified liquidity shock ratios."""
    existing_banks = (
        db.query(Bank)
        .filter(Bank.id.in_(request.initial_default_bank_ids))
        .all()
    )
    existing_ids = {b.id for b in existing_banks}
    missing_ids = [b_id for b_id in request.initial_default_bank_ids if b_id not in existing_ids]

    if missing_ids:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Initial default bank ID(s) not found: {missing_ids}",
        )

    for shock in request.liquidity_shock_ratios:
        if shock < 0 or shock > 1:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid liquidity shock ratio {shock}. Must be between 0.0 and 1.0",
            )

    runner = ScenarioRunner.from_db(db)
    matrix_result = runner.run_liquidity_stress_matrix(
        initial_default_bank_ids=request.initial_default_bank_ids,
        liquidity_shock_ratios=request.liquidity_shock_ratios,
        capital_ratio_threshold=request.capital_ratio_threshold,
        recovery_rate_override=request.recovery_rate_override,
        base_name=request.scenario_name,
    )

    return LiquidityStressTestResponse(
        base_scenario_name=matrix_result.base_scenario_name,
        initial_default_bank_ids=matrix_result.initial_default_bank_ids,
        rows=[LiquidityStressMatrixRowSchema.model_validate(r) for r in matrix_result.rows],
    )
