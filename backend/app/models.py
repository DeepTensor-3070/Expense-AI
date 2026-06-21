"""
models.py
SQLAlchemy ORM models: Expense, Budget, RecurringExpense, ModelMetadata.
"""

from datetime import datetime

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Date,
    DateTime,
    Boolean,
    UniqueConstraint,
)

from .database import Base


class Expense(Base):
    __tablename__ = "expenses"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    amount = Column(Float, nullable=False)
    category = Column(String(100), nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)
    payment_method = Column(String(50), nullable=False)
    notes = Column(String(1000), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Budget(Base):
    __tablename__ = "budgets"
    __table_args__ = (UniqueConstraint("month", "year", name="uq_budget_month_year"),)

    id = Column(Integer, primary_key=True, index=True)
    month = Column(Integer, nullable=False)  # 1-12
    year = Column(Integer, nullable=False)
    budget_amount = Column(Float, nullable=False)
    spent_amount = Column(Float, default=0.0)
    remaining_amount = Column(Float, default=0.0)
    warning_threshold = Column(Float, default=75.0)  # percent
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class RecurringExpense(Base):
    __tablename__ = "recurring_expenses"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    amount = Column(Float, nullable=False)
    category = Column(String(100), nullable=False)
    frequency = Column(String(20), nullable=False)  # daily/weekly/monthly/quarterly/yearly
    next_due_date = Column(Date, nullable=False)
    auto_generate = Column(Boolean, default=True)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class ModelMetadata(Base):
    __tablename__ = "model_metadata"

    id = Column(Integer, primary_key=True, index=True)
    model_type = Column(String(50), nullable=False, default="linear_regression")
    trained_at = Column(DateTime, default=datetime.utcnow)
    training_samples = Column(Integer, default=0)
    r2_score = Column(Float, nullable=True)
    mae = Column(Float, nullable=True)
    confidence_score = Column(Float, nullable=True)
    predicted_next_month = Column(Float, nullable=True)
    model_path = Column(String(255), nullable=True)
