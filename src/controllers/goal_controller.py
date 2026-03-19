from src.config.supabase_client import get_supabase_client
from src.utils.logger import get_controller_logger
from src.utils.security import SecurityValidator
from datetime import datetime

# Transições de estado permitidas para metas financeiras
_VALID_TRANSITIONS = {
    'active': {'completed', 'cancelled'},
    'completed': set(),    # Estado terminal
    'cancelled': set(),    # Estado terminal
}


class GoalController:
    def __init__(self, user):
        self.user = user
        self.supabase = get_supabase_client()
        self.logger = get_controller_logger()

    def add_goal(self, title, target_amount, deadline=None):
        try:
            if not title or len(title.strip()) < 1:
                self.logger.error("Título da meta é obrigatório")
                return False

            is_valid, msg = SecurityValidator.validate_amount(target_amount)
            if not is_valid:
                self.logger.error(f"Valor-alvo inválido: {msg}")
                return False

            if deadline:
                is_valid_date, date_result = SecurityValidator.validate_date(deadline)
                if not is_valid_date:
                    self.logger.error(f"Prazo inválido: {date_result}")
                    return False
                deadline = date_result  # Normalizado para ISO

            data = {
                'user_id': self.user.id,
                'title': SecurityValidator.sanitize_string(title, 100),
                'target_amount': float(target_amount),
                'current_amount': 0.0,
                'deadline': deadline,
                'status': 'active'
            }
            self.supabase.table('financial_goals').insert(data).execute()
            return True
        except Exception as e:
            self.logger.error(f"Erro adicionar meta: {e}")
            return False

    def get_goals(self):
        try:
            response = self.supabase.table('financial_goals')\
                .select('*')\
                .eq('user_id', self.user.id)\
                .execute()
            return response.data
        except Exception as e:
            self.logger.error(f"Erro buscar metas: {e}")
            return []

    def update_goal_progress(self, goal_id, amount):
        try:
            # Valida que amount é positivo
            amount = float(amount)
            if amount <= 0:
                self.logger.error("Valor de progresso deve ser positivo")
                return False

            # Busca meta com verificação de ownership
            response = self.supabase.table('financial_goals')\
                .select('current_amount, target_amount, status')\
                .eq('id', goal_id)\
                .eq('user_id', self.user.id)\
                .single()\
                .execute()

            if not response.data:
                self.logger.warning(f"Meta {goal_id} não encontrada ou não pertence ao usuário")
                return False

            current_status = response.data['status']

            # Não permite atualizar progresso de metas em estado terminal
            if current_status != 'active':
                self.logger.warning(f"Meta {goal_id} está '{current_status}', não pode atualizar progresso")
                return False

            current = response.data['current_amount']
            target = response.data['target_amount']

            new_amount = current + amount
            # Não permite ultrapassar negativamente (proteção extra)
            if new_amount < 0:
                new_amount = 0.0

            new_status = 'completed' if new_amount >= target else 'active'

            self.supabase.table('financial_goals').update({
                'current_amount': new_amount,
                'status': new_status
            }).eq('id', goal_id).eq('user_id', self.user.id).execute()
            return True
        except Exception as e:
            self.logger.error(f"Erro atualizar progresso: {e}")
            return False

    def update_goal(self, goal_id, title, target_amount, deadline):
        try:
            is_valid, msg = SecurityValidator.validate_amount(target_amount)
            if not is_valid:
                self.logger.error(f"Valor-alvo inválido: {msg}")
                return False

            if deadline:
                is_valid_date, date_result = SecurityValidator.validate_date(deadline)
                if not is_valid_date:
                    self.logger.error(f"Prazo inválido: {date_result}")
                    return False
                deadline = date_result

            # Busca estado atual para recalcular status se necessário
            current_goal = self.supabase.table('financial_goals')\
                .select('current_amount, status')\
                .eq('id', goal_id)\
                .eq('user_id', self.user.id)\
                .single()\
                .execute()

            if not current_goal.data:
                self.logger.warning(f"Meta {goal_id} não encontrada")
                return False

            # Não permite editar metas em estado terminal
            if current_goal.data['status'] in ('completed', 'cancelled'):
                self.logger.warning(f"Meta {goal_id} está '{current_goal.data['status']}', não pode ser editada")
                return False

            new_target = float(target_amount)
            current_amount = current_goal.data['current_amount']

            # Recalcula status: se novo target <= current_amount, auto-completa
            new_status = 'completed' if current_amount >= new_target else 'active'

            data = {
                'title': SecurityValidator.sanitize_string(title, 100),
                'target_amount': new_target,
                'deadline': deadline,
                'status': new_status
            }
            self.supabase.table('financial_goals').update(data)\
                .eq('id', goal_id)\
                .eq('user_id', self.user.id)\
                .execute()
            return True
        except Exception as e:
            self.logger.error(f"Erro atualizar meta: {e}")
            return False

    def cancel_goal(self, goal_id):
        """Cancela uma meta ativa. Metas completadas não podem ser canceladas."""
        try:
            current_goal = self.supabase.table('financial_goals')\
                .select('status')\
                .eq('id', goal_id)\
                .eq('user_id', self.user.id)\
                .single()\
                .execute()

            if not current_goal.data:
                self.logger.warning(f"Meta {goal_id} não encontrada")
                return False

            current_status = current_goal.data['status']
            if 'cancelled' not in _VALID_TRANSITIONS.get(current_status, set()):
                self.logger.warning(f"Não é possível cancelar meta com status '{current_status}'")
                return False

            self.supabase.table('financial_goals').update({
                'status': 'cancelled'
            }).eq('id', goal_id).eq('user_id', self.user.id).execute()
            return True
        except Exception as e:
            self.logger.error(f"Erro cancelar meta: {e}")
            return False

    def delete_goal(self, goal_id):
        try:
            response = self.supabase.table('financial_goals').delete()\
                .eq('id', goal_id)\
                .eq('user_id', self.user.id)\
                .execute()
            if not response.data:
                self.logger.warning(f"Meta {goal_id} não encontrada ou não pertence ao usuário")
                return False
            return True
        except Exception as e:
            self.logger.error(f"Erro deletar meta: {e}")
            return False