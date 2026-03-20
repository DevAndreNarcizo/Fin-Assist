import customtkinter as ctk
import threading
import time

class LoadingDialog:
    # Design system colors
    C = {
        "bg": "#0d1117",
        "card": "#161b22",
        "card_hover": "#1c2333",
        "border": "#30363d",
        "accent": "#58a6ff",
        "text": "#e6edf3",
        "text_sec": "#8b949e",
    }

    def __init__(self, parent, message="Carregando..."):
        self.parent = parent
        self.message = message
        self.dialog = None
        self.is_running = False

    def show(self):
        """Mostra o diálogo de loading"""
        C = self.C
        self.dialog = ctk.CTkToplevel(self.parent)
        self.dialog.title("")
        self.dialog.configure(fg_color=C["bg"])
        self.dialog.resizable(False, False)

        # Geometria centralizada
        w, h = 320, 160
        parent_x = self.parent.winfo_rootx()
        parent_y = self.parent.winfo_rooty()
        parent_w = self.parent.winfo_width()
        parent_h = self.parent.winfo_height()
        x = parent_x + (parent_w - w) // 2
        y = parent_y + (parent_h - h) // 2
        self.dialog.geometry(f"{w}x{h}+{x}+{y}")

        self.dialog.transient(self.parent)
        self.dialog.update_idletasks()
        self.dialog.after(50, lambda: self.dialog.grab_set())

        # Frame principal
        main_frame = ctk.CTkFrame(
            self.dialog, fg_color=C["card"], corner_radius=12,
            border_width=1, border_color=C["border"]
        )
        main_frame.pack(fill="both", expand=True, padx=8, pady=8)

        # Label de mensagem
        self.message_label = ctk.CTkLabel(
            main_frame, text=self.message,
            font=("Roboto", 14), text_color=C["text"]
        )
        self.message_label.pack(pady=(24, 12))

        # Barra de progresso
        self.progress_bar = ctk.CTkProgressBar(
            main_frame, width=220, height=6,
            progress_color=C["accent"], corner_radius=3
        )
        self.progress_bar.pack(pady=(0, 16))
        self.progress_bar.set(0)

        # Inicia animação
        self.is_running = True
        self._animate_progress()
        
    def _animate_progress(self):
        """Anima a barra de progresso"""
        if not self.is_running:
            return
            
        # Simula progresso indeterminado
        current = self.progress_bar.get()
        if current >= 1.0:
            self.progress_bar.set(0)
        else:
            self.progress_bar.set(current + 0.1)
            
        self.dialog.after(100, self._animate_progress)
    
    def hide(self):
        """Esconde o diálogo de loading"""
        self.is_running = False
        if self.dialog:
            self.dialog.destroy()
            self.dialog = None

class ConfirmationDialog:
    # Design system colors (matching main_view.COLORS)
    C = {
        "bg": "#0d1117",
        "card": "#161b22",
        "card_hover": "#1c2333",
        "border": "#30363d",
        "danger": "#f85149",
        "text": "#e6edf3",
        "text_sec": "#8b949e",
        "text_muted": "#484f58",
        "accent": "#58a6ff",
    }

    @staticmethod
    def show(parent, title, message):
        """Mostra diálogo de confirmação com modal customizado"""
        C = ConfirmationDialog.C
        result = {"confirmed": False}

        dialog = ctk.CTkToplevel(parent)
        dialog.title("")
        dialog.configure(fg_color=C["bg"])
        dialog.resizable(False, False)

        # Geometria e posição
        dialog_width = 440
        dialog_height = 240
        parent_x = parent.winfo_rootx()
        parent_y = parent.winfo_rooty()
        parent_w = parent.winfo_width()
        parent_h = parent.winfo_height()
        x = parent_x + (parent_w - dialog_width) // 2
        y = parent_y + (parent_h - dialog_height) // 2
        dialog.geometry(f"{dialog_width}x{dialog_height}+{x}+{y}")

        dialog.transient(parent)
        dialog.update_idletasks()
        dialog.after(50, lambda: dialog.grab_set())

        # Frame externo
        outer_frame = ctk.CTkFrame(
            dialog, fg_color=C["card"], corner_radius=12,
            border_width=1, border_color=C["border"]
        )
        outer_frame.pack(fill="both", expand=True, padx=8, pady=8)

        # Header
        header_frame = ctk.CTkFrame(outer_frame, fg_color=C["card_hover"], corner_radius=8, height=44)
        header_frame.pack(fill="x", padx=12, pady=(12, 0))
        header_frame.pack_propagate(False)

        title_label = ctk.CTkLabel(
            header_frame, text=f"  {title}",
            font=("Roboto", 15, "bold"), text_color=C["text"], anchor="w"
        )
        title_label.pack(side="left", padx=12, pady=10)

        # Separador
        ctk.CTkFrame(outer_frame, fg_color=C["border"], height=1).pack(fill="x", padx=12, pady=0)

        # Corpo
        body_frame = ctk.CTkFrame(outer_frame, fg_color="transparent")
        body_frame.pack(fill="both", expand=True, padx=24, pady=(16, 8))

        ctk.CTkLabel(
            body_frame, text=message, font=("Roboto", 13),
            text_color=C["text"], wraplength=370, justify="center"
        ).pack(pady=(4, 0))

        ctk.CTkLabel(
            body_frame, text="Esta ação não pode ser desfeita.",
            font=("Roboto", 11), text_color=C["text_muted"]
        ).pack(pady=(6, 0))

        # Botões
        btn_frame = ctk.CTkFrame(outer_frame, fg_color="transparent")
        btn_frame.pack(fill="x", padx=24, pady=(0, 16))

        def on_cancel():
            result["confirmed"] = False
            dialog.destroy()

        def on_confirm():
            result["confirmed"] = True
            dialog.destroy()

        cancel_btn = ctk.CTkButton(
            btn_frame, text="Cancelar", font=("Roboto", 13, "bold"),
            width=140, height=38, corner_radius=8,
            fg_color=C["card_hover"], hover_color=C["border"],
            text_color=C["text_sec"], command=on_cancel
        )
        cancel_btn.pack(side="left", expand=True, padx=(0, 8))

        ctk.CTkButton(
            btn_frame, text="Excluir", font=("Roboto", 13, "bold"),
            width=140, height=38, corner_radius=8,
            fg_color=C["danger"], hover_color="#da3633",
            text_color="#ffffff", command=on_confirm
        ).pack(side="right", expand=True, padx=(8, 0))

        dialog.focus_force()
        dialog.bind("<Escape>", lambda e: on_cancel())
        dialog.bind("<Return>", lambda e: on_confirm())
        cancel_btn.focus_set()

        dialog.wait_window()
        return result["confirmed"]

    @staticmethod
    def create_styled_toplevel(parent, title, width=500, height=400):
        """Cria um CTkToplevel estilizado com o design system do app.
        Retorna (dialog, content_frame) — adicione widgets ao content_frame."""
        C = ConfirmationDialog.C

        dialog = ctk.CTkToplevel(parent)
        dialog.title("")
        dialog.configure(fg_color=C["bg"])
        dialog.resizable(False, False)

        parent_x = parent.winfo_rootx()
        parent_y = parent.winfo_rooty()
        parent_w = parent.winfo_width()
        parent_h = parent.winfo_height()
        x = parent_x + (parent_w - width) // 2
        y = parent_y + (parent_h - height) // 2
        dialog.geometry(f"{width}x{height}+{x}+{y}")

        dialog.transient(parent)
        dialog.update_idletasks()
        dialog.after(50, lambda: dialog.grab_set())

        # Frame externo
        outer_frame = ctk.CTkFrame(
            dialog, fg_color=C["card"], corner_radius=12,
            border_width=1, border_color=C["border"]
        )
        outer_frame.pack(fill="both", expand=True, padx=8, pady=8)

        # Header
        header_frame = ctk.CTkFrame(outer_frame, fg_color=C["card_hover"], corner_radius=8, height=44)
        header_frame.pack(fill="x", padx=12, pady=(12, 0))
        header_frame.pack_propagate(False)

        ctk.CTkLabel(
            header_frame, text=title,
            font=("Roboto", 15, "bold"), text_color=C["text"], anchor="w"
        ).pack(side="left", padx=16, pady=10)

        # Separador
        ctk.CTkFrame(outer_frame, fg_color=C["border"], height=1).pack(fill="x", padx=12, pady=0)

        # Content frame
        content_frame = ctk.CTkFrame(outer_frame, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=20, pady=16)

        dialog.focus_force()

        return dialog, content_frame

class LoadingManager:
    """Gerencia estados de loading para operações longas"""
    
    def __init__(self, parent):
        self.parent = parent
        self.loading_dialog = None
        
    def show_loading(self, message="Carregando..."):
        """Mostra loading"""
        self.loading_dialog = LoadingDialog(self.parent, message)
        self.loading_dialog.show()
        
    def hide_loading(self):
        """Esconde loading"""
        if self.loading_dialog:
            self.loading_dialog.hide()
            self.loading_dialog = None
    
    def execute_with_loading(self, func, *args, **kwargs):
        """Executa função com loading"""
        def run():
            try:
                result = func(*args, **kwargs)
                self.parent.after(0, self.hide_loading)
                return result
            except Exception as e:
                self.parent.after(0, self.hide_loading)
                raise e
        
        self.show_loading()
        thread = threading.Thread(target=run)
        thread.daemon = True
        thread.start()
        return thread
