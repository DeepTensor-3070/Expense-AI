"""
routes/recurring.py
CRUD + pause/resume endpoints for recurring expenses.
"""

from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..database import get_db

router = APIRouter(prefix="/recurring", tags=["Recurring Expenses"])


@router.post("", response_model=schemas.RecurringExpenseOut, status_code=201)
def create_recurring(
    recurring: schemas.RecurringExpenseCreate, db: Session = Depends(get_db)
):
    return crud.create_recurring(db, recurring)


@router.get("", response_model=List[schemas.RecurringExpenseOut])
def list_recurring(active_only: bool = False, db: Session = Depends(get_db)):
    return crud.get_all_recurring(db, active_only=active_only)


@router.get("/upcoming", response_model=List[schemas.RecurringExpenseOut])
def upcoming_recurring(days: int = 7, db: Session = Depends(get_db)):
    return crud.get_upcoming_recurring(db, days=days)


@router.get("/{recurring_id}", response_model=schemas.RecurringExpenseOut)
def get_recurring(recurring_id: int, db: Session = Depends(get_db)):
    db_recurring = crud.get_recurring(db, recurring_id)
    if not db_recurring:
        raise HTTPException(status_code=404, detail="Recurring expense not found")
    return db_recurring


@router.put("/{recurring_id}", response_model=schemas.RecurringExpenseOut)
def update_recurring(
    recurring_id: int,
    recurring: schemas.RecurringExpenseUpdate,
    db: Session = Depends(get_db),
):
    db_recurring = crud.update_recurring(db, recurring_id, recurring)
    if not db_recurring:
        raise HTTPException(status_code=404, detail="Recurring expense not found")
    return db_recurring


@router.put("/{recurring_id}/pause", response_model=schemas.RecurringExpenseOut)
def pause_recurring(recurring_id: int, db: Session = Depends(get_db)):
    db_recurring = crud.set_recurring_active(db, recurring_id, False)
    if not db_recurring:
        raise HTTPException(status_code=404, detail="Recurring expense not found")
    return db_recurring


@router.put("/{recurring_id}/resume", response_model=schemas.RecurringExpenseOut)
def resume_recurring(recurring_id: int, db: Session = Depends(get_db)):
    db_recurring = crud.set_recurring_active(db, recurring_id, True)
    if not db_recurring:
        raise HTTPException(status_code=404, detail="Recurring expense not found")
    return db_recurring


@router.delete("/{recurring_id}", status_code=204)
def delete_recurring(recurring_id: int, db: Session = Depends(get_db)):
    success = crud.delete_recurring(db, recurring_id)
    if not success:
        raise HTTPException(status_code=404, detail="Recurring expense not found")
    return None
