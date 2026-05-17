import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from supabase import Client

from api.config import MODELS_DIR


def get_user_transactions(supabase: Client, user_id: str, limit: int = 100) -> list:
    response = (
        supabase.table("transactions")
        .select("*")
        .eq("user_id", user_id)
        .order("date", desc=True)
        .limit(limit)
        .execute()
    )
    return response.data or []


def get_transaction_summary(supabase: Client, user_id: str) -> dict:
    transactions = get_user_transactions(supabase, user_id, limit=1000)

    income_total = sum(t["amount"] for t in transactions if t["type"] == "income")
    expense_total = sum(t["amount"] for t in transactions if t["type"] == "expense")

    category_totals = {}
    for t in transactions:
        if t["type"] == "expense":
            category = t.get("category", "Outros")
            category_totals[category] = category_totals.get(category, 0) + t["amount"]

    top_categories = sorted(
        [{"name": k, "total": round(v, 2)} for k, v in category_totals.items()],
        key=lambda x: x["total"],
        reverse=True,
    )[:5]

    return {
        "total_income": round(income_total, 2),
        "total_expense": round(expense_total, 2),
        "balance": round(income_total - expense_total, 2),
        "transaction_count": len(transactions),
        "top_categories": top_categories,
    }


def create_transaction(supabase: Client, user_id: str, transaction: dict) -> dict:
    data = {
        "user_id": user_id,
        "type": transaction["type"],
        "amount": float(transaction["amount"]),
        "description": transaction["description"],
        "category": transaction.get("category", "Outros"),
        "date": transaction["date"],
    }
    response = supabase.table("transactions").insert(data).execute()
    return response.data[0] if response.data else {}


def delete_transaction(supabase: Client, user_id: str, transaction_id: str) -> bool:
    response = supabase.table("transactions").delete().eq("id", transaction_id).eq("user_id", user_id).execute()
    return bool(response.data)
