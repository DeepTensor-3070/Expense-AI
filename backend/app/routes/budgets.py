"""
routes/budgets.py
CRUD endpoints for monthly budgets, including usage % and alert/status color.
"""

from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..database import get_db

router = APIRouter(prefix="/budgets", tags=["Budgets"])


def _to_out(budget) -> schemas.BudgetOut:
    usage = crud.budget_usage_percentage(budget)
    color = crud.budget_status_color(usage)
    out = schemas.BudgetOut.model_validate(budget)
    out.usage_percentage = usage
    out.status_color = color
    return out


@router.post("", response_model=schemas.BudgetOut, status_code=201)
def create_budget(budget: schemas.BudgetCreate, db: Session = Depends(get_db)):
    existing = crud.get_budget_by_month_year(db, budget.month, budget.year)
    if existing:
        raise HTTPException(
            status_code=400, detail="Budget for this month/year already exists"
        )
    db_budget = crud.create_budget(db, budget)
    return _to_out(db_budget)


@router.get("", response_model=List[schemas.BudgetOut])
def list_budgets(db: Session = Depends(get_db)):
    budgets = crud.get_budgets(db)
    return [_to_out(b) for b in budgets]


@router.get("/{budget_id}", response_model=schemas.BudgetOut)
def get_budget(budget_id: int, db: Session = Depends(get_db)):
    db_budget = crud.get_budget(db, budget_id)
    if not db_budget:
        raise HTTPException(status_code=404, detail="Budget not found")
    return _to_out(db_budget)


@router.put("/{budget_id}", response_model=schemas.BudgetOut)
def update_budget(
    budget_id: int, budget: schemas.BudgetUpdate, db: Session = Depends(get_db)
):
    db_budget = crud.update_budget(db, budget_id, budget)
    if not db_budget:
        raise HTTPException(status_code=404, detail="Budget not found")
    return _to_out(db_budget)


@router.delete("/{budget_id}", status_code=204)
def delete_budget(budget_id: int, db: Session = Depends(get_db)):
    success = crud.delete_budget(db, budget_id)
    if not success:
        raise HTTPException(status_code=404, detail="Budget not found")
    return None
