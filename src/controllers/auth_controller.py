from src.config.supabase_client import get_supabase_client
from src.utils.logger import get_controller_logger
from src.utils.oauth_handler import OAuthHandler

class User:
    """Classe de compatibilidade para manter a interface do usuário antigo"""
    def __init__(self, id, email, username=None):
        self.id = id
        self.email = email
        self.username = username

class AuthController:
    def __init__(self):
        self.supabase = get_supabase_client()
        self.logger = get_controller_logger()
        
    def sign_in(self, email, password):
        try:
            response = self.supabase.auth.sign_in_with_password({
                "email": email,
                "password": password
            })
            if response.user:
                self.logger.info(f"Login sucesso: {email}")
                # Busca profile para pegar username
                profile = self.supabase.table('profiles').select('username').eq('id', response.user.id).single().execute()
                username = profile.data['username'] if profile.data else email.split('@')[0]
                
                return {
                    "success": True,
                    "user": User(response.user.id, response.user.email, username)
                }
            return {"success": False, "error": "Credenciais inválidas"}
        except Exception as e:
            self.logger.error(f"Erro login: {e}")
            return {"success": False, "error": str(e)}

    def sign_up(self, email, password, username):
        try:
            # 1. Cria usuário no Auth
            response = self.supabase.auth.sign_up({
                "email": email,
                "password": password
            })
            
            if response.user:
                # 2. Cria profile (se não for criado via trigger)
                try:
                    self.supabase.table('profiles').insert({
                        'id': response.user.id,
                        'username': username,
                        # 'email': email
                    }).execute()
                except Exception as ex:
                    self.logger.warning(f"Erro ao criar profile: {ex}")
                
                self.logger.info(f"Registro sucesso: {email}")
                return {"success": True, "user": User(response.user.id, response.user.email, username)}
            return {"success": False, "error": "Falha ao criar conta"}
        except Exception as e:
            self.logger.error(f"Erro registro: {e}")
            return {"success": False, "error": str(e)}

    def sign_in_with_google(self):
        """Inicia fluxo de login com Google"""
        try:
            handler = OAuthHandler(self.supabase)
            result = handler.login_with_google()
            
            if result:
                response = None
                
                # Fluxo PKCE (Code Exchange) - Mais comum atualmente
                if 'code' in result:
                    self.logger.info("Código PKCE recebido, trocando por sessão...")
                    response = self.supabase.auth.exchange_code_for_session({"auth_code": result['code']})
                
                # Fluxo Implícito (Fallback)
                elif 'access_token' in result:
                    self.logger.info("Tokens recebidos diretamente, definindo sessão...")
                    response = self.supabase.auth.set_session(
                        result['access_token'], 
                        result.get('refresh_token', '')
                    )
                
                if response and response.user:
                    self.logger.info(f"Login Google sucesso: {response.user.email}")
                    # Tenta obter username do profile ou usa email
                    try:
                        profile = self.supabase.table('profiles').select('username').eq('id', response.user.id).single().execute()
                        username = profile.data['username'] if profile.data else response.user.email.split('@')[0]
                    except:
                        username = response.user.email.split('@')[0]
                        
                    return {
                        "success": True, 
                        "user": User(response.user.id, response.user.email, username)
                    }
            
            return {"success": False, "error": "Login cancelado ou falhou"}
            
        except Exception as e:
            self.logger.error(f"Erro login Google: {e}")
            return {"success": False, "error": str(e)}
            
    def sign_out(self):
        try:
            self.supabase.auth.sign_out()
            return True
        except Exception:
            return False
            
    def get_current_user(self):
        """Retorna usuário se houver sessão válida"""
        try:
            session = self.supabase.auth.get_session()
            if session:
                user = self.supabase.auth.get_user().user
                if user:
                    # Busca profile
                    try:
                        profile = self.supabase.table('profiles').select('username').eq('id', user.id).single().execute()
                        username = profile.data['username'] if profile.data else user.email
                        return User(user.id, user.email, username)
                    except:
                        return User(user.id, user.email)
            return None
        except Exception:
            return None
