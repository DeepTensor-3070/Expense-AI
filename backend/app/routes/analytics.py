"""
routes/analytics.py
Category, monthly, and payment-method analytics endpoints.
"""

from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/category", response_model=List[schemas.CategoryAnalytics])
def category_analytics(db: Session = Depends(get_db)):
    rows = (
        db.query(
            models.Expense.category,
            func.sum(models.Expense.amount).label("total"),
            func.count(models.Expense.id).label("count"),
        )
        .group_by(models.Expense.category)
        .all()
    )
    grand_total = sum(r.total for r in rows) or 1.0
    return [
        schemas.CategoryAnalytics(
            category=r.category,
            total=round(r.total, 2),
            percentage=round((r.total / grand_total) * 100, 2),
            transaction_count=r.count,
        )
        for r in rows
    ]


@router.get("/monthly", response_model=List[schemas.MonthlyAnalytics])
def monthly_analytics(db: Session = Depends(get_db)):
    rows = (
        db.query(
            func.strftime("%Y-%m", models.Expense.date).label("month"),
            func.sum(models.Expense.amount).label("total"),
            func.count(models.Expense.id).label("count"),
        )
        .group_by("month")
        .order_by("month")
        .all()
    )
    return [
        schemas.MonthlyAnalytics(
            month=r.month, total=round(r.total, 2), transaction_count=r.count
        )
        for r in rows
    ]


@router.get("/payment-method", response_model=List[schemas.PaymentMethodAnalytics])
def payment_method_analytics(db: Session = Depends(get_db)):
    rows = (
        db.query(
            models.Expense.payment_method,
            func.sum(models.Expense.amount).label("total"),
            func.count(models.Expense.id).label("count"),
        )
        .group_by(models.Expense.payment_method)
        .all()
    )
    grand_total = sum(r.total for r in rows) or 1.0
    return [
        schemas.PaymentMethodAnalytics(
            payment_method=r.payment_method,
            total=round(r.total, 2),
            percentage=round((r.total / grand_total) * 100, 2),
            transaction_count=r.count,
        )
        for r in rows
    ]
