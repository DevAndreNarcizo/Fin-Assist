import customtkinter as ctk
from src.controllers.auth_controller import AuthController

class RegisterView(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master)
        self.master = master
        self.auth_controller = AuthController()
        self.setup_ui()
    
    def setup_ui(self):
        # Configuração do fundo principal
        self.configure(fg_color="#121212")
        
        # Frame centralizado (Card Flutuante)
        register_frame = ctk.CTkFrame(
            self, 
            fg_color="#1e1e1e", 
            corner_radius=20,
            border_width=1,
            border_color="#333333",
            width=400
        )
        register_frame.place(relx=0.5, rely=0.5, anchor="center")
        
        # Conteúdo do Card
        content_frame = ctk.CTkFrame(register_frame, fg_color="transparent")
        content_frame.pack(padx=40, pady=40, fill="both", expand=True)
        
        # Logo
        try:
            from PIL import Image
            import os
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            logo_path = os.path.join(base_dir, "assets", "logo.png")
            
            logo_img = ctk.CTkImage(
                light_image=Image.open(logo_path),
                dark_image=Image.open(logo_path),
                size=(70, 70)
            )
            ctk.CTkLabel(content_frame, text="", image=logo_img).pack(pady=(0, 15))
        except Exception as e:
            print(f"Erro ao carregar logo: {e}")

        # Título
        title_label = ctk.CTkLabel(
            content_frame,
            text="Criar Conta",
            font=("Outfit", 26, "bold"),
            text_color="#ffffff"
        )
        title_label.pack(pady=(0, 25))
        
        # Campos de Entrada
        self.username_entry = ctk.CTkEntry(
            content_frame,
            placeholder_text="Nome de usuário",
            width=320,
            height=45,
            font=("Roboto", 14),
            corner_radius=10,
            border_width=1,
            border_color="#333333",
            fg_color="#2b2b2b"
        )
        self.username_entry.pack(pady=(0, 15))
        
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
        self.password_entry.pack(pady=(0, 15))
        
        self.confirm_password_entry = ctk.CTkEntry(
            content_frame,
            placeholder_text="Confirmar senha",
            width=320,
            height=45,
            font=("Roboto", 14),
            show="*",
            corner_radius=10,
            border_width=1,
            border_color="#333333",
            fg_color="#2b2b2b"
        )
        self.confirm_password_entry.pack(pady=(0, 25))
        
        # Botão de cadastro
        register_button = ctk.CTkButton(
            content_frame,
            text="Cadastrar",
            width=320,
            height=45,
            font=("Roboto", 14, "bold"),
            fg_color="#6200ea",
            hover_color="#5000d0",
            corner_radius=10,
            command=self.register
        )
        register_button.pack(pady=(0, 20))
        
        # Link para voltar ao login
        footer_frame = ctk.CTkFrame(content_frame, fg_color="transparent")
        footer_frame.pack(pady=0)
        
        back_label = ctk.CTkLabel(
            footer_frame,
            text="Já tem uma conta?",
            font=("Roboto", 12),
            text_color="#aaa"
        )
        back_label.pack(side="left", padx=2)
        
        login_link = ctk.CTkLabel(
            footer_frame,
            text="Entrar",
            font=("Roboto", 12, "bold"),
            text_color="#6200ea",
            cursor="hand2"
        )
        login_link.pack(side="left", padx=2)
        login_link.bind("<Button-1>", lambda e: self.show_login())
    
    def register(self):
        username = self.username_entry.get()
        email = self.email_entry.get()
        password = self.password_entry.get()
        confirm_password = self.confirm_password_entry.get()
        
        # Validação dos campos usando ValidationUtils
        from src.utils.message_utils import ValidationUtils
        
        if not all([username, email, password, confirm_password]):
            self.show_error("Por favor, preencha todos os campos")
            return
        
        if password != confirm_password:
            self.show_error("As senhas não coincidem")
            return
        
        # Validação de email
        if not ValidationUtils.validate_email(email):
            self.show_error("Formato de email inválido")
            return
        
        # Validação de senha
        is_valid, message = ValidationUtils.validate_password(password)
        if not is_valid:
            self.show_error(message)
            return
        
        # Cria o usuário via AuthController
        result = self.auth_controller.sign_up(email, password, username)
        
        if result['success']:
            self.show_success("Cadastro realizado com sucesso! Verifique seu email se necessário.")
            self.after(2000, self.show_login)
        else:
            self.show_error(result.get('error', "Erro ao cadastrar"))
    
    def show_login(self):
        self.destroy()
        from src.views.login_view import LoginView
        LoginView(self.master).pack(fill="both", expand=True)
    
    def show_error(self, message):
        from src.utils.message_utils import MessageUtils
        MessageUtils.show_error(self, message)
    
    def show_success(self, message):
        from src.utils.message_utils import MessageUtils
        MessageUtils.show_success(self, message)