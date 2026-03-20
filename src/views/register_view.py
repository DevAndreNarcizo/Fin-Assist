import customtkinter as ctk
from src.controllers.auth_controller import AuthController

# Design system colors
C = {
    "bg": "#0d1117",
    "card": "#161b22",
    "card_hover": "#1c2333",
    "border": "#30363d",
    "accent": "#58a6ff",
    "success": "#3fb950",
    "danger": "#f85149",
    "text": "#e6edf3",
    "text_sec": "#8b949e",
    "text_muted": "#484f58",
    "input_bg": "#0d1117",
}

class RegisterView(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master)
        self.master = master
        self.auth_controller = AuthController()
        self.setup_ui()

    def setup_ui(self):
        self.configure(fg_color=C["bg"])

        # Card centralizado
        register_frame = ctk.CTkFrame(
            self, fg_color=C["card"], corner_radius=16,
            border_width=1, border_color=C["border"], width=420
        )
        register_frame.place(relx=0.5, rely=0.5, anchor="center")

        content = ctk.CTkFrame(register_frame, fg_color="transparent")
        content.pack(padx=44, pady=44, fill="both", expand=True)

        # Logo
        try:
            from PIL import Image
            import os
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            logo_path = os.path.join(base_dir, "assets", "logo.png")
            logo_img = ctk.CTkImage(
                light_image=Image.open(logo_path),
                dark_image=Image.open(logo_path),
                size=(64, 64)
            )
            ctk.CTkLabel(content, text="", image=logo_img).pack(pady=(0, 12))
        except Exception as e:
            print(f"Erro ao carregar logo: {e}")

        # Título
        ctk.CTkLabel(
            content, text="Criar Conta",
            font=("Roboto", 26, "bold"), text_color=C["text"]
        ).pack(pady=(0, 24))

        # Campos
        entry_kwargs = dict(
            width=320, height=44, font=("Roboto", 14), corner_radius=8,
            border_width=1, border_color=C["border"], fg_color=C["input_bg"],
            text_color=C["text"]
        )

        self.username_entry = ctk.CTkEntry(content, placeholder_text="Nome de usuário", **entry_kwargs)
        self.username_entry.pack(pady=(0, 12))

        self.email_entry = ctk.CTkEntry(content, placeholder_text="Email", **entry_kwargs)
        self.email_entry.pack(pady=(0, 12))

        self.password_entry = ctk.CTkEntry(content, placeholder_text="Senha", show="*", **entry_kwargs)
        self.password_entry.pack(pady=(0, 12))

        self.confirm_password_entry = ctk.CTkEntry(content, placeholder_text="Confirmar senha", show="*", **entry_kwargs)
        self.confirm_password_entry.pack(pady=(0, 24))

        # Botão Cadastrar
        ctk.CTkButton(
            content, text="Cadastrar", width=320, height=44,
            font=("Roboto", 14, "bold"), corner_radius=8,
            fg_color=C["accent"], hover_color="#4090e0",
            text_color="#ffffff", command=self.register
        ).pack(pady=(0, 20))

        # Footer
        footer = ctk.CTkFrame(content, fg_color="transparent")
        footer.pack()

        ctk.CTkLabel(
            footer, text="Já tem uma conta?",
            font=("Roboto", 12), text_color=C["text_sec"]
        ).pack(side="left", padx=2)

        link = ctk.CTkLabel(
            footer, text="Entrar",
            font=("Roboto", 12, "bold"), text_color=C["accent"], cursor="hand2"
        )
        link.pack(side="left", padx=2)
        link.bind("<Button-1>", lambda e: self.show_login())

    def register(self):
        username = self.username_entry.get()
        email = self.email_entry.get()
        password = self.password_entry.get()
        confirm_password = self.confirm_password_entry.get()

        from src.utils.message_utils import ValidationUtils

        if not all([username, email, password, confirm_password]):
            self.show_error("Por favor, preencha todos os campos")
            return

        if password != confirm_password:
            self.show_error("As senhas não coincidem")
            return

        if not ValidationUtils.validate_email(email):
            self.show_error("Formato de email inválido")
            return

        is_valid, message = ValidationUtils.validate_password(password)
        if not is_valid:
            self.show_error(message)
            return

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
