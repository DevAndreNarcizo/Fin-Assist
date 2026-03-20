import customtkinter as ctk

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

class ModernActionCard(ctk.CTkFrame):
    def __init__(self, master, title, description, icon="📄", command=None, accent_color=None, **kwargs):
        kwargs.pop("height", None)
        kwargs.pop("color", None)
        kwargs.pop("hover_color", None)
        super().__init__(
            master, fg_color=C["card"], corner_radius=12,
            border_width=1, border_color=C["border"], **kwargs
        )
        self.command = command
        self._accent = accent_color or C["accent"]

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)

        # Inner padding
        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(padx=24, pady=24, fill="both", expand=True)
        for w in [inner]:
            w.bind("<Button-1>", self._on_click)
            w.bind("<Enter>", self._on_enter)
            w.bind("<Leave>", self._on_leave)

        # Top row: icon badge + title
        top = ctk.CTkFrame(inner, fg_color="transparent")
        top.pack(fill="x", anchor="w")

        self._icon_lbl = ctk.CTkLabel(
            top, text=icon, font=("Segoe UI Emoji", 22),
            width=44, height=44, corner_radius=10,
            fg_color=C["card_hover"]
        )
        self._icon_lbl.pack(side="left", padx=(0, 12))

        self._title_lbl = ctk.CTkLabel(
            top, text=title, font=("Roboto", 15, "bold"),
            text_color=C["text"], anchor="w"
        )
        self._title_lbl.pack(side="left", fill="x", expand=True)

        # Description
        self._desc_lbl = ctk.CTkLabel(
            inner, text=description, font=("Roboto", 12),
            text_color=C["text_sec"], anchor="w", justify="left",
            wraplength=260
        )
        self._desc_lbl.pack(fill="x", pady=(12, 0), anchor="w")

        # Propagate events to all children
        for w in [self._icon_lbl, self._title_lbl, self._desc_lbl, top]:
            w.bind("<Button-1>", self._on_click)
            w.bind("<Enter>", self._on_enter)
            w.bind("<Leave>", self._on_leave)

    def _on_enter(self, event):
        self.configure(fg_color=C["card_hover"], border_color=self._accent)

    def _on_leave(self, event):
        self.configure(fg_color=C["card"], border_color=C["border"])

    def _on_click(self, event):
        if self.command:
            self.command()
