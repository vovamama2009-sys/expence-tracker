from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import date


class CategoryBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    type: str = Field(..., pattern="^(income|expense)$")
    color: str = Field(default="#6366f1", max_length=20)


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    type: Optional[str] = Field(None, pattern="^(income|expense)$")
    color: Optional[str] = Field(None, max_length=20)


class CategoryOut(CategoryBase):
    id: int

    class Config:
        from_attributes = True


class TransactionBase(BaseModel):
    type: str = Field(..., pattern="^(income|expense)$")
    amount: float = Field(..., gt=0)
    category_id: int
    date: date
    comment: Optional[str] = ""

    @field_validator("amount")
    @classmethod
    def round_amount(cls, v):
        return round(v, 2)


class TransactionCreate(TransactionBase):
    pass


class TransactionUpdate(BaseModel):
    type: Optional[str] = Field(None, pattern="^(income|expense)$")
    amount: Optional[float] = Field(None, gt=0)
    category_id: Optional[int] = None
    date: Optional[date] = None
    comment: Optional[str] = None

    @field_validator("amount")
    @classmethod
    def round_amount(cls, v):
        if v is not None:
            return round(v, 2)
        return v


class TransactionOut(TransactionBase):
    id: int
    category: Optional[CategoryOut] = None

    class Config:
        from_attributes = True


class SettingsOut(BaseModel):
    tax_enabled: bool
    tax_rate: float

    class Config:
        from_attributes = True


class SettingsUpdate(BaseModel):
    tax_enabled: Optional[bool] = None
    tax_rate: Optional[float] = Field(None, ge=0, le=1)


class TaxCalculateOut(BaseModel):
    enabled: bool
    message: Optional[str] = None
    period: Optional[dict] = None
    total_income: Optional[float] = None
    tax_rate: Optional[float] = None
    tax_amount: Optional[float] = None


class CategorySummary(BaseModel):
    name: str
    amount: float


class ReportSummary(BaseModel):
    total_income: float
    total_expense: float
    balance: float
    by_category: List[CategorySummary]
    tax: dict


class HealthOut(BaseModel):
    status: str = "ok"
    message: str = "Expense Tracker API is running"