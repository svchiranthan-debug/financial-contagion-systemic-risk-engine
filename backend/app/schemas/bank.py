from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field

from app.models.bank import BankStatus


class BankBase(BaseModel):
    """Base schema for Bank data validation."""
    name: str = Field(..., min_length=1, max_length=255, description="Unique bank name")
    capital: Decimal = Field(..., ge=Decimal("0"), description="Capital in INR Crores (₹ Cr)")
    total_assets: Decimal = Field(..., ge=Decimal("0"), description="Total assets in INR Crores (₹ Cr)")
    total_liabilities: Decimal = Field(..., ge=Decimal("0"), description="Total liabilities in INR Crores (₹ Cr)")
    cash: Decimal = Field(..., ge=Decimal("0"), description="Liquid cash reserves in INR Crores (₹ Cr)")
    risk_weighted_assets: Decimal = Field(..., ge=Decimal("0"), description="Risk-weighted assets in INR Crores (₹ Cr)")
    status: BankStatus = Field(default=BankStatus.ACTIVE, description="Bank operating status")


class BankCreate(BankBase):
    """Schema for bank creation requests."""
    pass


class BankResponse(BankBase):
    """Schema for bank responses."""
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
