from src.config.supabase_client import get_supabase_client
from src.utils.logger import get_controller_logger
from src.utils.security import SecurityValidator, InputSanitizer, rate_limiter
from src.utils.cache import app_cache, QueryOptimizer, cached_operation
from datetime import datetime
from typing import List, Dict


class TransactionController:
    def __init__(self, user):
        self.user = user
        self.supabase = get_supabase_client()
        self.logger = get_controller_logger()
        self._ml_controller = None

    @property
    def ml_controller(self):
        if self._ml_controller is None:
            try:
                from src.controllers.ml_controller import MLController
                self._ml_controller = MLController(self.user.id)
            except Exception:
                self.logger.warning("ML Controller não pode ser inicializado")
        return self._ml_controller

    def add_transaction(self, type: str, category: str, amount: float, description: str = None,
                        date: str = None, subcategory: str = None, goal_id: str = None,
                        installment_current: int = None, installment_total: int = None) -> bool:
        """Adiciona nova transação com validação robusta e rate limiting.

        Args:
            goal_id: ID opcional de uma meta financeira. Se fornecido, a transação
                     é vinculada à meta e o progresso é atualizado automaticamente.
        """
        try:
            # Rate limiting
            if not rate_limiter.is_allowed(f"add_trans_{self.user.id}"):
                self.logger.warning(f"Rate limit exceeded for user {self.user.id}")
                return False

            # Validações de segurança
            if not InputSanitizer.validate_transaction_type(type):
                self.logger.error(f"Tipo inválido: {type}")
                return False

            is_valid_amount, amount_msg = SecurityValidator.validate_amount(amount)
            if not is_valid_amount:
                self.logger.error(f"Valor inválido: {amount_msg}")
                return False

            is_valid_category, cat_msg = InputSanitizer.validate_category_name(category)
            if not is_valid_category:
                self.logger.error(f"Categoria inválida: {cat_msg}")
                return False

            # Sanitização
            description = SecurityValidator.sanitize_string(description or "", 200)
            subcategory = SecurityValidator.sanitize_string(subcategory or "", 100)

            # Validação e normalização de data
            if date:
                is_valid_date, date_result = SecurityValidator.validate_date(date)
                if not is_valid_date:
                    self.logger.error(f"Data inválida: {date_result}")
                    return False
                date = date_result  # Usa a data normalizada em ISO

            # Prepara dados
            data = {
                "user_id": self.user.id,
                "type": type,
                "category": category,
                "subcategory": subcategory,
                "amount": float(amount),
                "description": description,
                "date": date or datetime.now().strftime('%Y-%m-%d')
            }

            # Vinculação opcional a meta financeira
            if goal_id:
                data["goal_id"] = goal_id

            # Parcelamento opcional
            if installment_current is not None and installment_total is not None:
                if installment_current < 1 or installment_total < 1 or installment_current > installment_total:
                    self.logger.error(f"Parcela inválida: {installment_current}/{installment_total}")
                    return False
                data["installment_current"] = int(installment_current)
                data["installment_total"] = int(installment_total)

            # Insere no Supabase
            self.supabase.table("transactions").insert(data).execute()

            # Invalida cache relacionado (usa novo formato: prefix:user_id)
            app_cache.invalidate(f"transactions:{self.user.id}")
            app_cache.invalidate(f"balance:{self.user.id}")

            # Se vinculada a uma meta, atualiza progresso automaticamente
            if goal_id:
                try:
                    from src.controllers.goal_controller import GoalController
                    goal_ctrl = GoalController(self.user)
                    goal_ctrl.update_goal_progress(goal_id, float(amount))
                except Exception as goal_err:
                    self.logger.warning(f"Erro ao atualizar progresso da meta {goal_id}: {goal_err}")

            self.logger.info(f"Transação adicionada: {type} - {amount}")
            return True

        except Exception as e:
            self.logger.error(f"Erro ao adicionar: {e}", exc_info=True)
            return False

    @cached_operation("transactions", ttl=60)
    def get_transactions(self, start_date=None, end_date=None, type=None) -> List[Dict]:
        """Busca transações com cache e otimização"""
        try:
            filters = {
                'start_date': start_date,
                'end_date': end_date,
                'type': type,
                'limit': 500  # Limite para performance
            }
            
            query = QueryOptimizer.build_transaction_query(
                self.supabase, self.user.id, filters
            )
            
            response = query.execute()
            return response.data
            
        except Exception as e:
            self.logger.error(f"Erro ao buscar: {e}", exc_info=True)
            return []

    @cached_operation("balance", ttl=30)
    def get_balance(self) -> float:
        """Calcula saldo com cache otimizado"""
        try:
            # Query otimizada - apenas campos necessários
            response = self.supabase.table("transactions")\
                .select("type, amount")\
                .eq("user_id", self.user.id)\
                .execute()
                
            income = sum(t['amount'] for t in response.data if t['type'] == 'income')
            expense = sum(t['amount'] for t in response.data if t['type'] == 'expense')
            investment = sum(t['amount'] for t in response.data if t['type'] == 'investment')

            return income - expense - investment
            
        except Exception as e:
            self.logger.error(f"Erro saldo: {e}", exc_info=True)
            return 0.0
            
    def delete_transaction(self, trans_id: str) -> bool:
        try:
            response = self.supabase.table("transactions").delete()\
                .eq("id", trans_id)\
                .eq("user_id", self.user.id)\
                .execute()
            # Debug: log completo quando a resposta não contém dados esperados
            if not response.data:
                try:
                    self.logger.debug(f"Delete response repr: {repr(response)}")
                    err = getattr(response, 'error', None)
                    if err:
                        self.logger.debug(f"Delete response error: {err}")
                except Exception:
                    self.logger.debug("Não foi possível inspecionar o objeto de resposta do Supabase")
                self.logger.warning(f"Transação {trans_id} não encontrada ou não pertence ao usuário")
                return False
            # Invalida cache após deleção
            app_cache.invalidate(f"transactions:{self.user.id}")
            app_cache.invalidate(f"balance:{self.user.id}")
            self.logger.info(f"Transação {trans_id} deletada")
            return True
        except Exception as e:
            self.logger.error(f"Erro deletar: {e}")
            return False

    def update_transaction(self, trans_id: str, type: str, category: str, subcategory: str, amount: float, description: str, date: str,
                           installment_current: int = None, installment_total: int = None) -> bool:
        try:
            # Validações antes de atualizar
            if not InputSanitizer.validate_transaction_type(type):
                self.logger.error(f"Tipo inválido na atualização: {type}")
                return False

            is_valid_amount, amount_msg = SecurityValidator.validate_amount(amount)
            if not is_valid_amount:
                self.logger.error(f"Valor inválido na atualização: {amount_msg}")
                return False

            if date:
                is_valid_date, date_result = SecurityValidator.validate_date(date)
                if not is_valid_date:
                    self.logger.error(f"Data inválida na atualização: {date_result}")
                    return False
                date = date_result  # Usa a data normalizada em ISO

            data = {
                "type": type,
                "category": SecurityValidator.sanitize_string(category, 50),
                "subcategory": SecurityValidator.sanitize_string(subcategory or "", 100),
                "amount": float(amount),
                "description": SecurityValidator.sanitize_string(description or "", 200),
                "date": date,
                "installment_current": int(installment_current) if installment_current else None,
                "installment_total": int(installment_total) if installment_total else None,
            }
            self.supabase.table("transactions").update(data)\
                .eq("id", trans_id)\
                .eq("user_id", self.user.id)\
                .execute()
            # Invalida cache após atualização
            app_cache.invalidate(f"transactions:{self.user.id}")
            app_cache.invalidate(f"balance:{self.user.id}")
            self.logger.info(f"Transação {trans_id} atualizada")
            return True
        except Exception as e:
            self.logger.error(f"Erro atualizar: {e}")
            return False
            
    def get_category_summary(self, start_date=None, end_date=None):
        """Sumariza transações por categoria sem depender de pandas."""
        data = self.get_transactions(start_date, end_date)
        if not data:
            return []

        agg = {}
        for t in data:
            key = (t.get('category', 'Outros'), t.get('type', ''))
            if key not in agg:
                agg[key] = {'sum': 0.0, 'count': 0}
            agg[key]['sum'] += float(t.get('amount', 0) or 0)
            agg[key]['count'] += 1

        return [[cat, tipo, v['sum'], v['count']] for (cat, tipo), v in agg.items()]

    def get_dashboard_summary(self):
        """Busca apenas os totais necessários para o dashboard (Otimizado)"""
        try:
            # Busca saldo e totais por tipo em um único select leve
            # No Supabase/PostgREST não tem 'group by' direto via API select, 
            # mas buscar apenas colunas mínimas já reduz 90% do overhead de rede/memória
            response = self.supabase.table("transactions")\
                .select("type, amount")\
                .eq("user_id", self.user.id)\
                .execute()
            
            data = response.data
            totals = {
                'balance': 0.0,
                'income': 0.0,
                'expense': 0.0,
                'investment': 0.0
            }
            
            for t in data:
                amt = float(t.get('amount', 0) or 0)
                ttype = t.get('type')
                if ttype in totals:
                    totals[ttype] += amt
            
            totals['balance'] = totals['income'] - totals['expense'] - totals['investment']
            return totals
        except Exception as e:
            self.logger.error(f"Erro ao buscar resumo do dashboard: {e}")
            return {'balance': 0.0, 'income': 0.0, 'expense': 0.0, 'investment': 0.0}