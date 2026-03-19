from src.config.supabase_client import get_supabase_client
from src.utils.logger import get_controller_logger
from src.utils.oauth_handler import OAuthHandler
from src.utils.security import SecurityValidator, rate_limiter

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
            # Rate limiting
            if not rate_limiter.is_allowed(f"login_{email}"):
                self.logger.warning(f"Rate limit exceeded for email: {email}")
                return {"success": False, "error": "Muitas tentativas. Tente novamente em alguns minutos."}
            
            # Validação de entrada
            is_valid_email, email_msg = SecurityValidator.validate_email(email)
            if not is_valid_email:
                return {"success": False, "error": email_msg}
            
            if not password or len(password) < 8:
                return {"success": False, "error": "Senha deve ter pelo menos 8 caracteres"}
            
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
            return {"success": False, "error": "Erro interno. Tente novamente."}

    def sign_up(self, email, password, username):
        try:
            # Rate limiting
            if not rate_limiter.is_allowed(f"signup_{email}"):
                self.logger.warning(f"Rate limit exceeded for signup: {email}")
                return {"success": False, "error": "Muitas tentativas. Tente novamente em alguns minutos."}
            
            # Validações robustas
            is_valid_email, email_msg = SecurityValidator.validate_email(email)
            if not is_valid_email:
                return {"success": False, "error": email_msg}
            
            is_valid_password, password_msg = SecurityValidator.validate_password(password)
            if not is_valid_password:
                return {"success": False, "error": password_msg}
            
            if not username or len(username.strip()) < 3:
                return {"success": False, "error": "Nome de usuário deve ter pelo menos 3 caracteres"}
            
            username = SecurityValidator.sanitize_string(username, 50)
            
            # 1. Cria usuário no Auth
            response = self.supabase.auth.sign_up({
                "email": email,
                "password": password
            })

            if response.user:
                # 2. Cria profile (operação atômica — falha aqui = falha no cadastro)
                try:
                    self.supabase.table('profiles').insert({
                        'id': response.user.id,
                        'username': username,
                        'email': email,
                    }).execute()
                except Exception as ex:
                    self.logger.error(f"Erro ao criar profile, revertendo cadastro: {ex}")
                    # Rollback: tenta remover o auth user órfão
                    try:
                        self.supabase.auth.admin.delete_user(response.user.id)
                    except Exception:
                        self.logger.error(f"Falha ao reverter auth user {response.user.id}")
                    return {"success": False, "error": "Erro ao finalizar cadastro. Tente novamente."}

                self.logger.info(f"Registro sucesso: {email}")
                return {"success": True, "user": User(response.user.id, response.user.email, username)}

            return {"success": False, "error": "Falha ao criar conta"}
            
        except Exception as e:
            self.logger.error(f"Erro registro: {e}")
            return {"success": False, "error": "Erro interno. Tente novamente."}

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
                    username = response.user.email.split('@')[0]

                    # Tenta obter profile existente
                    try:
                        profile = self.supabase.table('profiles').select('username').eq('id', response.user.id).single().execute()
                        if profile.data:
                            username = profile.data['username']
                    except Exception:
                        # Profile não existe — cria automaticamente (primeiro login Google)
                        try:
                            self.supabase.table('profiles').insert({
                                'id': response.user.id,
                                'username': username,
                                'email': response.user.email,
                            }).execute()
                            self.logger.info(f"Profile criado para Google user: {response.user.email}")
                        except Exception as profile_err:
                            self.logger.warning(f"Erro ao criar profile para Google user: {profile_err}")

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
