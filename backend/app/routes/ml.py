"""
routes/ml.py
Endpoints to train the prediction model and retrieve predictions.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import crud, models, schemas
from ..database import get_db
from ..ml import train as ml_train
from ..ml import predict as ml_predict

router = APIRouter(prefix="/ml", tags=["Machine Learning"])


@router.post("/train", response_model=schemas.TrainResponse)
def train(model_type: str = "linear_regression", db: Session = Depends(get_db)):
    if model_type not in ("linear_regression", "random_forest"):
        raise HTTPException(
            status_code=400,
            detail="model_type must be 'linear_regression' or 'random_forest'",
        )
    try:
        result = ml_train.train_model(db, model_type=model_type)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    # Persist model metadata record
    meta = models.ModelMetadata(
        model_type=result["model_type"],
        training_samples=result["training_samples"],
        r2_score=result["r2_score"],
        mae=result["mae"],
        model_path=ml_train.MODEL_PATH,
    )
    db.add(meta)
    db.commit()

    return schemas.TrainResponse(
        status="success",
        model_type=result["model_type"],
        training_samples=result["training_samples"],
        r2_score=result["r2_score"],
        mae=result["mae"],
        message="Model trained and saved successfully.",
    )


@router.get("/predict", response_model=schemas.PredictResponse)
def predict(db: Session = Depends(get_db)):
    result = ml_predict.predict_next_month(db)

    # Determine projected budget status for the upcoming month, if a budget exists
    from datetime import date
    today = date.today()
    next_month = today.month + 1 if today.month < 12 else 1
    next_year = today.year if today.month < 12 else today.year + 1
    budget = crud.get_budget_by_month_year(db, next_month, next_year)

    projected_status = None
    budget_amount = None
    if budget:
        budget_amount = budget.budget_amount
        if result["predicted_next_month"] <= budget.budget_amount:
            projected_status = "Expected to remain within budget."
        else:
            projected_status = "Expected to exceed budget."

    return schemas.PredictResponse(
        predicted_next_month=result["predicted_next_month"],
        confidence_score=result["confidence_score"],
        projected_budget_status=projected_status,
        budget_amount=budget_amount,
    )
