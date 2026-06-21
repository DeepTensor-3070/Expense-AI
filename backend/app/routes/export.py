"""
routes/export.py
CSV / JSON export of all expenses.
"""

import csv
import io
import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from .. import crud
from ..database import get_db

router = APIRouter(prefix="/export", tags=["Export"])


@router.get("/csv")
def export_csv(db: Session = Depends(get_db)):
    expenses = crud.get_expenses(db, limit=100000)
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        ["id", "title", "amount", "category", "date", "payment_method", "notes", "created_at"]
    )
    for e in expenses:
        writer.writerow(
            [e.id, e.title, e.amount, e.category, e.date, e.payment_method, e.notes or "", e.created_at]
        )
    buffer.seek(0)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=expenses_export.csv"},
    )


@router.get("/json")
def export_json(db: Session = Depends(get_db)):
    expenses = crud.get_expenses(db, limit=100000)
    data = [
        {
            "id": e.id,
            "title": e.title,
            "amount": e.amount,
            "category": e.category,
            "date": str(e.date),
            "payment_method": e.payment_method,
            "notes": e.notes,
            "created_at": str(e.created_at),
        }
        for e in expenses
    ]
    buffer = io.StringIO(json.dumps(data, indent=2))
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=expenses_export.json"},
    )
