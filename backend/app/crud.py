"""
crud.py
Database CRUD helper functions used by route handlers.
"""

from datetime import date, timedelta
from typing import Optional, List

from sqlalchemy import extract, func
from sqlalchemy.orm import Session

from . import models, schemas


# ---------------------------------------------------------------------------
# Expense CRUD
# ---------------------------------------------------------------------------
def create_expense(db: Session, expense: schemas.ExpenseCreate) -> models.Expense:
    db_expense = models.Expense(**expense.model_dump())
    db.add(db_expense)
    db.commit()
    db.refresh(db_expense)
    _sync_budget_for_date(db, db_expense.date)
    return db_expense


def get_expense(db: Session, expense_id: int) -> Optional[models.Expense]:
    return db.query(models.Expense).filter(models.Expense.id == expense_id).first()


def get_expenses(
    db: Session,
    category: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    min_amount: Optional[float] = None,
    max_amount: Optional[float] = None,
    payment_method: Optional[str] = None,
    search: Optional[str] = None,
    sort_by: str = "date",
    sort_order: str = "desc",
    skip: int = 0,
    limit: int = 1000,
) -> List[models.Expense]:
    query = db.query(models.Expense)

    if category:
        query = query.filter(models.Expense.category == category)
    if start_date:
        query = query.filter(models.Expense.date >= start_date)
    if end_date:
        query = query.filter(models.Expense.date <= end_date)
    if min_amount is not None:
        query = query.filter(models.Expense.amount >= min_amount)
    if max_amount is not None:
        query = query.filter(models.Expense.amount <= max_amount)
    if payment_method:
        query = query.filter(models.Expense.payment_method == payment_method)
    if search:
        like = f"%{search}%"
        query = query.filter(
            (models.Expense.title.ilike(like)) | (models.Expense.notes.ilike(like))
        )

    sort_column = {
        "amount": models.Expense.amount,
        "date": models.Expense.date,
        "category": models.Expense.category,
    }.get(sort_by, models.Expense.date)

    if sort_order == "asc":
        query = query.order_by(sort_column.asc())
    else:
        query = query.order_by(sort_column.desc())

    return query.offset(skip).limit(limit).all()


def update_expense(
    db: Session, expense_id: int, expense_update: schemas.ExpenseUpdate
) -> Optional[models.Expense]:
    db_expense = get_expense(db, expense_id)
    if not db_expense:
        return None
    old_date = db_expense.date
    update_data = expense_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_expense, key, value)
    db.commit()
    db.refresh(db_expense)
    _sync_budget_for_date(db, old_date)
    _sync_budget_for_date(db, db_expense.date)
    return db_expense


def delete_expense(db: Session, expense_id: int) -> bool:
    db_expense = get_expense(db, expense_id)
    if not db_expense:
        return False
    expense_date = db_expense.date
    db.delete(db_expense)
    db.commit()
    _sync_budget_for_date(db, expense_date)
    return True


# ---------------------------------------------------------------------------
# Budget CRUD
# ---------------------------------------------------------------------------
def _calc_spent_amount(db: Session, month: int, year: int) -> float:
    total = (
        db.query(func.coalesce(func.sum(models.Expense.amount), 0.0))
        .filter(
            extract("month", models.Expense.date) == month,
            extract("year", models.Expense.date) == year,
        )
        .scalar()
    )
    return float(total or 0.0)


def _sync_budget_for_date(db: Session, expense_date: date) -> None:
    """Recalculate spent/remaining amount for the budget matching an expense's month/year."""
    budget = (
        db.query(models.Budget)
        .filter(
            models.Budget.month == expense_date.month,
            models.Budget.year == expense_date.year,
        )
        .first()
    )
    if budget:
        budget.spent_amount = _calc_spent_amount(db, budget.month, budget.year)
        budget.remaining_amount = budget.budget_amount - budget.spent_amount
        db.commit()


def create_budget(db: Session, budget: schemas.BudgetCreate) -> models.Budget:
    spent = _calc_spent_amount(db, budget.month, budget.year)
    db_budget = models.Budget(
        **budget.model_dump(),
        spent_amount=spent,
        remaining_amount=budget.budget_amount - spent,
    )
    db.add(db_budget)
    db.commit()
    db.refresh(db_budget)
    return db_budget


def get_budget(db: Session, budget_id: int) -> Optional[models.Budget]:
    return db.query(models.Budget).filter(models.Budget.id == budget_id).first()


def get_budget_by_month_year(db: Session, month: int, year: int) -> Optional[models.Budget]:
    return (
        db.query(models.Budget)
        .filter(models.Budget.month == month, models.Budget.year == year)
        .first()
    )


def get_budgets(db: Session, skip: int = 0, limit: int = 1000) -> List[models.Budget]:
    return (
        db.query(models.Budget)
        .order_by(models.Budget.year.desc(), models.Budget.month.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def update_budget(
    db: Session, budget_id: int, budget_update: schemas.BudgetUpdate
) -> Optional[models.Budget]:
    db_budget = get_budget(db, budget_id)
    if not db_budget:
        return None
    update_data = budget_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_budget, key, value)
    db_budget.remaining_amount = db_budget.budget_amount - db_budget.spent_amount
    db.commit()
    db.refresh(db_budget)
    return db_budget


def delete_budget(db: Session, budget_id: int) -> bool:
    db_budget = get_budget(db, budget_id)
    if not db_budget:
        return False
    db.delete(db_budget)
    db.commit()
    return True


def budget_usage_percentage(budget: models.Budget) -> float:
    if not budget.budget_amount:
        return 0.0
    return round((budget.spent_amount / budget.budget_amount) * 100, 2)


def budget_status_color(usage_percentage: float) -> str:
    if usage_percentage < 50:
        return "green"
    elif usage_percentage < 75:
        return "yellow"
    elif usage_percentage < 90:
        return "orange"
    else:
        return "red"


# ---------------------------------------------------------------------------
# Recurring Expense CRUD
# ---------------------------------------------------------------------------
def create_recurring(
    db: Session, recurring: schemas.RecurringExpenseCreate
) -> models.RecurringExpense:
    db_recurring = models.RecurringExpense(**recurring.model_dump())
    db.add(db_recurring)
    db.commit()
    db.refresh(db_recurring)
    return db_recurring


def get_recurring(db: Session, recurring_id: int) -> Optional[models.RecurringExpense]:
    return (
        db.query(models.RecurringExpense)
        .filter(models.RecurringExpense.id == recurring_id)
        .first()
    )


def get_all_recurring(
    db: Session, active_only: bool = False, skip: int = 0, limit: int = 1000
) -> List[models.RecurringExpense]:
    query = db.query(models.RecurringExpense)
    if active_only:
        query = query.filter(models.RecurringExpense.active == True)  # noqa: E712
    return (
        query.order_by(models.RecurringExpense.next_due_date.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_upcoming_recurring(db: Session, days: int = 7) -> List[models.RecurringExpense]:
    today = date.today()
    end = today + timedelta(days=days)
    return (
        db.query(models.RecurringExpense)
        .filter(
            models.RecurringExpense.active == True,  # noqa: E712
            models.RecurringExpense.next_due_date >= today,
            models.RecurringExpense.next_due_date <= end,
        )
        .order_by(models.RecurringExpense.next_due_date.asc())
        .all()
    )


def update_recurring(
    db: Session, recurring_id: int, recurring_update: schemas.RecurringExpenseUpdate
) -> Optional[models.RecurringExpense]:
    db_recurring = get_recurring(db, recurring_id)
    if not db_recurring:
        return None
    update_data = recurring_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_recurring, key, value)
    db.commit()
    db.refresh(db_recurring)
    return db_recurring


def delete_recurring(db: Session, recurring_id: int) -> bool:
    db_recurring = get_recurring(db, recurring_id)
    if not db_recurring:
        return False
    db.delete(db_recurring)
    db.commit()
    return True


def set_recurring_active(db: Session, recurring_id: int, active: bool) -> Optional[models.RecurringExpense]:
    db_recurring = get_recurring(db, recurring_id)
    if not db_recurring:
        return None
    db_recurring.active = active
    db.commit()
    db.refresh(db_recurring)
    return db_recurring
