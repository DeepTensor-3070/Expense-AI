"""
ml/train.py
Training pipeline for the expense-prediction model.

Aggregates historical expenses into monthly features, trains a regression
model (Linear Regression by default, Random Forest as an advanced option),
and persists the trained model to model.pkl using joblib.
"""

import os
from datetime import datetime
from typing import Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sqlalchemy.orm import Session

from .. import models

MODEL_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(MODEL_DIR, "model.pkl")


def build_monthly_features(db: Session) -> pd.DataFrame:
    """
    Extract monthly aggregates from the expenses table.

    Returns a DataFrame with columns:
    month, total_expenses, transaction_count, average_transaction, highest_transaction
    sorted chronologically, plus a `month_index` integer column for regression.
    """
    expenses = db.query(models.Expense).all()
    if not expenses:
        return pd.DataFrame(
            columns=[
                "month",
                "total_expenses",
                "transaction_count",
                "average_transaction",
                "highest_transaction",
            ]
        )

    df = pd.DataFrame(
        [{"date": e.date, "amount": e.amount} for e in expenses]
    )
    df["date"] = pd.to_datetime(df["date"])
    df["month"] = df["date"].dt.to_period("M").astype(str)

    grouped = (
        df.groupby("month")["amount"]
        .agg(
            total_expenses="sum",
            transaction_count="count",
            average_transaction="mean",
            highest_transaction="max",
        )
        .reset_index()
        .sort_values("month")
    )
    return grouped


def _select_model(model_type: str):
    if model_type == "random_forest":
        return RandomForestRegressor(n_estimators=200, random_state=42)
    return LinearRegression()


def train_model(db: Session, model_type: str = "linear_regression") -> dict:
    """
    Train the prediction model on monthly aggregated expense history.

    Requires at least 2 months of data to train a regression model.
    Returns a dict summarizing the trained model's performance.
    """
    monthly_df = build_monthly_features(db)

    if len(monthly_df) < 2:
        raise ValueError(
            "Not enough historical data to train a model. "
            "At least 2 months of expenses are required."
        )

    monthly_df = monthly_df.reset_index(drop=True)
    monthly_df["month_index"] = np.arange(len(monthly_df))

    feature_cols = [
        "month_index",
        "transaction_count",
        "average_transaction",
        "highest_transaction",
    ]
    X = monthly_df[feature_cols].values
    y = monthly_df["total_expenses"].values

    model = _select_model(model_type)

    r2 = None
    mae = None

    if len(monthly_df) >= 4:
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.25, random_state=42
        )
        model.fit(X_train, y_train)
        preds = model.predict(X_test)
        r2 = float(r2_score(y_test, preds)) if len(y_test) > 1 else None
        mae = float(mean_absolute_error(y_test, preds))
        # Refit on full dataset for best final model
        model.fit(X, y)
    else:
        # Too little data to hold out a test set meaningfully; fit on all data
        model.fit(X, y)
        preds = model.predict(X)
        mae = float(mean_absolute_error(y, preds))

    joblib.dump(
        {
            "model": model,
            "model_type": model_type,
            "feature_cols": feature_cols,
            "last_month_index": int(monthly_df["month_index"].iloc[-1]),
            "last_transaction_count": float(monthly_df["transaction_count"].iloc[-1]),
            "last_average_transaction": float(monthly_df["average_transaction"].iloc[-1]),
            "last_highest_transaction": float(monthly_df["highest_transaction"].iloc[-1]),
            "trained_at": datetime.utcnow().isoformat(),
            "training_samples": len(monthly_df),
        },
        MODEL_PATH,
    )

    return {
        "model_type": model_type,
        "training_samples": int(len(monthly_df)),
        "r2_score": r2,
        "mae": mae,
    }
