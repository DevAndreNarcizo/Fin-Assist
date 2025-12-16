import customtkinter as ctk
from src.controllers.auth_controller import AuthController
from src.views.main_view import MainView
from src.views.register_view import RegisterView

class LoginView(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master)
        self.master = master
        self.auth_controller = AuthController()
        self.setup_ui()
    
    def setup_ui(self):
        # Configuração do fundo principal (Dark moderno)
        self.configure(fg_color="#121212")
        
        # Frame centralizado (Card Flutuante)
        # Usamos place para centralizar perfeitamente na tela
        login_frame = ctk.CTkFrame(
            self, 
            fg_color="#1e1e1e", 
            corner_radius=20,
            border_width=1,
            border_color="#333333",
            width=400
        )
        login_frame.place(relx=0.5, rely=0.5, anchor="center")
        
        # Conteúdo do Card
        content_frame = ctk.CTkFrame(login_frame, fg_color="transparent")
        content_frame.pack(padx=40, pady=40, fill="both", expand=True)

        # Logo
        try:
            from PIL import Image
            import os
            # Build path relative to the current script or project root
            # Assuming src/views/ is where this script is, and assets are in src/assets
            # We need to go up one level from views to src, then into assets
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            logo_path = os.path.join(base_dir, "assets", "logo.png")
            
            logo_img = ctk.CTkImage(
                light_image=Image.open(logo_path),
                dark_image=Image.open(logo_path),
                size=(80, 80) # Tamanho ajustado para o card
            )
            ctk.CTkLabel(content_frame, text="", image=logo_img).pack(pady=(0, 15))
        except Exception as e:
            print(f"Erro ao carregar logo: {e}")

        # Cabeçalho
        title_label = ctk.CTkLabel(
            content_frame,
            text="Fin-Assist PRO",
            font=("Outfit", 28, "bold"), # Usar fonte moderna se disponível, senão fallback
            text_color="#ffffff"
        )
        title_label.pack(pady=(0, 5))
        
        subtitle_label = ctk.CTkLabel(
            content_frame,
            text="Seu assistente financeiro inteligente",
            font=("Roboto", 12),
            text_color="#888888"
        )
        subtitle_label.pack(pady=(0, 30))
        
        # Campos de Entrada
        self.email_entry = ctk.CTkEntry(
            content_frame,
            placeholder_text="Email",
            width=320,
            height=45,
            font=("Roboto", 14),
            corner_radius=10,
            border_width=1,
            border_color="#333333",
            fg_color="#2b2b2b"
        )
        self.email_entry.pack(pady=(0, 15))
        
        self.password_entry = ctk.CTkEntry(
            content_frame,
            placeholder_text="Senha",
            width=320,
            height=45,
            font=("Roboto", 14),
            show="*",
            corner_radius=10,
            border_width=1,
            border_color="#333333",
            fg_color="#2b2b2b"
        )
        self.password_entry.pack(pady=(0, 25))
        
        # Botões de Ação
        login_button = ctk.CTkButton(
            content_frame,
            text="Entrar",
            width=320,
            height=45,
            font=("Roboto", 14, "bold"),
            fg_color="#6200ea", # Cor primária vibrante (Roxo Tech)
            hover_color="#5000d0",
            corner_radius=10,
            command=self.login
        )
        login_button.pack(pady=(0, 15))
        
        # Separador ou
        or_label = ctk.CTkLabel(content_frame, text="ou continue com", text_color="#555", font=("Roboto", 10))
        or_label.pack(pady=(0, 15))

        google_btn = ctk.CTkButton(
            content_frame,
            text="Google",
            width=320,
            height=45,
            font=("Roboto", 14, "bold"),
            fg_color="#2b2b2b", # Botão secundário estilo 'outline' preenchido
            hover_color="#333333",
            border_width=1,
            border_color="#DB4437",
            text_color="#ffffff",
            corner_radius=10,
            command=self.login_google
        )
        google_btn.pack(pady=(0, 20))
        
        # Footer (Link Cadastro)
        footer_frame = ctk.CTkFrame(content_frame, fg_color="transparent")
        footer_frame.pack(pady=(10, 0))
        
        ctk.CTkLabel(footer_frame, text="Não tem uma conta?", font=("Roboto", 12), text_color="#aaa").pack(side="left", padx=2)
        
        register_link = ctk.CTkLabel(
            footer_frame,
            text="Cadastre-se",
            font=("Roboto", 12, "bold"),
            text_color="#6200ea",
            cursor="hand2"
        )
        register_link.pack(side="left", padx=2)
        register_link.bind("<Button-1>", lambda e: self.show_register())
    
    def login(self):
        email = self.email_entry.get()
        password = self.password_entry.get()
        
        if not email or not password:
            self.show_error("Por favor, preencha todos os campos")
            return
        
        result = self.auth_controller.sign_in(email, password)
        
        if result['success']:
            self.show_main_view(result['user'])
        else:
            self.show_error(result.get('error', "Erro no login"))

    def login_google(self):
        result = self.auth_controller.sign_in_with_google()
        
        if result['success']:
            self.show_main_view(result['user'])
        else:
            self.show_error(result.get('error', "Erro no login com Google"))
    
    def show_register(self):
        self.destroy()
        RegisterView(self.master).pack(fill="both", expand=True)
    
    def show_main_view(self, user):
        self.destroy()
        MainView(self.master, user).pack(fill="both", expand=True)
    
    def show_error(self, message):
        from src.utils.message_utils import MessageUtils
        try:
            MessageUtils.show_error(self, message)
        except Exception:
            # Fallback se message utils falhar
            print(f"Erro: {message}")