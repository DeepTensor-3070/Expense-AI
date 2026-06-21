"""
scheduler/recurring_jobs.py
Daily APScheduler job that auto-generates expenses from active recurring
expense templates when their next_due_date is today, then advances
next_due_date according to frequency.
"""

from datetime import date, timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy.orm import Session

from ..database import SessionLocal
from .. import models


def _advance_date(current: date, frequency: str) -> date:
    if frequency == "daily":
        return current + timedelta(days=1)
    if frequency == "weekly":
        return current + timedelta(weeks=1)
    if frequency == "monthly":
        return _add_months(current, 1)
    if frequency == "quarterly":
        return _add_months(current, 3)
    if frequency == "yearly":
        return _add_months(current, 12)
    return current + timedelta(days=30)


def _add_months(source: date, months: int) -> date:
    month_index = source.month - 1 + months
    year = source.year + month_index // 12
    month = month_index % 12 + 1
    # clamp day to last valid day of target month
    next_month_first = date(year + (1 if month == 12 else 0), 1 if month == 12 else month + 1, 1)
    last_day_of_month = (next_month_first - timedelta(days=1)).day
    day = min(source.day, last_day_of_month)
    return date(year, month, day)


def process_recurring_expenses() -> int:
    """
    Check all active recurring expenses; for any due today, create the
    corresponding expense record and advance the next_due_date.
    Returns the number of expenses generated.
    """
    db: Session = SessionLocal()
    generated = 0
    try:
        today = date.today()
        due_items = (
            db.query(models.RecurringExpense)
            .filter(
                models.RecurringExpense.active == True,  # noqa: E712
                models.RecurringExpense.auto_generate == True,  # noqa: E712
                models.RecurringExpense.next_due_date <= today,
            )
            .all()
        )
        for item in due_items:
            new_expense = models.Expense(
                title=item.title,
                amount=item.amount,
                category=item.category,
                date=item.next_due_date,
                payment_method="Bank Transfer",
                notes=f"Auto-generated from recurring expense #{item.id}",
            )
            db.add(new_expense)
            item.next_due_date = _advance_date(item.next_due_date, item.frequency)
            generated += 1

        if generated:
            db.commit()
    finally:
        db.close()

    return generated


def start_scheduler() -> BackgroundScheduler:
    """Create and start a background scheduler running the daily job."""
    scheduler = BackgroundScheduler()
    # Runs once every day at 00:05
    scheduler.add_job(
        process_recurring_expenses,
        "cron",
        hour=0,
        minute=5,
        id="process_recurring_expenses",
        replace_existing=True,
    )
    scheduler.start()
    return scheduler
