from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import TYPE_CHECKING, List
from sqlalchemy import CheckConstraint, DateTime, Enum as SQLEnum, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:
    from app.models.exposure import Exposure


class BankStatus(str, Enum):
    """Lifecycle and solvency status of a financial institution."""
    ACTIVE = "ACTIVE"
    DISTRESSED = "DISTRESSED"
    DEFAULTED = "DEFAULTED"


class Bank(Base):
    """
    SQLAlchemy model representing an interconnected banking institution.
    
    All monetary amounts are denominated in INR Crores (₹ Cr).
    """
    __tablename__ = "banks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    
    # Financial balance sheet values in INR Crores (₹ Cr)
    capital: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    total_assets: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    total_liabilities: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    cash: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    risk_weighted_assets: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)

    # Bank status
    status: Mapped[BankStatus] = mapped_column(
        SQLEnum(BankStatus, name="bank_status_enum", native_enum=False),
        default=BankStatus.ACTIVE,
        nullable=False,
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Exposures where this bank is the creditor (lender)
    outgoing_exposures: Mapped[List["Exposure"]] = relationship(
        "Exposure",
        foreign_keys="Exposure.lender_bank_id",
        back_populates="lender",
        cascade="all, delete-orphan",
    )

    # Exposures where this bank is the debtor (borrower)
    incoming_exposures: Mapped[List["Exposure"]] = relationship(
        "Exposure",
        foreign_keys="Exposure.borrower_bank_id",
        back_populates="borrower",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        CheckConstraint("capital >= 0", name="chk_bank_capital_non_negative"),
        CheckConstraint("total_assets >= 0", name="chk_bank_total_assets_non_negative"),
        CheckConstraint("total_liabilities >= 0", name="chk_bank_total_liabilities_non_negative"),
        CheckConstraint("cash >= 0", name="chk_bank_cash_non_negative"),
        CheckConstraint("risk_weighted_assets >= 0", name="chk_bank_rwa_non_negative"),
    )

    def __repr__(self) -> str:
        return f"<Bank(id={self.id}, name='{self.name}', status='{self.status}', capital={self.capital})>"
