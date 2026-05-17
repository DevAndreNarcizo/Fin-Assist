import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from typing import Optional

from src.ml.models.spending_predictor import SpendingPredictor
from src.ml.models.category_classifier import CategoryClassifier
from src.ml.models.anomaly_detector import AnomalyDetector

from api.config import MODELS_DIR


_spending_predictor: Optional[SpendingPredictor] = None
_category_classifier: Optional[CategoryClassifier] = None
_anomaly_detector: Optional[AnomalyDetector] = None


def _model_path(name: str) -> str:
    return str(MODELS_DIR / f"{name}.pkl")


def get_spending_predictor() -> SpendingPredictor:
    global _spending_predictor
    if _spending_predictor is None:
        _spending_predictor = SpendingPredictor()
        path = _model_path("spending_predictor")
        if Path(path).exists():
            _spending_predictor.load_model(path)
    return _spending_predictor


def get_category_classifier() -> CategoryClassifier:
    global _category_classifier
    if _category_classifier is None:
        _category_classifier = CategoryClassifier()
        path = _model_path("category_classifier")
        if Path(path).exists():
            _category_classifier.load_model(path)
    return _category_classifier


def get_anomaly_detector() -> AnomalyDetector:
    global _anomaly_detector
    if _anomaly_detector is None:
        _anomaly_detector = AnomalyDetector()
        path = _model_path("anomaly_detector")
        if Path(path).exists():
            _anomaly_detector.load_model(path)
    return _anomaly_detector


def train_all_models(transactions: list) -> dict:
    results = {}

    try:
        predictor = SpendingPredictor()
        result = predictor.train(transactions)
        if "error" not in result:
            predictor.save_model(_model_path("spending_predictor"))
        results["spending_predictor"] = result
    except Exception as e:
        results["spending_predictor"] = {"error": str(e)}

    try:
        classifier = CategoryClassifier()
        result = classifier.train(transactions)
        if result.get("success"):
            classifier.save_model(_model_path("category_classifier"))
        results["category_classifier"] = result
    except Exception as e:
        results["category_classifier"] = {"error": str(e)}

    try:
        detector = AnomalyDetector()
        result = detector.train(transactions)
        if result.get("success"):
            detector.save_model(_model_path("anomaly_detector"))
        results["anomaly_detector"] = result
    except Exception as e:
        results["anomaly_detector"] = {"error": str(e)}

    return results


def predict_spending(category: Optional[str] = None, days: int = 30) -> dict:
    predictor = get_spending_predictor()
    if not predictor.is_trained:
        return {"predicted_total": 0.0, "confidence": 0.0, "error": "Model not trained"}
    return predictor.predict_future(category=category, days=days)


def classify_transaction(description: str) -> dict:
    classifier = get_category_classifier()
    if not classifier.is_trained:
        return {"category": "Outros", "confidence": 0.0, "error": "Model not trained"}
    return classifier.predict(description)


def detect_anomalies(transactions: list) -> list:
    detector = get_anomaly_detector()
    if not detector.is_trained:
        return []
    return detector.detect(transactions)


def detect_single_anomaly(transaction: dict) -> dict:
    detector = get_anomaly_detector()
    if not detector.is_trained:
        return {"is_anomaly": False, "anomaly_score": 1.0}
    return detector.detect_single(transaction)
