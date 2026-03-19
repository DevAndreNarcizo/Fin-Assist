from src.config.supabase_client import get_supabase_client
from src.utils.logger import get_controller_logger
from src.utils.security import SecurityValidator, InputSanitizer
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta


# Frequências suportadas
VALID_FREQUENCIES = ('daily', 'weekly', 'biweekly', 'monthly', 'yearly')


class RecurringController:
    """Gerencia transações recorrentes (salário, aluguel, assinaturas).

    Transações recorrentes são templates que geram transações reais
    automaticamente quando o método process_pending() é chamado.
    """

    def __init__(self, user):
        self.user = user
        self.supabase = get_supabase_client()
        self.logger = get_controller_logger()

    def add_recurring(self, type: str, category: str, amount: float, frequency: str,
                      description: str = None, start_date: str = None,
                      end_date: str = None, subcategory: str = None) -> bool:
        """Cria uma nova transação recorrente."""
        try:
            if not InputSanitizer.validate_transaction_type(type):
                self.logger.error(f"Tipo inválido: {type}")
                return False

            is_valid, msg = SecurityValidator.validate_amount(amount)
            if not is_valid:
                self.logger.error(f"Valor inválido: {msg}")
                return False

            if frequency not in VALID_FREQUENCIES:
                self.logger.error(f"Frequência inválida: {frequency}. Use: {VALID_FREQUENCIES}")
                return False

            is_valid_cat, cat_msg = InputSanitizer.validate_category_name(category)
            if not is_valid_cat:
                self.logger.error(f"Categoria inválida: {cat_msg}")
                return False

            # Normaliza datas
            if start_date:
                ok, result = SecurityValidator.validate_date(start_date)
                if not ok:
                    return False
                start_date = result
            else:
                start_date = datetime.now().strftime('%Y-%m-%d')

            if end_date:
                ok, result = SecurityValidator.validate_date(end_date)
                if not ok:
                    return False
                end_date = result

            data = {
                'user_id': self.user.id,
                'type': type,
                'category': category,
                'subcategory': SecurityValidator.sanitize_string(subcategory or '', 100),
                'amount': float(amount),
                'frequency': frequency,
                'description': SecurityValidator.sanitize_string(description or '', 200),
                'start_date': start_date,
                'end_date': end_date,
                'next_date': start_date,
                'is_active': True,
            }

            self.supabase.table('recurring_transactions').insert(data).execute()
            self.logger.info(f"Recorrência criada: {type} {category} {amount} ({frequency})")
            return True
        except Exception as e:
            self.logger.error(f"Erro ao criar recorrência: {e}")
            return False

    def get_recurring(self, active_only: bool = True) -> list:
        """Lista transações recorrentes do usuário."""
        try:
            query = self.supabase.table('recurring_transactions') \
                .select('*') \
                .eq('user_id', self.user.id)

            if active_only:
                query = query.eq('is_active', True)

            response = query.order('next_date').execute()
            return response.data or []
        except Exception as e:
            self.logger.error(f"Erro ao buscar recorrências: {e}")
            return []

    def deactivate_recurring(self, recurring_id: str) -> bool:
        """Desativa uma transação recorrente (não deleta, mantém histórico)."""
        try:
            response = self.supabase.table('recurring_transactions').update({
                'is_active': False
            }).eq('id', recurring_id).eq('user_id', self.user.id).execute()

            if not response.data:
                self.logger.warning(f"Recorrência {recurring_id} não encontrada")
                return False
            return True
        except Exception as e:
            self.logger.error(f"Erro ao desativar recorrência: {e}")
            return False

    def delete_recurring(self, recurring_id: str) -> bool:
        """Remove permanentemente uma transação recorrente."""
        try:
            response = self.supabase.table('recurring_transactions').delete() \
                .eq('id', recurring_id) \
                .eq('user_id', self.user.id) \
                .execute()
            if not response.data:
                return False
            return True
        except Exception as e:
            self.logger.error(f"Erro ao deletar recorrência: {e}")
            return False

    def process_pending(self) -> dict:
        """Processa recorrências pendentes e gera transações reais.

        Deve ser chamado ao iniciar o app ou periodicamente.
        Gera transações para todas as datas vencidas até hoje.

        Returns:
            Dict com 'created' (int) e 'errors' (int).
        """
        today = datetime.now().strftime('%Y-%m-%d')
        created = 0
        errors = 0

        try:
            # Busca recorrências ativas com next_date <= hoje
            response = self.supabase.table('recurring_transactions') \
                .select('*') \
                .eq('user_id', self.user.id) \
                .eq('is_active', True) \
                .lte('next_date', today) \
                .execute()

            recurring_list = response.data or []

            for rec in recurring_list:
                next_date = rec['next_date']
                end_date = rec.get('end_date')

                # Gera transações para cada data pendente até hoje
                while next_date <= today:
                    # Verifica se ultrapassou end_date
                    if end_date and next_date > end_date:
                        self.supabase.table('recurring_transactions').update({
                            'is_active': False
                        }).eq('id', rec['id']).execute()
                        break

                    # Insere transação real
                    try:
                        self.supabase.table('transactions').insert({
                            'user_id': self.user.id,
                            'type': rec['type'],
                            'category': rec['category'],
                            'subcategory': rec.get('subcategory', ''),
                            'amount': rec['amount'],
                            'description': rec.get('description', ''),
                            'date': next_date,
                            'recurring_id': rec['id'],
                        }).execute()
                        created += 1
                    except Exception as ins_err:
                        self.logger.error(f"Erro ao criar transação recorrente: {ins_err}")
                        errors += 1

                    # Calcula próxima data
                    next_date = self._calculate_next_date(next_date, rec['frequency'])

                # Atualiza next_date no registro de recorrência
                self.supabase.table('recurring_transactions').update({
                    'next_date': next_date
                }).eq('id', rec['id']).execute()

        except Exception as e:
            self.logger.error(f"Erro ao processar recorrências: {e}")

        if created > 0:
            self.logger.info(f"Recorrências processadas: {created} criadas, {errors} erros")

        return {'created': created, 'errors': errors}

    @staticmethod
    def _calculate_next_date(current_date: str, frequency: str) -> str:
        """Calcula a próxima data com base na frequência."""
        dt = datetime.strptime(current_date, '%Y-%m-%d')

        if frequency == 'daily':
            dt += timedelta(days=1)
        elif frequency == 'weekly':
            dt += timedelta(weeks=1)
        elif frequency == 'biweekly':
            dt += timedelta(weeks=2)
        elif frequency == 'monthly':
            dt += relativedelta(months=1)
        elif frequency == 'yearly':
            dt += relativedelta(years=1)

        return dt.strftime('%Y-%m-%d')
