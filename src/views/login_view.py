import customtkinter as ctk
from src.controllers.auth_controller import AuthController
from src.views.main_view import MainView
from src.views.register_view import RegisterView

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

class LoginView(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master)
        self.master = master
        self.auth_controller = AuthController()
        self.setup_ui()

    def setup_ui(self):
        self.configure(fg_color=C["bg"])

        # Card centralizado
        login_frame = ctk.CTkFrame(
            self, fg_color=C["card"], corner_radius=16,
            border_width=1, border_color=C["border"], width=420
        )
        login_frame.place(relx=0.5, rely=0.5, anchor="center")

        content = ctk.CTkFrame(login_frame, fg_color="transparent")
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
                size=(72, 72)
            )
            ctk.CTkLabel(content, text="", image=logo_img).pack(pady=(0, 12))
        except Exception as e:
            print(f"Erro ao carregar logo: {e}")

        # Título
        ctk.CTkLabel(
            content, text="Fin-Assist PRO",
            font=("Roboto", 26, "bold"), text_color=C["text"]
        ).pack(pady=(0, 4))

        ctk.CTkLabel(
            content, text="Seu assistente financeiro inteligente",
            font=("Roboto", 12), text_color=C["text_muted"]
        ).pack(pady=(0, 28))

        # Campos
        entry_kwargs = dict(
            width=320, height=44, font=("Roboto", 14), corner_radius=8,
            border_width=1, border_color=C["border"], fg_color=C["input_bg"],
            text_color=C["text"]
        )

        self.email_entry = ctk.CTkEntry(content, placeholder_text="Email", **entry_kwargs)
        self.email_entry.pack(pady=(0, 12))

        self.password_entry = ctk.CTkEntry(content, placeholder_text="Senha", show="*", **entry_kwargs)
        self.password_entry.pack(pady=(0, 24))

        # Botão Entrar
        ctk.CTkButton(
            content, text="Entrar", width=320, height=44,
            font=("Roboto", 14, "bold"), corner_radius=8,
            fg_color=C["accent"], hover_color="#4090e0",
            text_color="#ffffff", command=self.login
        ).pack(pady=(0, 16))

        # Separador
        sep_frame = ctk.CTkFrame(content, fg_color="transparent")
        sep_frame.pack(fill="x", pady=(0, 16))
        ctk.CTkFrame(sep_frame, fg_color=C["border"], height=1).place(relx=0, rely=0.5, relwidth=0.4)
        ctk.CTkLabel(sep_frame, text="ou", font=("Roboto", 11), text_color=C["text_muted"]).pack()
        ctk.CTkFrame(sep_frame, fg_color=C["border"], height=1).place(relx=0.6, rely=0.5, relwidth=0.4)

        # Botão Google
        ctk.CTkButton(
            content, text="Continuar com Google", width=320, height=44,
            font=("Roboto", 14, "bold"), corner_radius=8,
            fg_color=C["card_hover"], hover_color=C["border"],
            border_width=1, border_color=C["border"],
            text_color=C["text"], command=self.login_google
        ).pack(pady=(0, 24))

        # Footer
        footer = ctk.CTkFrame(content, fg_color="transparent")
        footer.pack()

        ctk.CTkLabel(
            footer, text="Não tem uma conta?",
            font=("Roboto", 12), text_color=C["text_sec"]
        ).pack(side="left", padx=2)

        link = ctk.CTkLabel(
            footer, text="Cadastre-se",
            font=("Roboto", 12, "bold"), text_color=C["accent"], cursor="hand2"
        )
        link.pack(side="left", padx=2)
        link.bind("<Button-1>", lambda e: self.show_register())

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
            print(f"Erro: {message}")
