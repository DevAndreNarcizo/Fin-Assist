import customtkinter as ctk

class MLInsightCard(ctk.CTkFrame):
    def __init__(self, master, title, value, subtitle=None, confidence=None, color="#2b2b2b"):
        super().__init__(master, fg_color=color, corner_radius=15)
        self.pack_propagate(False)
        
        # Título
        self.title_lbl = ctk.CTkLabel(
            self, 
            text=title,
            font=("Roboto", 14),
            text_color="#a0a0a0"
        )
        self.title_lbl.pack(pady=(15, 5), padx=15, anchor="w")
        
        # Valor Principal
        self.value_lbl = ctk.CTkLabel(
            self,
            text=value,
            font=("Roboto", 24, "bold"),
            text_color="#ffffff"
        )
        self.value_lbl.pack(pady=0, padx=15, anchor="w")
        
        # Subtítulo (opcional)
        if subtitle:
            self.subtitle_lbl = ctk.CTkLabel(
                self,
                text=subtitle,
                font=("Roboto", 12),
                text_color="#808080"
            )
            self.subtitle_lbl.pack(pady=(2, 0), padx=15, anchor="w")
            
        # Barra de Confiança (opcional)
        if confidence is not None:
            self.progress = ctk.CTkProgressBar(self, width=150, height=6)
            self.progress.pack(pady=(15, 5), padx=15, anchor="w")
            self.progress.set(confidence)
            
            conf_text = f"IA Confiança: {confidence*100:.0f}%"
            self.conf_lbl = ctk.CTkLabel(
                self,
                text=conf_text,
                font=("Roboto", 10),
                text_color=self._get_confidence_color(confidence)
            )
            self.conf_lbl.pack(pady=0, padx=15, anchor="w")
            
    def _get_confidence_color(self, score):
        if score > 0.8: return "#4ade80" # Green
        if score > 0.5: return "#facc15" # Yellow
        return "#ef4444" # Red
