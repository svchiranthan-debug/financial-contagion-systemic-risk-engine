from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Numeric, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:
    from app.models.bank import Bank


class Exposure(Base):
    """
    SQLAlchemy model representing a bilateral interbank exposure/claim.

    If lender_bank_id = A and borrower_bank_id = B with amount = 500,
    then Bank A has lent ₹500 Cr to Bank B.
    If Bank B defaults, Bank A suffers a loss of (1 - recovery_rate) * amount.
    """
    __tablename__ = "exposures"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    lender_bank_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("banks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    borrower_bank_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("banks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Exposure amount denominated in INR Crores (₹ Cr)
    amount: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)

    # Expected recovery rate on default (between 0.0000 and 1.0000)
    recovery_rate: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)

    # Creation timestamp
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    lender: Mapped["Bank"] = relationship(
        "Bank",
        foreign_keys=[lender_bank_id],
        back_populates="outgoing_exposures",
    )
    borrower: Mapped["Bank"] = relationship(
        "Bank",
        foreign_keys=[borrower_bank_id],
        back_populates="incoming_exposures",
    )

    __table_args__ = (
        CheckConstraint("amount > 0", name="chk_exposure_amount_positive"),
        CheckConstraint(
            "recovery_rate >= 0 AND recovery_rate <= 1",
            name="chk_exposure_recovery_rate_range",
        ),
        CheckConstraint(
            "lender_bank_id != borrower_bank_id",
            name="chk_exposure_prevent_self_exposure",
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<Exposure(id={self.id}, lender={self.lender_bank_id}, "
            f"borrower={self.borrower_bank_id}, amount={self.amount}, "
            f"recovery_rate={self.recovery_rate})>"
        )
