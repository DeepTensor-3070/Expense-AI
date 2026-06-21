"""
main.py
FastAPI application entrypoint for ExpenseAI.

Run with:
    uvicorn app.main:app --reload
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models
from .database import engine
from .routes import expenses, budgets, recurring, analytics, ml, export, dashboard
from .scheduler.recurring_jobs import start_scheduler, process_recurring_expenses

models.Base.metadata.create_all(bind=engine)

scheduler = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global scheduler
    # Run once on startup to catch anything missed while the app was down
    process_recurring_expenses()
    scheduler = start_scheduler()
    yield
    if scheduler:
        scheduler.shutdown(wait=False)


app = FastAPI(
    title="ExpenseAI",
    description="AI-Powered Expense Tracker with ML-based spending prediction.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(expenses.router)
app.include_router(budgets.router)
app.include_router(recurring.router)
app.include_router(analytics.router)
app.include_router(ml.router)
app.include_router(export.router)
app.include_router(dashboard.router)


@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "service": "ExpenseAI API", "version": "1.0.0"}


@app.get("/health", tags=["Health"])
def health():
    return {"status": "healthy"}
