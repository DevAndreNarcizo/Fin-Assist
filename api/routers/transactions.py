from fastapi import APIRouter, Depends, HTTPException
from api.models.schemas import (
    TransactionCreate, TransactionResponse, TransactionListResponse,
    DashboardSummaryResponse,
)
from api.services.auth_service import get_current_user
from api.services.supabase_client import get_supabase
from api.services.transaction_service import (
    get_user_transactions, get_transaction_summary, create_transaction, delete_transaction,
)

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.get("", response_model=TransactionListResponse)
async def list_transactions(
    limit: int = 100,
    user: dict = Depends(get_current_user),
):
    supabase = get_supabase()
    transactions = get_user_transactions(supabase, user["id"], limit=limit)

    income_total = sum(t["amount"] for t in transactions if t["type"] == "income")
    expense_total = sum(t["amount"] for t in transactions if t["type"] == "expense")

    return TransactionListResponse(
        transactions=[TransactionResponse(
            id=t["id"],
            type=t["type"],
            amount=t["amount"],
            description=t["description"],
            category=t.get("category", "Outros"),
            date=t.get("date", ""),
            created_at=t.get("created_at", ""),
        ) for t in transactions],
        total=len(transactions),
        income_total=income_total,
        expense_total=expense_total,
        balance=income_total - expense_total,
    )


@router.post("", response_model=TransactionResponse)
async def add_transaction(
    transaction: TransactionCreate,
    user: dict = Depends(get_current_user),
):
    supabase = get_supabase()
    result = create_transaction(supabase, user["id"], transaction.model_dump())

    return TransactionResponse(
        id=result["id"],
        type=result["type"],
        amount=result["amount"],
        description=result["description"],
        category=result.get("category", "Outros"),
        date=result.get("date", ""),
        created_at=result.get("created_at", ""),
    )


@router.delete("/{transaction_id}")
async def remove_transaction(
    transaction_id: str,
    user: dict = Depends(get_current_user),
):
    supabase = get_supabase()
    success = delete_transaction(supabase, user["id"], transaction_id)
    if not success:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return {"deleted": True}


@router.get("/dashboard", response_model=DashboardSummaryResponse)
async def dashboard(user: dict = Depends(get_current_user)):
    supabase = get_supabase()
    summary = get_transaction_summary(supabase, user["id"])
    transactions = get_user_transactions(supabase, user["id"], limit=1000)

    monthly = {}
    for t in transactions:
        if t.get("date"):
            month = t["date"][:7]
            if month not in monthly:
                monthly[month] = {"income": 0.0, "expense": 0.0}
            if t["type"] == "income":
                monthly[month]["income"] += t["amount"]
            else:
                monthly[month]["expense"] += t["amount"]

    monthly_trend = [
        {"month": m, "income": v["income"], "expense": v["expense"]}
        for m, v in sorted(monthly.items())
    ]

    return DashboardSummaryResponse(
        total_income=summary["total_income"],
        total_expense=summary["total_expense"],
        balance=summary["balance"],
        transaction_count=summary["transaction_count"],
        top_categories=summary["top_categories"],
        monthly_trend=monthly_trend,
    )
