from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime
from enum import Enum


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class SignUpRequest(BaseModel):
    email: EmailStr
    password: str
    name: str


class AuthResponse(BaseModel):
    access_token: str
    refresh_token: str
    user_id: str
    name: str


class TransactionType(str, Enum):
    income = "income"
    expense = "expense"
    investment = "investment"


class TransactionCreate(BaseModel):
    type: TransactionType
    amount: float
    description: str
    category: str = "Outros"
    date: str


class TransactionResponse(BaseModel):
    id: str
    type: TransactionType
    amount: float
    description: str
    category: str
    date: str
    created_at: str


class TransactionListResponse(BaseModel):
    transactions: List[TransactionResponse]
    total: int
    income_total: float
    expense_total: float
    balance: float


class SpendingPredictionRequest(BaseModel):
    days: int = 30
    category: Optional[str] = None


class SpendingPredictionResponse(BaseModel):
    predicted_total: float
    confidence: float
    days: int
    category: Optional[str] = None


class CategoryPredictionRequest(BaseModel):
    description: str


class CategoryPredictionResponse(BaseModel):
    category: str
    confidence: float


class AnomalyCheckRequest(BaseModel):
    type: str
    amount: float
    description: str
    category: str
    date: str


class AnomalyCheckResponse(BaseModel):
    is_anomaly: bool
    anomaly_score: float


class AnomalyResponse(BaseModel):
    id: Optional[str]
    date: str
    type: str
    category: str
    amount: float
    description: str
    anomaly_score: float


class MLStatusResponse(BaseModel):
    spending_predictor: dict
    category_classifier: dict
    anomaly_detector: dict


class TrainRequest(BaseModel):
    user_id: str


class DashboardSummaryResponse(BaseModel):
    total_income: float
    total_expense: float
    balance: float
    transaction_count: int
    top_categories: List[dict]
    monthly_trend: List[dict]


class GoalCreate(BaseModel):
    title: str
    target_amount: float
    current_amount: float = 0.0
    deadline: Optional[str] = None
    category: Optional[str] = None


class GoalResponse(BaseModel):
    id: str
    title: str
    target_amount: float
    current_amount: float
    progress: float
    status: str
    deadline: Optional[str] = None
    created_at: str


class BudgetCreate(BaseModel):
    category: str
    amount: float
    month: str


class BudgetResponse(BaseModel):
    id: str
    category: str
    amount: float
    spent: float
    remaining: float
    percentage: float
    month: str
