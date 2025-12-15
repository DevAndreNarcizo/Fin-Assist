from src.config.supabase_client import get_supabase_client
from src.utils.logger import get_controller_logger
from src.controllers.ml_controller import MLController
from datetime import datetime
from typing import Optional, List, Dict

class TransactionController:
    def __init__(self, user):
        # O user agora vem do Supabase Auth (session), mas por compatibilidade mantemos objeto similar
        self.user = user 
        self.supabase = get_supabase_client()
        self.logger = get_controller_logger()
        # Inicializa ML Controller
        try:
            self.ml_controller = MLController(user.id)
        except Exception:
            self.ml_controller = None
            self.logger.warning("ML Controller não pode ser inicializado")

    def add_transaction(self, type: str, category: str, amount: float, description: str = None, date: str = None, subcategory: str = None) -> bool:
        """Adiciona nova transação no Supabase"""
        try:
            # Validações básicas
            if type not in ['income', 'expense', 'investment']:
                self.logger.error(f"Tipo inválido: {type}")
                return False
            
            if amount <= 0:
                self.logger.error(f"Valor inválido: {amount}")
                return False

            # Prepara dados
            data = {
                "user_id": self.user.id, # Em produção com RLS, o user_id pode ser omitido se usar auth.uid() no default, mas explícito é mais seguro para migração
                "type": type,
                "category": category,
                "subcategory": subcategory,
                "amount": float(amount),
                "description": description,
                "date": date or datetime.now().isoformat()
            }
            
            # TODO: Integração ML (Anomalia)
            # if self.ml_controller:
            #     check = self.ml_controller.check_anomaly(data)
            #     if check['is_anomaly']:
            #         data['is_anomaly'] = True
            
            # Insere no Supabase
            self.supabase.table("transactions").insert(data).execute()
            
            self.logger.info(f"Transação adicionada: {type} - {amount}")
            return True
            
        except Exception as e:
            self.logger.error(f"Erro ao adicionar: {e}", exc_info=True)
            return False

    def get_transactions(self, start_date=None, end_date=None, type=None) -> List[Dict]:
        """Busca transações com filtros"""
        try:
            query = self.supabase.table("transactions").select("*").eq("user_id", self.user.id)
            
            if start_date:
                query = query.gte("date", start_date)
            if end_date:
                query = query.lte("date", end_date)
            if type:
                query = query.eq("type", type)
                
            response = query.order("date", desc=True).execute()
            return response.data
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar: {e}", exc_info=True)
            return []

    def get_balance(self) -> float:
        """Calcula saldo (Income - Expense)"""
        try:
            # Opção 1: Calcular no banco (RPC ou View) - Mais eficiente
            # Opção 2: Trazer tudo e somar (simples para MVP)
            # Vamos usar uma query mais otimizada selecionando apenas type e amount
            
            response = self.supabase.table("transactions")\
                .select("type, amount")\
                .eq("user_id", self.user.id)\
                .execute()
                
            income = sum(t['amount'] for t in response.data if t['type'] == 'income')
            expense = sum(t['amount'] for t in response.data if t['type'] == 'expense')
            
            return income - expense
            
        except Exception as e:
            self.logger.error(f"Erro saldo: {e}", exc_info=True)
            return 0.0
            
    def delete_transaction(self, trans_id: str) -> bool:
        try:
            self.supabase.table("transactions").delete()\
                .eq("id", trans_id)\
                .eq("user_id", self.user.id)\
                .execute()
            return True
        except Exception as e:
            self.logger.error(f"Erro deletar: {e}")
            return False

    def update_transaction(self, trans_id, type, category, subcategory, amount, description, date) -> bool:
        try:
            data = {
                "type": type,
                "category": category,
                "subcategory": subcategory,
                "amount": float(amount),
                "description": description,
                "date": date
            }
            self.supabase.table("transactions").update(data)\
                .eq("id", trans_id)\
                .eq("user_id", self.user.id)\
                .execute()
            return True
        except Exception as e:
            self.logger.error(f"Erro atualizar: {e}")
            return False
            
    def get_category_summary(self, start_date=None, end_date=None):
        # Reimplementar lógica de sumarização ou usar View do Supabase
        # Por simplicidade, processa no Python por enquanto
        data = self.get_transactions(start_date, end_date)
        df = pd.DataFrame(data)
        if df.empty: return []
        
        summary = df.groupby(['category', 'type'])['amount'].agg(['sum', 'count']).reset_index()
        return summary.values.tolist() # Mantém compatibilidade com retorno de lista de tuplas anterior se necessário