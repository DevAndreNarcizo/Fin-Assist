from src.config.supabase_client import get_supabase_client
from src.utils.logger import get_controller_logger

class CategoryController:
    def __init__(self, user):
        self.user = user
        self.supabase = get_supabase_client()
        self.logger = get_controller_logger()
        # Inicialização de categorias agora é feita via Trigger no banco (002_seed)
        # mas podemos verificar se existe e criar se falhar (fallback)
    
    def get_categories(self, transaction_type):
        """Retorna lista de nomes de categorias para um tipo"""
        try:
            # Busca categorias do usuário + padrão (via policy ou campo is_default)
            # Como RLS filtra por user_id, precisamos garantir que categorias padrão tenham user_id ou sejam públicas
            # No nosso schema, categorias padrão são copiadas para cada usuário.
            response = self.supabase.table('categories')\
                .select('name')\
                .eq('user_id', self.user.id)\
                .eq('type', transaction_type)\
                .order('name')\
                .execute()
                
            categories = [row['name'] for row in response.data]
            
            # Se vazio, fallback para padrão hardcoded (segurança)
            if not categories:
                return self._get_default_categories().get(transaction_type, [])
                
            return categories
        except Exception as e:
            self.logger.error(f"Erro buscar categorias: {e}")
            return []

    def add_custom_category(self, transaction_type, category_name):
        try:
            if not category_name.strip(): return False
            
            self.supabase.table('categories').insert({
                'user_id': self.user.id,
                'type': transaction_type,
                'name': category_name.strip(),
                'is_default': False
            }).execute()
            return True
        except Exception as e:
            self.logger.error(f"Erro adicionar categoria: {e}")
            return False

    def delete_custom_category(self, transaction_type, category_name):
        try:
            # Verifica se tem transações
            count = self.supabase.table('transactions')\
                .select('*', count='exact', head=True)\
                .eq('user_id', self.user.id)\
                .eq('category', category_name)\
                .execute()
                
            if count.count > 0:
                self.logger.warning(f"Categoria {category_name} em uso")
                return False
                
            self.supabase.table('categories').delete()\
                .eq('user_id', self.user.id)\
                .eq('name', category_name)\
                .eq('is_default', False)\
                .execute()
            return True
        except Exception as e:
            self.logger.error(f"Erro deletar categoria: {e}")
            return False

    def _get_default_categories(self):
        return {
            'income': ['Salário', 'Freelance', 'Investimentos', 'Vendas', 'Outros'],
            'expense': ['Alimentação', 'Transporte', 'Moradia', 'Saúde', 'Educação', 'Lazer', 'Outros'],
            'investment': ['Ações', 'Fundos', 'Tesouro Direto', 'CDB', 'Outros']
        }
