from src.config.supabase_client import get_supabase_client
from src.utils.logger import get_controller_logger
from src.utils.cache import app_cache, cached_operation
from typing import Dict, List

class OptimizedDashboardController:
    """Controlador otimizado usando views e funções do Supabase"""
    
    def __init__(self, user):
        self.user = user
        self.supabase = get_supabase_client()
        self.logger = get_controller_logger()
    
    @cached_operation("dashboard_data", ttl=300)
    def get_dashboard_data(self) -> Dict:
        """Obtém dados do dashboard usando view otimizada"""
        try:
            # Usa view otimizada
            response = self.supabase.table("user_dashboard")\
                .select("*")\
                .eq("user_id", self.user.id)\
                .single()\
                .execute()
            
            if response.data:
                return {
                    "total_income": float(response.data.get("total_income", 0)),
                    "total_expenses": float(response.data.get("total_expenses", 0)),
                    "total_investments": float(response.data.get("total_investments", 0)),
                    "balance": float(response.data.get("total_income", 0)) - float(response.data.get("total_expenses", 0)),
                    "total_transactions": response.data.get("total_transactions", 0),
                    "last_transaction": response.data.get("last_transaction_date")
                }
            
            return self._get_fallback_data()
            
        except Exception as e:
            self.logger.error(f"Erro dashboard otimizado: {e}")
            return self._get_fallback_data()
    
    def get_balance_optimized(self) -> float:
        """Calcula saldo usando função PostgreSQL"""
        try:
            # Usa função otimizada do banco
            response = self.supabase.rpc("get_user_balance", {
                "user_uuid": self.user.id
            }).execute()
            
            return float(response.data or 0)
            
        except Exception as e:
            self.logger.error(f"Erro saldo otimizado: {e}")
            return 0.0
    
    @cached_operation("category_summary", ttl=600)
    def get_category_summary(self) -> List[Dict]:
        """Obtém resumo por categoria otimizado"""
        try:
            # Query otimizada com agregação no banco
            response = self.supabase.table("transactions")\
                .select("category, type, amount")\
                .eq("user_id", self.user.id)\
                .execute()
            
            # Processa no Python (pode ser movido para view se necessário)
            summary = {}
            for row in response.data:
                key = f"{row['category']}_{row['type']}"
                if key not in summary:
                    summary[key] = {
                        "category": row["category"],
                        "type": row["type"],
                        "total": 0,
                        "count": 0
                    }
                summary[key]["total"] += float(row["amount"])
                summary[key]["count"] += 1
            
            return list(summary.values())
            
        except Exception as e:
            self.logger.error(f"Erro resumo categorias: {e}")
            return []
    
    def _get_fallback_data(self) -> Dict:
        """Dados padrão em caso de erro"""
        return {
            "total_income": 0.0,
            "total_expenses": 0.0,
            "total_investments": 0.0,
            "balance": 0.0,
            "total_transactions": 0,
            "last_transaction": None
        }