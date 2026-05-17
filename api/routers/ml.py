from fastapi import APIRouter, Depends, HTTPException
from api.models.schemas import (
    SpendingPredictionRequest, SpendingPredictionResponse,
    CategoryPredictionRequest, CategoryPredictionResponse,
    AnomalyCheckRequest, AnomalyCheckResponse, AnomalyResponse,
    TrainRequest, MLStatusResponse,
)
from api.services.auth_service import get_current_user
from api.services.supabase_client import get_supabase
from api.services.transaction_service import get_user_transactions
from api.services.ml_service import (
    train_all_models, predict_spending, classify_transaction,
    detect_anomalies, detect_single_anomaly,
    get_spending_predictor, get_category_classifier, get_anomaly_detector,
)

router = APIRouter(prefix="/ml", tags=["ml"])


@router.get("/status", response_model=MLStatusResponse)
async def ml_status():
    sp = get_spending_predictor()
    cc = get_category_classifier()
    ad = get_anomaly_detector()

    return MLStatusResponse(
        spending_predictor={"trained": sp.is_trained},
        category_classifier={"trained": cc.is_trained},
        anomaly_detector={"trained": ad.is_trained},
    )


@router.post("/train")
async def train_models(
    request: TrainRequest,
    user: dict = Depends(get_current_user),
):
    supabase = get_supabase()
    transactions = get_user_transactions(supabase, request.user_id, limit=2000)

    if len(transactions) < 20:
        raise HTTPException(status_code=400, detail="Need at least 20 transactions to train models")

    results = train_all_models(transactions)
    return {"status": "completed", "models": results}


@router.post("/predict/spending", response_model=SpendingPredictionResponse)
async def predict_spending_endpoint(
    request: SpendingPredictionRequest,
    user: dict = Depends(get_current_user),
):
    result = predict_spending(category=request.category, days=request.days)

    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])

    return SpendingPredictionResponse(
        predicted_total=result["predicted_total"],
        confidence=result["confidence"],
        days=request.days,
        category=request.category,
    )


@router.post("/predict/category", response_model=CategoryPredictionResponse)
async def predict_category(
    request: CategoryPredictionRequest,
    user: dict = Depends(get_current_user),
):
    result = classify_transaction(request.description)

    return CategoryPredictionResponse(
        category=result["category"],
        confidence=result["confidence"],
    )


@router.post("/detect/anomalies", response_model=list[AnomalyResponse])
async def detect_anomalies_endpoint(
    user: dict = Depends(get_current_user),
):
    supabase = get_supabase()
    transactions = get_user_transactions(supabase, user["id"], limit=500)

    anomalies = detect_anomalies(transactions)

    return [
        AnomalyResponse(
            id=a.get("id"),
            date=a.get("date", ""),
            type=a.get("type", ""),
            category=a.get("category", ""),
            amount=a.get("amount", 0.0),
            description=a.get("description", ""),
            anomaly_score=a.get("anomaly_score", 0.0),
        )
        for a in anomalies
    ]


@router.post("/detect/single", response_model=AnomalyCheckResponse)
async def check_single_anomaly(
    request: AnomalyCheckRequest,
    user: dict = Depends(get_current_user),
):
    result = detect_single_anomaly(request.model_dump())

    return AnomalyCheckResponse(
        is_anomaly=result["is_anomaly"],
        anomaly_score=result["anomaly_score"],
    )
