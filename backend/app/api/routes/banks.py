from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.bank import Bank
from app.schemas.bank import BankCreate, BankResponse

router = APIRouter(prefix="/banks", tags=["Banks"])


@router.post(
    "",
    response_model=BankResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new bank",
    description="Registers a new interconnected banking institution into the network.",
)
def create_bank(
    bank_in: BankCreate,
    db: Session = Depends(get_db),
) -> Bank:
    """Create a new bank record."""
    existing_bank = db.query(Bank).filter(Bank.name == bank_in.name).first()
    if existing_bank:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Bank with name '{bank_in.name}' already exists.",
        )

    bank = Bank(
        name=bank_in.name,
        capital=bank_in.capital,
        total_assets=bank_in.total_assets,
        total_liabilities=bank_in.total_liabilities,
        cash=bank_in.cash,
        risk_weighted_assets=bank_in.risk_weighted_assets,
        status=bank_in.status,
    )
    db.add(bank)
    db.commit()
    db.refresh(bank)
    return bank


@router.get(
    "",
    response_model=List[BankResponse],
    status_code=status.HTTP_200_OK,
    summary="List all banks",
    description="Retrieves a list of all registered banking institutions.",
)
def list_banks(
    db: Session = Depends(get_db),
) -> List[Bank]:
    """Retrieve all banks."""
    return db.query(Bank).order_by(Bank.id.asc()).all()


@router.get(
    "/{bank_id}",
    response_model=BankResponse,
    status_code=status.HTTP_200_OK,
    summary="Get bank by ID",
    description="Retrieves balance sheet and status details for a specific bank.",
)
def get_bank(
    bank_id: int,
    db: Session = Depends(get_db),
) -> Bank:
    """Retrieve a single bank by its identifier."""
    bank = db.query(Bank).filter(Bank.id == bank_id).first()
    if not bank:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Bank with ID {bank_id} not found.",
        )
    return bank
