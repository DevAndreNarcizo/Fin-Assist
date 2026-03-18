from src.config.supabase_client import get_supabase_client
from src.utils.logger import get_controller_logger
from datetime import datetime

class GoalController:
    def __init__(self, user):
        self.user = user
        self.supabase = get_supabase_client()
        self.logger = get_controller_logger()

    def add_goal(self, title, target_amount, deadline=None):
        try:
            data = {
                'user_id': self.user.id,
                'title': title,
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
            # Primeiro busca meta atual
            response = self.supabase.table('financial_goals').select('current_amount, target_amount').eq('id', goal_id).single().execute()
            current = response.data['current_amount']
            target = response.data['target_amount']
            
            new_amount = current + float(amount)
            status = 'completed' if new_amount >= target else 'active'
            
            self.supabase.table('financial_goals').update({
                'current_amount': new_amount,
                'status': status
            }).eq('id', goal_id).execute()
            return True
        except Exception as e:
            self.logger.error(f"Erro atualizar progresso: {e}")
            return False

    def update_goal(self, goal_id, title, target_amount, deadline):
        try:
            data = {
                'title': title,
                'target_amount': float(target_amount),
                'deadline': deadline
            }
            # Verifica ownership antes de atualizar
            self.supabase.table('financial_goals').update(data)\
                .eq('id', goal_id)\
                .eq('user_id', self.user.id)\
                .execute()
            return True
        except Exception as e:
            self.logger.error(f"Erro atualizar meta: {e}")
            return False

    def delete_goal(self, goal_id):
        try:
            # Verifica ownership antes de deletar
            self.supabase.table('financial_goals').delete()\
                .eq('id', goal_id)\
                .eq('user_id', self.user.id)\
                .execute()
            return True
        except Exception as e:
            self.logger.error(f"Erro deletar meta: {e}")
            return False