"""
routes/dashboard.py
Aggregated dashboard summary endpoint combining expenses, budget,
recurring expenses, and ML prediction into a single response.
"""

from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import crud, models, schemas
from ..database import get_db
from ..ml import predict as ml_predict

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=schemas.DashboardSummary)
def dashboard_summary(db: Session = Depends(get_db)):
    today = date.today()

    total_expenses = (
        db.query(func.coalesce(func.sum(models.Expense.amount), 0.0)).scalar() or 0.0
    )
    total_transactions = db.query(func.count(models.Expense.id)).scalar() or 0

    current_month_total = (
        db.query(func.coalesce(func.sum(models.Expense.amount), 0.0))
        .filter(
            func.strftime("%Y-%m", models.Expense.date)
            == today.strftime("%Y-%m")
        )
        .scalar()
        or 0.0
    )

    budget = crud.get_budget_by_month_year(db, today.month, today.year)
    remaining_budget = None
    budget_usage = None
    monthly_budget = None
    if budget:
        monthly_budget = budget.budget_amount
        remaining_budget = budget.budget_amount - current_month_total
        budget_usage = crud.budget_usage_percentage(budget)

    highest_expense = (
        db.query(models.Expense).order_by(models.Expense.amount.desc()).first()
    )

    upcoming = crud.get_upcoming_recurring(db, days=7)

    prediction = ml_predict.predict_next_month(db)

    return schemas.DashboardSummary(
        total_expenses=round(total_expenses, 2),
        current_month_spending=round(current_month_total, 2),
        monthly_budget=monthly_budget,
        remaining_budget=round(remaining_budget, 2) if remaining_budget is not None else None,
        budget_usage_percentage=budget_usage,
        highest_expense=highest_expense,
        total_transactions=total_transactions,
        upcoming_recurring=upcoming,
        predicted_next_month=prediction["predicted_next_month"],
        prediction_confidence=prediction["confidence_score"],
    )
