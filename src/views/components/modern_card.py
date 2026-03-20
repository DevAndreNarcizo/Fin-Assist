import customtkinter as ctk

class ModernInfoCard(ctk.CTkFrame):
    def __init__(self, master, title, value, icon="💰", color="#161b22", text_color="#e6edf3", accent_color=None, **kwargs):
        super().__init__(master, fg_color=color, corner_radius=12, border_width=1, border_color="#30363d", **kwargs)
        self.pack_propagate(False)

        # Barra de acento colorida no topo
        _accent = accent_color or text_color
        accent_bar = ctk.CTkFrame(self, fg_color=_accent, height=3, corner_radius=0)
        accent_bar.pack(fill="x", side="top")

        # Container interno
        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=20, pady=12)

        # Linha do topo: título + ícone
        top_row = ctk.CTkFrame(inner, fg_color="transparent")
        top_row.pack(fill="x")
        ctk.CTkLabel(top_row, text=title.upper(), font=("Roboto", 11, "bold"),
                     text_color="#8b949e").pack(side="left")
        ctk.CTkLabel(top_row, text=icon, font=("TkDefaultFont", 20),
                     text_color="#484f58").pack(side="right")

        # Valor principal
        self.value_lbl = ctk.CTkLabel(inner, text=value, font=("Roboto", 28, "bold"),
                                       text_color=text_color, anchor="w")
        self.value_lbl.pack(anchor="w", pady=(10, 0))

    def configure_value(self, value):
        self.value_lbl.configure(text=value)
