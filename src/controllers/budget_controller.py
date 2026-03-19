from src.config.supabase_client import get_supabase_client
from src.utils.logger import get_controller_logger
from src.utils.security import SecurityValidator, InputSanitizer
from datetime import datetime


class BudgetController:
    """Gerencia orçamentos mensais por categoria.

    Permite ao usuário definir limites de gasto por categoria/mês e
    verifica se uma nova transação ultrapassa o orçamento definido.
    """

    def __init__(self, user):
        self.user = user
        self.supabase = get_supabase_client()
        self.logger = get_controller_logger()

    def set_budget(self, category: str, monthly_limit: float, transaction_type: str = 'expense') -> bool:
        """Define ou atualiza o orçamento mensal para uma categoria.

        Se já existir um orçamento para a mesma categoria/tipo, atualiza o valor.
        """
        try:
            if not InputSanitizer.validate_transaction_type(transaction_type):
                self.logger.error(f"Tipo inválido para orçamento: {transaction_type}")
                return False

            is_valid, msg = SecurityValidator.validate_amount(monthly_limit)
            if not is_valid:
                self.logger.error(f"Limite inválido: {msg}")
                return False

            is_valid_cat, cat_msg = InputSanitizer.validate_category_name(category)
            if not is_valid_cat:
                self.logger.error(f"Categoria inválida: {cat_msg}")
                return False

            # UPSERT: cria ou atualiza em uma única operação
            self.supabase.table('budgets').upsert({
                'user_id': self.user.id,
                'category': category,
                'type': transaction_type,
                'monthly_limit': float(monthly_limit),
            }, on_conflict='user_id,category,type').execute()

            self.logger.info(f"Orçamento definido: {category}/{transaction_type} = {monthly_limit}")
            return True
        except Exception as e:
            self.logger.error(f"Erro ao definir orçamento: {e}")
            return False

    def get_budgets(self) -> list:
        """Retorna todos os orçamentos do usuário."""
        try:
            response = self.supabase.table('budgets') \
                .select('*') \
                .eq('user_id', self.user.id) \
                .execute()
            return response.data or []
        except Exception as e:
            self.logger.error(f"Erro ao buscar orçamentos: {e}")
            return []

    def delete_budget(self, budget_id: str) -> bool:
        """Remove um orçamento."""
        try:
            response = self.supabase.table('budgets').delete() \
                .eq('id', budget_id) \
                .eq('user_id', self.user.id) \
                .execute()
            if not response.data:
                self.logger.warning(f"Orçamento {budget_id} não encontrado")
                return False
            return True
        except Exception as e:
            self.logger.error(f"Erro ao deletar orçamento: {e}")
            return False

    def check_budget(self, category: str, transaction_type: str = 'expense') -> dict:
        """Verifica o status do orçamento para uma categoria no mês atual.

        Returns:
            Dict com: monthly_limit, spent, remaining, percentage, over_budget
            Retorna None se não houver orçamento definido para a categoria.
        """
        try:
            # Busca orçamento para a categoria
            budget_resp = self.supabase.table('budgets') \
                .select('monthly_limit') \
                .eq('user_id', self.user.id) \
                .eq('category', category) \
                .eq('type', transaction_type) \
                .execute()

            if not budget_resp.data:
                return None

            monthly_limit = float(budget_resp.data[0]['monthly_limit'])

            # Calcula gastos no mês atual para esta categoria
            now = datetime.now()
            first_day = now.strftime('%Y-%m-01')
            last_day = now.strftime('%Y-%m-%d')

            trans_resp = self.supabase.table('transactions') \
                .select('amount') \
                .eq('user_id', self.user.id) \
                .eq('category', category) \
                .eq('type', transaction_type) \
                .gte('date', first_day) \
                .lte('date', last_day) \
                .execute()

            spent = sum(float(t['amount']) for t in (trans_resp.data or []))
            remaining = monthly_limit - spent
            percentage = (spent / monthly_limit * 100) if monthly_limit > 0 else 0

            return {
                'category': category,
                'type': transaction_type,
                'monthly_limit': monthly_limit,
                'spent': round(spent, 2),
                'remaining': round(remaining, 2),
                'percentage': round(percentage, 1),
                'over_budget': spent > monthly_limit,
            }
        except Exception as e:
            self.logger.error(f"Erro ao verificar orçamento: {e}")
            return None

    def check_all_budgets(self) -> list:
        """Verifica o status de todos os orçamentos do usuário no mês atual."""
        budgets = self.get_budgets()
        results = []
        for budget in budgets:
            status = self.check_budget(budget['category'], budget.get('type', 'expense'))
            if status:
                results.append(status)
        return results

    def get_budget_alerts(self, threshold_pct: float = 80.0) -> list:
        """Retorna orçamentos que estão acima do percentual de alerta.

        Args:
            threshold_pct: Percentual a partir do qual gera alerta (padrão: 80%).

        Returns:
            Lista de orçamentos com percentage >= threshold_pct.
        """
        all_statuses = self.check_all_budgets()
        return [s for s in all_statuses if s['percentage'] >= threshold_pct]
