import customtkinter as ctk

class ModernActionCard(ctk.CTkFrame):
    def __init__(self, master, title, description, icon="📄", command=None, color="#232323", hover_color="#333333", **kwargs):
        super().__init__(master, fg_color=color, corner_radius=15, border_width=1, border_color="#333333", **kwargs)
        self.command = command
        self.hover_color = hover_color
        self.default_color = color
        
        # Eventos de Hover e Click
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)
        self.bind("<Button-1>", self.on_click)

        # Layout
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure((0, 1, 2), weight=1)
        self.pack_propagate(False)

        # Ícone
        self.icon_lbl = ctk.CTkLabel(
            self, 
            text=icon, 
            font=("Segoe UI Emoji", 32), 
            text_color="#ffffff"
        )
        self.icon_lbl.pack(pady=(20, 10))
        self.icon_lbl.bind("<Button-1>", self.on_click)
        self.icon_lbl.bind("<Enter>", self.on_enter)
        self.icon_lbl.bind("<Leave>", self.on_leave)

        # Título
        self.title_lbl = ctk.CTkLabel(
            self, 
            text=title, 
            font=("Outfit", 16, "bold"), 
            text_color="#ffffff"
        )
        self.title_lbl.pack(pady=(0, 5))
        self.title_lbl.bind("<Button-1>", self.on_click)
        self.title_lbl.bind("<Enter>", self.on_enter)
        self.title_lbl.bind("<Leave>", self.on_leave)
        
        # Descrição
        self.desc_lbl = ctk.CTkLabel(
            self, 
            text=description, 
            font=("Roboto", 12), 
            text_color="#aaaaaa",
            wraplength=180
        )
        self.desc_lbl.pack(pady=(0, 20), padx=10)
        self.desc_lbl.bind("<Button-1>", self.on_click)
        self.desc_lbl.bind("<Enter>", self.on_enter)
        self.desc_lbl.bind("<Leave>", self.on_leave)

    def on_enter(self, event):
        self.configure(fg_color=self.hover_color)

    def on_leave(self, event):
        self.configure(fg_color=self.default_color)

    def on_click(self, event):
        if self.command:
            self.command()
