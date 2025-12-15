import customtkinter as ctk

class ModernInfoCard(ctk.CTkFrame):
    def __init__(self, master, title, value, icon="💰", color="#1f1f1f", text_color="#ffffff", **kwargs):
        super().__init__(master, fg_color=color, corner_radius=20, border_width=1, border_color="#333333", **kwargs)
        self.pack_propagate(False) # Mantém tamanho fixo

        # Layout interno com Grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1) # Espaço
        self.grid_rowconfigure(1, weight=1) # Valor
        self.grid_rowconfigure(2, weight=1) # Titulo
        
        # Ícone de fundo (grande e translúcido - simulado com cor escura)
        self.icon_lbl = ctk.CTkLabel(
            self, 
            text=icon, 
            font=("Segoe UI Emoji", 48), 
            text_color="#333333" # Cor sólida para simular marca d'água (Tkinter não aceita hex alpha)
        )
        self.icon_lbl.place(relx=0.85, rely=0.2, anchor="center")
        
        # Valor Principal (Grande e Moderno)
        self.value_lbl = ctk.CTkLabel(
            self,
            text=value,
            font=("Outfit", 26, "bold"), # Fonte mais moderna se tiver, fallback para sistema
            text_color=text_color
        )
        self.value_lbl.place(relx=0.1, rely=0.4, anchor="w")
        
        # Título (Menor, acima ou abaixo)
        self.title_lbl = ctk.CTkLabel(
            self,
            text=title.upper(),
            font=("Outfit", 12, "bold"),
            text_color="#aaaaaa"
        )
        self.title_lbl.place(relx=0.1, rely=0.15, anchor="w")

    def configure_value(self, value):
        self.value_lbl.configure(text=value)
