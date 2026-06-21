"""
ml/predict.py
Loads the trained model and predicts next month's total spending.
"""

import os
from typing import Optional

import joblib
import numpy as np

from .train import MODEL_PATH, build_monthly_features
from sqlalchemy.orm import Session


def model_exists() -> bool:
    return os.path.exists(MODEL_PATH)


def predict_next_month(db: Session) -> dict:
    """
    Predict next month's total spending using the persisted model.

    Falls back to a simple moving-average heuristic with a lower confidence
    score if no trained model is available, so the endpoint always returns
    a usable prediction.
    """
    if model_exists():
        payload = joblib.load(MODEL_PATH)
        model = payload["model"]
        next_month_index = payload["last_month_index"] + 1

        features = np.array(
            [
                [
                    next_month_index,
                    payload["last_transaction_count"],
                    payload["last_average_transaction"],
                    payload["last_highest_transaction"],
                ]
            ]
        )
        prediction = float(model.predict(features)[0])
        prediction = max(prediction, 0.0)

        confidence = _estimate_confidence(payload)

        return {
            "predicted_next_month": round(prediction, 2),
            "confidence_score": confidence,
        }

    # Fallback heuristic: average of last 3 months if model not yet trained
    monthly_df = build_monthly_features(db)
    if monthly_df.empty:
        return {"predicted_next_month": 0.0, "confidence_score": 0.0}

    recent = monthly_df.tail(3)["total_expenses"]
    avg = float(recent.mean())
    return {"predicted_next_month": round(avg, 2), "confidence_score": 0.4}


def _estimate_confidence(payload: dict) -> float:
    """
    Derive a 0-1 confidence score. Uses training sample size as a proxy:
    more historical months -> higher confidence, capped at 0.95.
    """
    samples = payload.get("training_samples", 0)
    base = min(0.5 + samples * 0.07, 0.95)
    return round(base, 2)
