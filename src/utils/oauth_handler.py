import http.server
import socketserver
import webbrowser
import urllib.parse
import threading
import json
import os
import subprocess
from typing import Optional, Dict

class OAuthCallbackHandler(http.server.BaseHTTPRequestHandler):
    """Handler HTTP para receber o callback de autenticação"""
    
    server_response = None
    
    def do_GET(self):
        """Processa o redirect GET. Em fluxos SPA/Supabase, o token vem na hash (#), 
        então servimos uma página HTML que lê a hash e reenvia para nosso servidor via POST/GET."""
        
        self.send_response(200)
        self.send_header('Content-type', 'text/html; charset=utf-8')
        self.end_headers()
        
        # HTML que extrai o access_token da URL (fragmento #) e envia para nós mesmos
        html_content = """
        <html>
        <head><title>Autenticando...</title></head>
        <body style="font-family: sans-serif; text-align: center; padding: 50px;">
            <h2>Autenticação Google Concluída! 🔐</h2>
            <p>Processando credenciais, por favor aguarde...</p>
            <script>
                // O Supabase retorna tokens na hash da URL (ex: #access_token=...&refresh_token=...)
                const hash = window.location.hash.substring(1); 
                const params = new URLSearchParams(hash);
                
                if (hash) {
                    // Envia os dados de volta para o servidor local via query param em nova request
                    window.location.href = "/finish?" + hash;
                } else {
                    // Se não tiver hash, talvez tenha vindo via query params (code flow) ou erro
                    const search = window.location.search;
                    if (search) {
                         window.location.href = "/finish" + search;
                    } else {
                        document.body.innerHTML = "<h2 style='color:red'>Erro: Nenhum token encontrado na URL.</h2>";
                    }
                }
            </script>
        </body>
        </html>
        """
        
        # Se for a rota /finish, é o nosso script JS reenviando os dados
        parsed_path = urllib.parse.urlparse(self.path)
        
        if parsed_path.path == '/finish':
            query_params = urllib.parse.parse_qs(parsed_path.query)
            
            # Normaliza o dicionário (tira listas de 1 elemento)
            data = {k: v[0] for k, v in query_params.items()}
            
            OAuthCallbackHandler.server_response = data
            
            self.wfile.write(b"""
            <html>
            <body style="font-family: sans-serif; text-align: center; padding: 50px;">
                <h2 style="color: green;">Sucesso! \xe2\x9c\x85</h2>
                <p>Voce pode fechar esta janela e voltar para o aplicativo.</p>
                <script>window.close();</script>
            </body>
            </html>
            """)
            
            # Sinaliza para encerrar o servidor
            threading.Thread(target=self.server.shutdown).start()
            
        else:
            # Renderiza a página incial de captura
            self.wfile.write(html_content.encode('utf-8'))

    def log_message(self, format, *args):
        return # Silencia logs do servidor

class OAuthHandler:
    """Gerencia o fluxo de login OAuth local"""
    
    def __init__(self, supabase_client):
        self.supabase = supabase_client
        self.port = self._resolve_port()
        self.redirect_uri = f"http://localhost:{self.port}" # Supabase geralmente espera sem /callback se configurado assim, ou com. Vamos usar root e tratar no handler.
        # Ajuste: O Supabase dashboard pede URL exata. Usaremos http://localhost:3000/callback para padronizar
        self.callback_uri = f"http://localhost:{self.port}"

    def _resolve_port(self) -> int:
        raw_port = os.getenv("OAUTH_CALLBACK_PORT", "3000").strip()
        try:
            return int(raw_port)
        except ValueError:
            print(f"OAUTH_CALLBACK_PORT inválida: {raw_port!r}. Usando 3000.")
            return 3000

    def _describe_port_owner(self) -> str:
        try:
            result = subprocess.run(
                ["lsof", "-nP", f"-i:{self.port}"],
                capture_output=True,
                text=True,
                check=False
            )
            lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
            if len(lines) >= 2:
                return lines[1]
        except Exception:
            pass
        return ""
    
    def login_with_google(self) -> Optional[Dict]:
        """Inicia fluxo de login Google"""
        
        # 1. Obter URL de autenticação do Supabase
        try:
            # Gera URL de login usando sign_in_with_oauth
            res = self.supabase.auth.sign_in_with_oauth({
                "provider": "google",
                "options": {
                    "redirect_to": self.callback_uri
                }
            })
            # A resposta pode ser um objeto ou dict, dependendo da versão
            if hasattr(res, 'url'):
                auth_url = res.url
            elif isinstance(res, dict) and 'url' in res:
                auth_url = res['url']
            else:
                print(f"Formato de resposta OAuth desconhecido: {res}")
                return None
            
        except Exception as e:
            print(f"Erro ao gerar URL OAuth: {e}")
            return None


        # 2. Iniciar servidor local
        socketserver.TCPServer.allow_reuse_address = True
        try:
            server = socketserver.TCPServer(("localhost", self.port), OAuthCallbackHandler)
            OAuthCallbackHandler.server_response = None # Reset
            
            # 3. Abrir navegador
            print(f"Abrindo navegador para: {auth_url}")
            webbrowser.open(auth_url)
        except OSError as e:
            if e.errno == 98:
                owner = self._describe_port_owner()
                print(f"Porta {self.port} em uso. Defina OAUTH_CALLBACK_PORT para uma porta livre e cadastre a mesma URL no Supabase Auth.")
                if owner:
                    print(f"Processo usando a porta: {owner}")
            return None
        
        # 4. Aguardar resposta (bloqueante)
        # Timeout de segurança 2 min
        server.timeout = 120 
        # serve_forever bloqueia, shutdown desbloqueia. handle_request atende UMA request.
        # Precisamos de 2 requests: 1 para carregar o HTML+JS, 1 para receber o /finish
        
        print("Aguardando login no navegador...")
        
        # Loop para processar requests até obter a resposta (ignorando favicon, etc)
        import time
        start_time = time.time()
        while not OAuthCallbackHandler.server_response and (time.time() - start_time < 300): # 5 min timeout
            server.handle_request()
            
        server.server_close()

        
        return OAuthCallbackHandler.server_response
