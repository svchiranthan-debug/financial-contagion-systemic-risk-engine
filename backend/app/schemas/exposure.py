from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field, model_validator


class ExposureBase(BaseModel):
    """Base schema for Exposure data validation."""
    lender_bank_id: int = Field(..., gt=0, description="ID of the creditor/lending bank")
    borrower_bank_id: int = Field(..., gt=0, description="ID of the debtor/borrowing bank")
    amount: Decimal = Field(..., gt=Decimal("0"), description="Exposure amount in INR Crores (₹ Cr)")
    recovery_rate: Decimal = Field(
        ...,
        ge=Decimal("0"),
        le=Decimal("1"),
        description="Expected recovery rate in the event of borrower default (0.0 to 1.0)",
    )


class ExposureCreate(ExposureBase):
    """Schema for creating a new bilateral exposure."""

    @model_validator(mode="after")
    def validate_distinct_counterparties(self) -> "ExposureCreate":
        """Prevent self-exposure where lender and borrower are the same institution."""
        if self.lender_bank_id == self.borrower_bank_id:
            raise ValueError("Lender bank and borrower bank cannot be the same institution (self-exposure is invalid)")
        return self


class ExposureResponse(ExposureBase):
    """Schema for exposure responses."""
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
