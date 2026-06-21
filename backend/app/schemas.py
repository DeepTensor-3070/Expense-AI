"""
schemas.py
Pydantic models for request/response validation.
"""

from datetime import date, datetime
from typing import Optional, List, Literal

from pydantic import BaseModel, Field, field_validator

PaymentMethod = Literal["Cash", "UPI", "Card", "Bank Transfer"]
Frequency = Literal["daily", "weekly", "monthly", "quarterly", "yearly"]


# ---------------------------------------------------------------------------
# Expense Schemas
# ---------------------------------------------------------------------------
class ExpenseBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    amount: float = Field(..., gt=0, description="Amount must be greater than 0")
    category: str = Field(..., min_length=1, max_length=100)
    date: date
    payment_method: PaymentMethod
    notes: Optional[str] = Field(None, max_length=1000)

    @field_validator("amount")
    @classmethod
    def amount_positive(cls, v):
        if v <= 0:
            raise ValueError("Amount must be greater than 0")
        return v


class ExpenseCreate(ExpenseBase):
    pass


class ExpenseUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    amount: Optional[float] = Field(None, gt=0)
    category: Optional[str] = Field(None, min_length=1, max_length=100)
    date: Optional[date] = None
    payment_method: Optional[PaymentMethod] = None
    notes: Optional[str] = Field(None, max_length=1000)


class ExpenseOut(ExpenseBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Budget Schemas
# ---------------------------------------------------------------------------
class BudgetBase(BaseModel):
    month: int = Field(..., ge=1, le=12)
    year: int = Field(..., ge=2000, le=2100)
    budget_amount: float = Field(..., gt=0)
    warning_threshold: float = Field(75.0, ge=1, le=100)


class BudgetCreate(BudgetBase):
    pass


class BudgetUpdate(BaseModel):
    budget_amount: Optional[float] = Field(None, gt=0)
    warning_threshold: Optional[float] = Field(None, ge=1, le=100)


class BudgetOut(BudgetBase):
    id: int
    spent_amount: float
    remaining_amount: float
    usage_percentage: float = 0.0
    status_color: str = "green"
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Recurring Expense Schemas
# ---------------------------------------------------------------------------
class RecurringExpenseBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    amount: float = Field(..., gt=0)
    category: str = Field(..., min_length=1, max_length=100)
    frequency: Frequency
    next_due_date: date
    auto_generate: bool = True


class RecurringExpenseCreate(RecurringExpenseBase):
    pass


class RecurringExpenseUpdate(BaseModel):
    title: Optional[str] = None
    amount: Optional[float] = Field(None, gt=0)
    category: Optional[str] = None
    frequency: Optional[Frequency] = None
    next_due_date: Optional[date] = None
    auto_generate: Optional[bool] = None
    active: Optional[bool] = None


class RecurringExpenseOut(RecurringExpenseBase):
    id: int
    active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Analytics Schemas
# ---------------------------------------------------------------------------
class CategoryAnalytics(BaseModel):
    category: str
    total: float
    percentage: float
    transaction_count: int


class MonthlyAnalytics(BaseModel):
    month: str  # "YYYY-MM"
    total: float
    transaction_count: int


class PaymentMethodAnalytics(BaseModel):
    payment_method: str
    total: float
    percentage: float
    transaction_count: int


# ---------------------------------------------------------------------------
# ML Schemas
# ---------------------------------------------------------------------------
class TrainResponse(BaseModel):
    model_config = {"protected_namespaces": ()}

    status: str
    model_type: str
    training_samples: int
    r2_score: Optional[float] = None
    mae: Optional[float] = None
    message: str


class PredictResponse(BaseModel):
    predicted_next_month: float
    confidence_score: float
    projected_budget_status: Optional[str] = None
    budget_amount: Optional[float] = None


# ---------------------------------------------------------------------------
# Dashboard Schema
# ---------------------------------------------------------------------------
class DashboardSummary(BaseModel):
    total_expenses: float
    current_month_spending: float
    monthly_budget: Optional[float] = None
    remaining_budget: Optional[float] = None
    budget_usage_percentage: Optional[float] = None
    highest_expense: Optional[ExpenseOut] = None
    total_transactions: int
    upcoming_recurring: List[RecurringExpenseOut] = []
    predicted_next_month: Optional[float] = None
    prediction_confidence: Optional[float] = None
