from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.bank import Bank
from app.models.exposure import Exposure
from app.schemas.exposure import ExposureCreate, ExposureResponse

router = APIRouter(prefix="/exposures", tags=["Exposures"])


@router.post(
    "",
    response_model=ExposureResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create interbank exposure",
    description="Records a directed bilateral credit exposure from a lender bank to a borrower bank.",
)
def create_exposure(
    exposure_in: ExposureCreate,
    db: Session = Depends(get_db),
) -> Exposure:
    """Create a new interbank exposure."""
    # Validate lender bank exists
    lender = db.query(Bank).filter(Bank.id == exposure_in.lender_bank_id).first()
    if not lender:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Lender bank with ID {exposure_in.lender_bank_id} does not exist.",
        )

    # Validate borrower bank exists
    borrower = db.query(Bank).filter(Bank.id == exposure_in.borrower_bank_id).first()
    if not borrower:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Borrower bank with ID {exposure_in.borrower_bank_id} does not exist.",
        )

    # Validate distinct counterparties (additional safeguard)
    if exposure_in.lender_bank_id == exposure_in.borrower_bank_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Lender bank and borrower bank cannot be the same institution.",
        )

    exposure = Exposure(
        lender_bank_id=exposure_in.lender_bank_id,
        borrower_bank_id=exposure_in.borrower_bank_id,
        amount=exposure_in.amount,
        recovery_rate=exposure_in.recovery_rate,
    )
    db.add(exposure)
    db.commit()
    db.refresh(exposure)
    return exposure


@router.get(
    "",
    response_model=List[ExposureResponse],
    status_code=status.HTTP_200_OK,
    summary="List all exposures",
    description="Retrieves a list of all recorded interbank exposures.",
)
def list_exposures(
    db: Session = Depends(get_db),
) -> List[Exposure]:
    """Retrieve all recorded exposures."""
    return db.query(Exposure).order_by(Exposure.id.asc()).all()


@router.get(
    "/{exposure_id}",
    response_model=ExposureResponse,
    status_code=status.HTTP_200_OK,
    summary="Get exposure by ID",
    description="Retrieves details for a specific bilateral exposure.",
)
def get_exposure(
    exposure_id: int,
    db: Session = Depends(get_db),
) -> Exposure:
    """Retrieve a single exposure by its identifier."""
    exposure = db.query(Exposure).filter(Exposure.id == exposure_id).first()
    if not exposure:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Exposure with ID {exposure_id} not found.",
        )
    return exposure
