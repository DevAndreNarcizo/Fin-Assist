import customtkinter as ctk
import threading
from src.controllers.transaction_controller import TransactionController
from src.controllers.goal_controller import GoalController
from src.controllers.chatbot_controller import ChatbotController
from src.controllers.ml_controller import MLController
from src.views.components.ml_card import MLInsightCard
from datetime import datetime
from src.utils.date_utils import (
    parse_date_display_to_iso,
    parse_iso_to_display,
    get_current_date_display,
    is_valid_date_format
)

# Funções utilitárias para conversão de tipo
TIPO_PT_EN = {
    "receita": "income",
    "despesa": "expense",
    "investimento": "investment"
}
TIPO_EN_PT = {v: k.capitalize() for k, v in TIPO_PT_EN.items()}

def tipo_para_en(tipo):
    return TIPO_PT_EN.get(tipo.lower(), tipo)

def tipo_para_pt(tipo):
    return TIPO_EN_PT.get(tipo, tipo.capitalize())

class MainView(ctk.CTkFrame):
    def __init__(self, master, user):
        super().__init__(master)
        self.master = master
        self.user = user
        self.closed = False
        
        # Inicializa Controllers
        self.transaction_controller = TransactionController(user)
        self.goal_controller = GoalController(user)
        self.ml_controller = MLController(user.id)
        self.chatbot_controller = ChatbotController(user, self.transaction_controller, self.goal_controller)
        
        self.setup_ui()
    
    # ── Paleta de cores centralizada ──
    COLORS = {
        "bg":           "#0d1117",   # fundo principal
        "sidebar":      "#161b22",   # sidebar
        "card":         "#161b22",   # superfície dos cards
        "card_hover":   "#1c2333",   # card hover / elevated
        "border":       "#30363d",   # bordas sutis
        "header":       "#1c2333",   # header de tabelas
        "row_even":     "#161b22",   # linha par
        "row_odd":      "#0d1117",   # linha ímpar (= bg)
        "accent":       "#58a6ff",   # acento principal (azul)
        "success":      "#3fb950",   # receita / sucesso
        "danger":       "#f85149",   # despesa / erro
        "warning":      "#d29922",   # investimento / alerta
        "purple":       "#bc8cff",   # ML / IA
        "text":         "#e6edf3",   # texto primário
        "text_sec":     "#8b949e",   # texto secundário
        "text_muted":   "#484f58",   # texto apagado
    }

    def setup_ui(self):
        C = self.COLORS
        self.configure(fg_color=C["bg"])

        # Barra lateral
        self.sidebar = ctk.CTkFrame(self, width=220, fg_color=C["sidebar"], corner_radius=0,
                                     border_width=1, border_color=C["border"])
        self.sidebar.pack(side="left", fill="y", padx=0, pady=0)
        self.sidebar.pack_propagate(False)

        # Área principal
        self.main_area = ctk.CTkFrame(self, fg_color=C["bg"])
        self.main_area.pack(side="right", fill="both", expand=True, padx=20, pady=20)
        
        # Botões da barra lateral
        self.active_btn = None # Rastreia botão ativo
        self.nav_buttons = {} # Dicionário de botões
        
        # Listas de Categorias (Inicialização Crítica)
        self.categorias_receita = ["Salário", "Freelance", "Rendimentos", "Prêmios", "Reembolso", "Outros"]
        self.categorias_despesa = ["Alimentação", "Transporte", "Moradia", "Educação", "Lazer", "Saúde", "Compras", "Contas", "Viagem", "Impostos", "Doações", "Outros"] 
        self.categorias_investimento = ["Ações", "FIIs", "CDB", "Tesouro Direto", "Criptomoedas", "Poupança", "Outros"]
        
        self.create_sidebar_buttons()

        # Exibe o dashboard inicialmente
        self.show_dashboard()
    
    def set_active_tab(self, name):
        """Atualiza a aparência dos botões da sidebar"""
        C = self.COLORS
        self.active_btn = name
        for btn_name, frame in self.nav_buttons.items():
            if btn_name == name:
                frame.configure(fg_color=C["card_hover"], border_width=0)
                frame._bar.configure(fg_color=C["accent"])
                frame._text_lbl.configure(text_color=C["accent"])
                frame._icon_lbl.configure(text_color=C["accent"])
            else:
                frame.configure(fg_color="transparent", border_width=0)
                frame._bar.configure(fg_color="transparent")
                frame._text_lbl.configure(text_color=C["text_sec"])
                frame._icon_lbl.configure(text_color=C["text_muted"])

    def _create_nav_item(self, key, icon, label, command):
        """Cria um item de navegação com ícone e texto perfeitamente alinhados."""
        C = self.COLORS
        frame = ctk.CTkFrame(self.sidebar, fg_color="transparent", corner_radius=8, height=42)
        frame.pack(pady=2, padx=10, fill="x")
        frame.pack_propagate(False)

        # Barra lateral de acento (3px à esquerda)
        bar = ctk.CTkFrame(frame, fg_color="transparent", width=3, corner_radius=2)
        bar.pack(side="left", fill="y", padx=(0, 4))
        frame._bar = bar

        icon_lbl = ctk.CTkLabel(frame, text=icon, font=("TkDefaultFont", 16),
                                width=30, anchor="center", text_color=C["text_muted"])
        icon_lbl.pack(side="left", padx=(4, 6))

        text_lbl = ctk.CTkLabel(frame, text=label, font=("Roboto", 13),
                                anchor="w", text_color=C["text_sec"])
        text_lbl.pack(side="left", fill="x", expand=True)

        frame._icon_lbl = icon_lbl
        frame._text_lbl = text_lbl

        def click(e=None):
            command()
            self.set_active_tab(key)

        def enter(e):
            if getattr(self, 'active_btn', None) != key:
                frame.configure(fg_color=C["card_hover"])

        def leave(e):
            if getattr(self, 'active_btn', None) != key:
                frame.configure(fg_color="transparent")

        for w in (frame, icon_lbl, text_lbl):
            w.bind("<Button-1>", click)
            w.bind("<Enter>", enter)
            w.bind("<Leave>", leave)

        return frame

    def create_sidebar_buttons(self):
        # --- Logo ---
        logo_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        logo_frame.pack(pady=(30, 20), padx=20, fill="x")

        try:
            from PIL import Image
            import os
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            logo_path = os.path.join(base_dir, "assets", "logo.png")
            logo_img = ctk.CTkImage(
                light_image=Image.open(logo_path),
                dark_image=Image.open(logo_path),
                size=(140, 140)
            )
            ctk.CTkLabel(logo_frame, text="", image=logo_img).pack(anchor="center")
            ctk.CTkLabel(logo_frame, text="Fin-Assist PRO", font=("Outfit", 18, "bold"), text_color=self.COLORS["text"]).pack(pady=(10, 0))
        except Exception:
            ctk.CTkLabel(logo_frame, text="Fin-Assist PRO", font=("Outfit", 18, "bold"), text_color=self.COLORS["text"]).pack()

        # --- Menu de Navegação ---
        menu_items = [
            ("dashboard",    "📊", "Dashboard",     self.show_dashboard),
            ("transactions", "💸", "Transações",    self.show_transactions),
            ("goals",        "🎯", "Metas",         self.show_goals),
            ("reports",      "📑", "Relatórios",    self.show_reports),
            ("chatbot",      "🤖", "Assistente IA", self.show_chatbot),
        ]

        for key, icon, label, cmd in menu_items:
            self.nav_buttons[key] = self._create_nav_item(key, icon, label, cmd)

        # Espaçador flexível
        spacer = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        spacer.pack(fill="both", expand=True)

        # --- Botão Sair ---
        logout_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent", corner_radius=8, height=45)
        logout_frame.pack(pady=20, padx=12, fill="x")
        logout_frame.pack_propagate(False)

        logout_icon = ctk.CTkLabel(logout_frame, text="🚪", font=("TkDefaultFont", 16),
                                   width=30, anchor="center", text_color=self.COLORS["danger"])
        logout_icon.pack(side="left", padx=(8, 6))

        logout_text = ctk.CTkLabel(logout_frame, text="Sair", font=("Roboto", 13),
                                   anchor="w", text_color=self.COLORS["danger"])
        logout_text.pack(side="left", fill="x", expand=True)

        for w in (logout_frame, logout_icon, logout_text):
            w.bind("<Button-1>", lambda e: self.logout())
        logout_frame.bind("<Enter>", lambda e: logout_frame.configure(fg_color="#3a1010"))
        logout_frame.bind("<Leave>", lambda e: logout_frame.configure(fg_color="transparent"))
    
    def show_dashboard(self):
        self.clear_main_area()

        ctk.CTkLabel(
            self.main_area,
            text="Dashboard",
            font=("Roboto", 22, "bold"),
            text_color=self.COLORS["text"]
        ).pack(pady=(10, 6))

        # Loading placeholder
        loading_label = ctk.CTkLabel(
            self.main_area,
            text="⏳ Carregando dados...",
            font=("Roboto", 14),
            text_color="#aaa"
        )
        loading_label.pack(pady=40)

        def _fetch():
            # Otimizado: Busca apenas o resumo necessário para os cards
            summary = self.transaction_controller.get_dashboard_summary()
            # Ainda precisamos de algumas transações para os gráficos ( ChartGenerator filtra por data )
            transacoes = self.transaction_controller.get_transactions()
            metas = self.goal_controller.get_goals()
            return summary, transacoes, metas

        def _on_data(result):
            if result is None or self.closed:
                return
            if loading_label.winfo_exists():
                loading_label.destroy()
            
            summary, transacoes, metas = result
            # Renderiza cards e gráficos
            self.create_summary_cards(summary=summary, metas=metas)
            self.create_charts(transacoes=transacoes)
            
            # Busca ML prediction em paralelo para não travar
            threading.Thread(target=self._update_ml_prediction_async, daemon=True).start()

        self._run_db_async(_fetch, _on_data)

    def _update_ml_prediction_async(self):
        """Atualiza apenas a seção de ML nos cards após o carregamento inicial."""
        try:
            prediction = self.ml_controller.predict_next_month_spending()
            if self.closed: return
            
            def _update_ui():
                if hasattr(self, '_ml_val_lbl') and self._ml_val_lbl.winfo_exists():
                    self._ml_val_lbl.configure(text=f"R$ {prediction.get('predicted_total', 0):,.2f}")
                if hasattr(self, '_ml_conf_bar') and self._ml_conf_bar.winfo_exists():
                    self._ml_conf_bar.set(prediction.get('confidence', 0))
                if hasattr(self, '_ml_conf_pct') and self._ml_conf_pct.winfo_exists():
                    self._ml_conf_pct.configure(text=f"{prediction.get('confidence', 0)*100:.0f}%")

            self.after(0, _update_ui)
        except Exception:
            pass
    
    def show_transactions(self):
        self.clear_main_area()
        C = self.COLORS

        # Título
        ctk.CTkLabel(self.main_area, text="Gerenciamento de Transacoes", font=("Outfit", 24, "bold"), text_color=C["text"]).pack(pady=(20, 10))

        # Container Principal
        content_frame = ctk.CTkFrame(self.main_area, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=20, pady=10)

        # --- Card de Adicionar Transação ---
        add_frame = ctk.CTkFrame(content_frame, fg_color=C["card"], corner_radius=12, border_width=1, border_color=C["border"])
        add_frame.pack(fill="x", pady=(0, 20))

        # Header do Card
        header = ctk.CTkFrame(add_frame, fg_color=C["card_hover"], height=40, corner_radius=12)
        header.pack(fill="x")
        ctk.CTkLabel(header, text="Nova Movimentacao", font=("Roboto", 14, "bold"), text_color=C["text"]).pack(side="left", padx=15, pady=8)

        # Corpo do Form (Usando Pack Row/Col para estabilidade total)
        form_body = ctk.CTkFrame(add_frame, fg_color="transparent")
        form_body.pack(fill="x", padx=15, pady=15)

        # ---> LINHA 1 <---
        row1 = ctk.CTkFrame(form_body, fg_color="transparent")
        row1.pack(fill="x", pady=(0, 15))
        row1.grid_columnconfigure(0, weight=2)
        row1.grid_columnconfigure(1, weight=3)
        row1.grid_columnconfigure(2, weight=2)
        row1.grid_columnconfigure(3, weight=2)

        # Coluna 1: Tipo
        col1 = ctk.CTkFrame(row1, fg_color="transparent")
        col1.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        ctk.CTkLabel(col1, text="Tipo", font=("Roboto", 12), text_color="#aaa").pack(anchor="w", pady=(0, 5))
        self.tipo_var = ctk.StringVar(value="receita")
        ctk.CTkComboBox(col1, values=["receita", "despesa", "investimento"], variable=self.tipo_var, command=self.update_categoria_options).pack(fill="x")

        # Coluna 2: Categoria
        col2 = ctk.CTkFrame(row1, fg_color="transparent")
        col2.grid(row=0, column=1, sticky="ew", padx=(0, 10))
        ctk.CTkLabel(col2, text="Categoria", font=("Roboto", 12), text_color="#aaa").pack(anchor="w", pady=(0, 5))

        cat_inner = ctk.CTkFrame(col2, fg_color="transparent")
        cat_inner.pack(fill="x")
        self.categoria_var = ctk.StringVar()
        self.categoria_combo = ctk.CTkComboBox(cat_inner, values=self.categorias_receita, variable=self.categoria_var)
        self.categoria_combo.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(cat_inner, text="+", command=self.add_custom_category, width=30, fg_color="#21262d").pack(side="right", padx=(5, 0))

        # Coluna 3: Subcategoria
        col3 = ctk.CTkFrame(row1, fg_color="transparent")
        col3.grid(row=0, column=2, sticky="ew", padx=(0, 10))
        ctk.CTkLabel(col3, text="Subcategoria (Opcional)", font=("Roboto", 12), text_color="#aaa").pack(anchor="w", pady=(0, 5))
        self.subcategoria_entry = ctk.CTkEntry(col3, placeholder_text="Ex: Uber")
        self.subcategoria_entry.pack(fill="x")

        # Coluna 4: Data
        col4 = ctk.CTkFrame(row1, fg_color="transparent")
        col4.grid(row=0, column=3, sticky="ew")
        ctk.CTkLabel(col4, text="Data", font=("Roboto", 12), text_color="#aaa").pack(anchor="w", pady=(0, 5))
        self.data_entry = ctk.CTkEntry(col4)
        self.data_entry.insert(0, get_current_date_display())
        self.data_entry.pack(fill="x")

        # ---> LINHA 2 <---
        row2 = ctk.CTkFrame(form_body, fg_color="transparent")
        row2.pack(fill="x")
        row2.grid_columnconfigure(0, weight=5)
        row2.grid_columnconfigure(1, weight=2)
        row2.grid_columnconfigure(2, weight=2)

        # Coluna Descrição (Maior)
        col_desc = ctk.CTkFrame(row2, fg_color="transparent")
        col_desc.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        ctk.CTkLabel(col_desc, text="Descrição", font=("Roboto", 12), text_color="#aaa").pack(anchor="w", pady=(0, 5))

        desc_inner = ctk.CTkFrame(col_desc, fg_color="transparent")
        desc_inner.pack(fill="x")
        self.desc_entry = ctk.CTkEntry(desc_inner, placeholder_text="Ex: Compras do mês...")
        self.desc_entry.pack(side="left", fill="x", expand=True)
        self.desc_entry.bind("<FocusOut>", self.suggest_category_ml)
        ctk.CTkButton(desc_inner, text="✨", width=30, command=self.suggest_category_ml, fg_color="#6200ea", hover_color="#7c43bd").pack(side="right", padx=(5, 0))

        # Coluna Valor
        col_val = ctk.CTkFrame(row2, fg_color="transparent")
        col_val.grid(row=0, column=1, sticky="ew", padx=(0, 10))
        ctk.CTkLabel(col_val, text="Valor (R$)", font=("Roboto", 12), text_color="#aaa").pack(anchor="w", pady=(0, 5))
        self.valor_entry = ctk.CTkEntry(col_val, placeholder_text="0.00")
        self.valor_entry.pack(fill="x")

        # Coluna Botão (Alinhada c/ inputs visualmente)
        col_btn = ctk.CTkFrame(row2, fg_color="transparent")
        col_btn.grid(row=0, column=2, sticky="ew")
        ctk.CTkLabel(col_btn, text="", font=("Roboto", 12)).pack(pady=(0, 5))
        ctk.CTkButton(col_btn, text="Adicionar Transação", command=self.add_transaction, height=32, fg_color="#238636", hover_color="#2ea043").pack(fill="x")


        # --- Card de Lista e Filtros ---
        list_frame = ctk.CTkFrame(content_frame, fg_color=C["card"], corner_radius=12, border_width=1, border_color=C["border"])
        list_frame.pack(fill="both", expand=True)

        # Filtros Toolbar
        filters = ctk.CTkFrame(list_frame, fg_color=C["card_hover"], height=50, corner_radius=12)
        filters.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkLabel(filters, text="🔍 Filtros:", font=("Roboto", 12, "bold")).pack(side="left", padx=15)
        
        self.filtro_tipo_var = ctk.StringVar(value="todos")
        ctk.CTkComboBox(filters, values=["todos", "receita", "despesa", "investimento"], variable=self.filtro_tipo_var, width=100).pack(side="left", padx=5)
        
        ctk.CTkLabel(filters, text="De:").pack(side="left", padx=(10, 5))
        self.filtro_data_ini = ctk.CTkEntry(filters, width=100, placeholder_text="DD-MM-YYYY")
        self.filtro_data_ini.pack(side="left")
        
        ctk.CTkLabel(filters, text="Até:").pack(side="left", padx=(10, 5))
        self.filtro_data_fim = ctk.CTkEntry(filters, width=100, placeholder_text="DD-MM-YYYY")
        self.filtro_data_fim.pack(side="left")
        
        ctk.CTkButton(filters, text="Aplicar", command=self.update_transaction_list, width=80, fg_color="#21262d", hover_color="#30363d").pack(side="left", padx=10)

        # Área da Tabela
        self.trans_list_frame = ctk.CTkScrollableFrame(list_frame, fg_color="transparent")
        self.trans_list_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Correção do Scroll do Mouse: Bind recursivo
        self._bind_mouse_wheel_to_all_custom(self.trans_list_frame, self.trans_list_frame)
        
        self.update_transaction_list()
    
    def clear_main_area(self):
        # Se estivermos saindo do chatbot, fecha a sessão para extrair insights e sincronizar
        if hasattr(self, 'chatbot_controller') and any(isinstance(w, ctk.CTkScrollableFrame) for w in self.main_area.winfo_children()):
             # Heurística simples: se tem scrollable na main area, provável que era o chat ou transacoes.
             # O close_session é seguro de chamar múltiplas vezes ou se não houver sessão ativa.
             self.chatbot_controller.close_session()

        for widget in self.main_area.winfo_children():
            widget.destroy()

    def update_transaction_list(self):
        for widget in self.trans_list_frame.winfo_children():
            widget.destroy()

        # Filtros
        tipo = self.filtro_tipo_var.get()
        tipo_en = tipo_para_en(tipo) if tipo != "todos" else None

        data_ini = None
        data_fim = None
        if self.filtro_data_ini.get():
            data_ini = parse_date_display_to_iso(self.filtro_data_ini.get())
        if self.filtro_data_fim.get():
            data_fim = parse_date_display_to_iso(self.filtro_data_fim.get())

        # Loading placeholder
        loading = ctk.CTkLabel(self.trans_list_frame, text="⏳ Carregando transações...", text_color="#aaa")
        loading.pack(pady=10)

        def _fetch():
            return self.transaction_controller.get_transactions(
                start_date=data_ini, end_date=data_fim, type=tipo_en
            )

        def _render(transacoes):
            if not self.trans_list_frame.winfo_exists():
                return
            for w in self.trans_list_frame.winfo_children():
                w.destroy()

            # Cabeçalho da Tabela
            headers_frame = ctk.CTkFrame(self.trans_list_frame, fg_color=self.COLORS["header"], corner_radius=6)
            headers_frame.pack(fill="x", pady=(0, 4))
            # Pesos proporcionais: Data Tipo Categoria Subcat Valor Descrição Ações
            _col_weights = [2, 2, 2, 2, 2, 3, 1]
            _col_minsizes = [110, 80, 120, 120, 100, 180, 80]
            for ci, w in enumerate(_col_weights):
                headers_frame.grid_columnconfigure(ci, weight=w, minsize=_col_minsizes[ci])

            _header_anchors = ["center", "center", "center", "center", "center", "center", "center"]
            headers = ["Data", "Tipo", "Categoria", "Subcat.", "Valor", "Descrição", "Ações"]
            for i, h in enumerate(headers):
                ctk.CTkLabel(
                    headers_frame, text=h,
                    font=("Roboto", 12, "bold"), text_color=self.COLORS["accent"],
                    anchor=_header_anchors[i]
                ).grid(row=0, column=i, sticky="ew", padx=(10, 6), pady=8)

            self._render_transaction_rows(transacoes)

        self._run_db_async(_fetch, _render)

    def _render_transaction_rows(self, transacoes):
        """Renderiza linhas da tabela de transações (deve ser chamada na thread da UI)."""
        if not transacoes:
            ctk.CTkLabel(self.trans_list_frame, text="Nenhuma movimentação encontrada.", text_color="#aaa").pack(pady=20)
            return

        # Mesmos pesos do cabeçalho
        _col_weights = [2, 2, 2, 2, 2, 3, 1]
        _col_minsizes = [110, 80, 120, 120, 100, 180, 80]

        for i, t in enumerate(transacoes):
            row = ctk.CTkFrame(
                self.trans_list_frame,
                fg_color=self.COLORS["row_even"] if i % 2 == 0 else self.COLORS["row_odd"],
                corner_radius=5
            )
            row.pack(fill="x", pady=1)
            for ci, w in enumerate(_col_weights):
                row.grid_columnconfigure(ci, weight=w, minsize=_col_minsizes[ci])

            tid = t.get('id')
            tipo = t.get('type', '')
            valor = float(t.get('amount', 0) or 0)
            color_val = self.COLORS["success"] if tipo == "income" else self.COLORS["danger"] if tipo == "expense" else self.COLORS["warning"]

            # Descrição truncada para não vazar
            desc = t.get('description', '') or ''
            desc_short = desc[:40] + "…" if len(desc) > 40 else desc

            _px = (10, 6)
            ctk.CTkLabel(row, text=parse_iso_to_display(t.get('date')), font=("Roboto", 12), anchor="center").grid(
                row=0, column=0, sticky="ew", padx=_px, pady=9)
            ctk.CTkLabel(row, text=tipo_para_pt(tipo).capitalize(), font=("Roboto", 12), anchor="center").grid(
                row=0, column=1, sticky="ew", padx=_px)
            ctk.CTkLabel(row, text=t.get('category', ''), font=("Roboto", 12), anchor="center").grid(
                row=0, column=2, sticky="ew", padx=_px)
            ctk.CTkLabel(row, text=t.get('subcategory') or "—", font=("Roboto", 12), text_color="#777", anchor="center").grid(
                row=0, column=3, sticky="ew", padx=_px)
            ctk.CTkLabel(row, text=f"R$ {valor:,.2f}", font=("Roboto", 12, "bold"), text_color=color_val, anchor="center").grid(
                row=0, column=4, sticky="ew", padx=_px)

            # Reaplica binds de scroll nos novos widgets da linha
            self._bind_mouse_wheel_to_all_custom(row, self.trans_list_frame)
            ctk.CTkLabel(row, text=desc_short, font=("Roboto", 12), text_color="#d0d0d0", anchor="center").grid(
                row=0, column=5, sticky="ew", padx=_px)

            actions_frame = ctk.CTkFrame(row, fg_color="transparent")
            actions_frame.grid(row=0, column=6, padx=(4, 8))

            ctk.CTkButton(actions_frame, text="✏", width=32, height=28, fg_color="#1c2333",
                          hover_color="#2d333b", font=("Roboto", 13),
                          command=lambda x=t: self.edit_transaction(x)).pack(side="left", padx=2)
            ctk.CTkButton(actions_frame, text="✕", width=32, height=28, fg_color="#3d1117",
                          hover_color="#6e2328", font=("Roboto", 13, "bold"), text_color="#f85149",
                          command=lambda x=tid: self.delete_transaction(x)).pack(side="left", padx=2)
    
    def show_goals(self):
        self.clear_main_area()
        
        # Título
        C = self.COLORS
        ctk.CTkLabel(self.main_area, text="Metas & Objetivos", font=("Outfit", 24, "bold"), text_color=C["text"]).pack(pady=(20, 10))

        # Container Principal
        content_frame = ctk.CTkFrame(self.main_area, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=20, pady=10)

        # --- Card de Adicionar Meta ---
        add_frame = ctk.CTkFrame(content_frame, fg_color=C["card"], corner_radius=12, border_width=1, border_color=C["border"])
        add_frame.pack(fill="x", pady=(0, 20))

        # Header do Card
        header = ctk.CTkFrame(add_frame, fg_color=C["card_hover"], height=40, corner_radius=12)
        header.pack(fill="x")
        ctk.CTkLabel(header, text="Definir Novo Objetivo", font=("Roboto", 14, "bold"), text_color=C["text"]).pack(side="left", padx=15, pady=8)

        # Corpo do Form
        form_body = ctk.CTkFrame(add_frame, fg_color="transparent")
        form_body.pack(fill="x", padx=15, pady=15)

        # Inputs em Grid
        ctk.CTkLabel(form_body, text="Nome da Meta").grid(row=0, column=0, padx=5, sticky="w")
        self.meta_nome_entry = ctk.CTkEntry(form_body, width=250, placeholder_text="Ex: Viagem de Férias")
        self.meta_nome_entry.grid(row=1, column=0, padx=5, pady=(2, 10), sticky="w")

        ctk.CTkLabel(form_body, text="Valor Alvo (R$)").grid(row=0, column=1, padx=5, sticky="w")
        self.meta_valor_entry = ctk.CTkEntry(form_body, width=150, placeholder_text="Ex: 5000.00")
        self.meta_valor_entry.grid(row=1, column=1, padx=5, pady=(2, 10), sticky="w")

        ctk.CTkLabel(form_body, text="Prazo (DD-MM-YYYY)").grid(row=0, column=2, padx=5, sticky="w")
        self.meta_deadline_entry = ctk.CTkEntry(form_body, width=150)
        self.meta_deadline_entry.grid(row=1, column=2, padx=5, pady=(2, 10), sticky="w")

        ctk.CTkButton(form_body, text="Criar Meta", command=self.add_goal, width=120, fg_color="#1f6feb", hover_color="#388bfd").grid(row=1, column=3, padx=15, pady=(2, 10), sticky="w")


        # --- Card de Lista de Metas ---
        list_frame = ctk.CTkFrame(content_frame, fg_color=C["card"], corner_radius=12, border_width=1, border_color=C["border"])
        list_frame.pack(fill="both", expand=True)

        # Header Lista
        list_header = ctk.CTkFrame(list_frame, fg_color=C["card_hover"], height=40, corner_radius=12)
        list_header.pack(fill="x")
        ctk.CTkLabel(list_header, text="Meus Objetivos", font=("Roboto", 14, "bold"), text_color=C["text"]).pack(side="left", padx=15, pady=8)

        # Área da Tabela
        self.goal_list_frame = ctk.CTkScrollableFrame(list_frame, fg_color="transparent")
        self.goal_list_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Correção do Scroll do Mouse: Bind recursivo
        self._bind_mouse_wheel_to_all_custom(self.goal_list_frame, self.goal_list_frame)
        
        self.update_goal_list_ui() # Função auxiliar para renderizar a lista

    def update_goal_list_ui(self):
        # Verifica se a frame da lista existe antes de tentar atualizar
        if not hasattr(self, 'goal_list_frame'):
            return

        # Limpa widgets
        for widget in self.goal_list_frame.winfo_children():
            widget.destroy()

        # Cabeçalho da Tabela
        headers_frame = ctk.CTkFrame(self.goal_list_frame, fg_color=self.COLORS["header"], corner_radius=6)
        headers_frame.pack(fill="x", pady=(0, 4))
        _goal_weights  = [2, 2, 2, 2, 3, 1, 1]
        _goal_minsizes = [120, 120, 120, 110, 200, 80, 90]
        for ci, w in enumerate(_goal_weights):
            headers_frame.grid_columnconfigure(ci, weight=w, minsize=_goal_minsizes[ci], uniform="goal_col")

        headers = ["Meta", "Valor Alvo", "Valor Atual", "Prazo", "Progresso", "Status", "Ações"]
        for i, h in enumerate(headers):
            ctk.CTkLabel(headers_frame, text=h, font=("Roboto", 12, "bold"), text_color=self.COLORS["accent"], anchor="center").grid(row=0, column=i, sticky="ew", padx=10, pady=8)

        # Loading placeholder enquanto busca metas em background
        loading = ctk.CTkLabel(self.goal_list_frame, text="⏳ Carregando metas...", text_color="#aaa")
        loading.pack(pady=10)

        def _fetch_goals():
            return self.goal_controller.get_goals()

        def _render_goals(metas):
            if not self.goal_list_frame.winfo_exists():
                return
            if loading.winfo_exists():
                loading.destroy()

            if not metas:
                ctk.CTkLabel(self.goal_list_frame, text="Nenhuma meta ativa no momento.", text_color="#aaa").pack(pady=20)
                return

            for i, meta in enumerate(metas):
                self._render_goal_row(meta, i)

        self._run_db_async(_fetch_goals, _render_goals)

    def _render_goal_row(self, meta: dict, i: int):
        """Renderiza uma linha de meta na lista (chamada na thread da UI)."""
        if not self.goal_list_frame.winfo_exists():
            return

        row = ctk.CTkFrame(self.goal_list_frame, fg_color=self.COLORS["row_even"] if i % 2 == 0 else self.COLORS["row_odd"], corner_radius=5)
        row.pack(fill="x", pady=1)
        _goal_weights  = [2, 2, 2, 2, 3, 1, 1]
        _goal_minsizes = [120, 120, 120, 110, 200, 80, 90]
        for ci, w in enumerate(_goal_weights):
            row.grid_columnconfigure(ci, weight=w, minsize=_goal_minsizes[ci], uniform="goal_col")

        title = meta.get('title', 'Meta')
        valor_alvo = float(meta.get('target_amount', 0) or 0)
        valor_atual = float(meta.get('current_amount', 0) or 0)
        deadline_str = meta.get('deadline', '')
        status = meta.get('status', 'active')

        try:
            deadline = datetime.strptime(deadline_str, '%Y-%m-%d').strftime('%d-%m-%Y') if deadline_str else '-'
        except Exception:
            deadline = deadline_str or '-'

        progresso_val = (valor_atual / valor_alvo) if valor_alvo > 0 else 0
        pct_text = f"{progresso_val * 100:.0f}%"

        _px = 10
        ctk.CTkLabel(row, text=title, font=("Roboto", 12, "bold"), anchor="center").grid(row=0, column=0, sticky="ew", padx=_px, pady=9)
        ctk.CTkLabel(row, text=f"R$ {valor_alvo:,.2f}", font=("Roboto", 12), anchor="center").grid(row=0, column=1, sticky="ew", padx=_px)
        ctk.CTkLabel(row, text=f"R$ {valor_atual:,.2f}", font=("Roboto", 12), anchor="center").grid(row=0, column=2, sticky="ew", padx=_px)
        ctk.CTkLabel(row, text=deadline, font=("Roboto", 12), anchor="center").grid(row=0, column=3, sticky="ew", padx=_px)

        # Progresso: barra + percentual
        prog_frame = ctk.CTkFrame(row, fg_color="transparent")
        prog_frame.grid(row=0, column=4, sticky="ew", padx=_px)
        prog_frame.grid_columnconfigure(0, weight=1)
        p_bar = ctk.CTkProgressBar(prog_frame, height=10, corner_radius=5)
        p_bar.set(min(progresso_val, 1.0))
        p_bar.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkLabel(prog_frame, text=pct_text, font=("Roboto", 11), text_color="#aaa", width=40, anchor="center").grid(row=0, column=1)

        status_map = {"completed": ("#66bb6a", "CONCLUÍDA"), "cancelled": ("#ef5350", "CANCELADA"), "active": ("#ffa726", "ATIVA")}
        s_color, s_text = status_map.get(status, ("#ffa726", status.upper()))
        ctk.CTkLabel(row, text=s_text, font=("Roboto", 11, "bold"), text_color=s_color, anchor="center").grid(row=0, column=5, sticky="ew", padx=_px)

        # Reaplica binds de scroll nos novos widgets da meta
        self._bind_mouse_wheel_to_all_custom(row, self.goal_list_frame)

        actions_frame = ctk.CTkFrame(row, fg_color="transparent")
        actions_frame.grid(row=0, column=6, padx=_px)

        ctk.CTkButton(actions_frame, text="✏️", width=30, height=25, fg_color="#21262d", hover_color="#30363d",
                      command=lambda m=meta: self.edit_goal(m)).pack(side="left", padx=2)
        ctk.CTkButton(actions_frame, text="🗑️", width=30, height=25, fg_color="#6e2328", hover_color="#6e2328",
                      command=lambda m=meta: self.delete_goal(m)).pack(side="left", padx=2)
    
    def show_reports(self):
        self.clear_main_area()
        
        # Título
        title_label = ctk.CTkLabel(
            self.main_area,
            text="Relatorios",
            font=("Roboto", 24, "bold"),
            text_color=self.COLORS["text"]
        )
        title_label.pack(pady=20)
        
        # Opções de relatório
        self.create_report_options()
    
    def is_number(self, val):
        try:
            float(val)
            return True
        except Exception:
            return False

    # ------------------------------------------------------------------
<<<<<<< HEAD
=======
    # Background Prefetch & ML Training
    # ------------------------------------------------------------------
    def _prefetch_and_train_background(self):
        """Prefetch de dados comuns (aquece cache) + treino ML em background."""
        def _worker():
            try:
                # Aquece cache de transações, saldo e metas
                # REMOVIDO: Concorrência com show_dashboard() causa deadlock/Network Error no httpx
                # self.transaction_controller.get_transactions()
                # self.transaction_controller.get_balance()
                # self.goal_controller.get_goals()
                pass
            except Exception:
                pass
            try:
                results = self.ml_controller.train_models()
                self.logger_ml_results = results
            except Exception:
                pass
        threading.Thread(target=_worker, daemon=True).start()

    def _train_ml_background(self):
        """Treina todos os modelos ML em background thread."""
        def _train():
            try:
                results = self.ml_controller.train_models()
                self.logger_ml_results = results
            except Exception:
                pass
        threading.Thread(target=_train, daemon=True).start()

    def train_ml_with_feedback(self):
        """Treina ML e mostra resultado ao usuário."""
        from src.utils.message_utils import MessageUtils
        from src.utils.loading_utils import ConfirmationDialog
        C = ConfirmationDialog.C

        dialog, content = ConfirmationDialog.create_styled_toplevel(
            self, "Treinando Modelos de IA", width=460, height=320
        )

        status_label = ctk.CTkLabel(
            content, text="Treinando modelos com seus dados...",
            font=("Roboto", 13), text_color=C["text_sec"]
        )
        status_label.pack(pady=(8, 16))

        progress = ctk.CTkProgressBar(
            content, width=360, height=6,
            progress_color=C["accent"], corner_radius=3
        )
        progress.pack()
        progress.set(0)

        results_label = ctk.CTkLabel(
            content, text="", font=("Roboto", 12),
            text_color=C["text"], wraplength=380, justify="left"
        )
        results_label.pack(pady=(16, 8), fill="x")

        btn_frame = ctk.CTkFrame(content, fg_color="transparent")
        btn_frame.pack(fill="x", pady=(8, 0))

        close_btn = ctk.CTkButton(
            btn_frame, text="Fechar", font=("Roboto", 13, "bold"),
            width=140, height=38, corner_radius=8,
            fg_color=C["card_hover"], hover_color=C["border"],
            text_color=C["text_sec"], command=dialog.destroy, state="disabled"
        )
        close_btn.pack()

        def _train():
            try:
                results = self.ml_controller.train_models()
                self.after(0, lambda: _show_results(results))
            except Exception as e:
                self.after(0, lambda: _show_results({"error": str(e)}))

        def _show_results(results):
            progress.set(1.0)
            status_label.configure(text="Treinamento concluído!")

            lines = []
            model_names = {
                "spending": "Previsão de Gastos",
                "category": "Classificação de Categoria",
                "anomaly": "Detecção de Anomalias"
            }
            for key, name in model_names.items():
                if key in results:
                    r = results[key]
                    if "error" in r:
                        lines.append(f"⚠ {name}: {r['error']}")
                    else:
                        acc = r.get('accuracy', r.get('confidence', r.get('score', 0)))
                        samples = r.get('train_samples', r.get('samples', 0))
                        if acc:
                            lines.append(f"✓ {name}: {acc*100:.1f}% confiança ({samples} amostras)")
                        else:
                            lines.append(f"✓ {name}: treinado ({samples} amostras)")

            if "error" in results and not any(k in results for k in model_names):
                lines.append(f"✗ Erro: {results['error']}")

            results_label.configure(text="\n".join(lines) if lines else "Nenhum modelo treinado.")
            close_btn.configure(state="normal")

        # Animate progress
        def _animate(val=0):
            if val < 0.9 and dialog.winfo_exists():
                progress.set(val)
                dialog.after(200, lambda: _animate(val + 0.05))
        _animate()

        threading.Thread(target=_train, daemon=True).start()

    # ------------------------------------------------------------------
>>>>>>> 9cff582 (fix: improve cross-platform icon support, add OAuth port error handling, and resolve dashboard background task deadlocks)
    # Utilitário: executa função pesada em thread e atualiza UI via after
    # ------------------------------------------------------------------
    def _run_db_async(self, fetch_fn, callback_fn, loading_widget=None):
        """Executa fetch_fn em background e chama callback_fn(result) na thread da UI."""
        def _worker():
            try:
                result = fetch_fn()
            except Exception as exc:
                print(f"[{fetch_fn.__name__ if hasattr(fetch_fn, '__name__') else 'Worker'}] ERRO FATAL EM BACKGROUND: {exc}")
                import traceback
                traceback.print_exc()
                result = None
            finally:
                if loading_widget and loading_widget.winfo_exists():
                    self.after(0, loading_widget.destroy)
            self.after(0, lambda: callback_fn(result))

        threading.Thread(target=_worker, daemon=True).start()

    def create_summary_cards(self, summary=None, metas=None):
        C = self.COLORS
        if hasattr(self, 'cards_frame') and self.cards_frame.winfo_exists():
            self.cards_frame.destroy()

        self.cards_frame = ctk.CTkFrame(self.main_area, fg_color="transparent")
        self.cards_frame.pack(pady=(10, 20), padx=20, fill="both")

        from src.views.components.modern_card import ModernInfoCard
        self.cards_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        # --- Dados Otimizados ---
        if summary is None:
            summary = self.transaction_controller.get_dashboard_summary()
        if metas is None:
            metas = self.goal_controller.get_goals()

<<<<<<< HEAD
        saldo = summary['balance']
        receitas = summary['income']
        despesas = summary['expense']
        investimentos = summary['investment']
=======
        receitas = sum(float(t.get('amount', 0) or 0) for t in transacoes if t.get('type') == 'income')
        despesas = sum(float(t.get('amount', 0) or 0) for t in transacoes if t.get('type') == 'expense')
        investimentos = sum(float(t.get('amount', 0) or 0) for t in transacoes if t.get('type') == 'investment')

        ml_prediction = ml_prediction or {}
        prev_gastos = ml_prediction.get('predicted_total', 0)
        prev_conf = ml_prediction.get('confidence', 0)
>>>>>>> 9cff582 (fix: improve cross-platform icon support, add OAuth port error handling, and resolve dashboard background task deadlocks)

        # ═══════════════════════════════════════════════
        # LINHA 1 — Cards financeiros
        # ═══════════════════════════════════════════════
        card_data = [
            ("Saldo Total",  f"R$ {saldo:,.2f}",         "💰", C["card"], C["accent"]),
            ("Receitas",     f"R$ {receitas:,.2f}",       "📈", C["card"], C["success"]),
            ("Despesas",     f"R$ {despesas:,.2f}",       "📉", C["card"], C["danger"]),
            ("Investido",    f"R$ {investimentos:,.2f}",  "📊", C["card"], C["warning"]),
        ]

        for i, (titulo, valor, icon, bg, txt_color) in enumerate(card_data):
            card = ModernInfoCard(
                self.cards_frame, title=titulo, value=valor,
                icon=icon, color=bg, text_color=txt_color, height=120
            )
            card.grid(row=0, column=i, padx=6, pady=(0, 12), sticky="nsew")

        # ═══════════════════════════════════════════════
        # LINHA 2 — Previsão ML + Dica Financeira
        # ═══════════════════════════════════════════════
        row2 = ctk.CTkFrame(self.cards_frame, fg_color="transparent")
        row2.grid(row=1, column=0, columnspan=4, sticky="ew", pady=(0, 12))
        row2.grid_columnconfigure(0, weight=3)
        row2.grid_columnconfigure(1, weight=2)

        # -- Previsão Inteligente (Placeholder para update async) --
        ml_frame = ctk.CTkFrame(row2, fg_color=C["card"], corner_radius=12, border_width=1, border_color=C["border"])
        ml_frame.grid(row=0, column=0, padx=(6, 6), sticky="nsew")

        ml_inner = ctk.CTkFrame(ml_frame, fg_color="transparent")
        ml_inner.pack(fill="both", padx=20, pady=16)

        ctk.CTkLabel(ml_inner, text="Previsao Inteligente",
                     font=("Roboto", 14, "bold"), text_color=C["purple"]).pack(anchor="w")
        
        self._ml_val_lbl = ctk.CTkLabel(ml_inner, text="Calculando...",
                     font=("Roboto", 26, "bold"), text_color=C["text"])
        self._ml_val_lbl.pack(anchor="w", pady=(6, 2))
        
        ctk.CTkLabel(ml_inner, text="Gasto previsto para os proximos 30 dias",
                     font=("Roboto", 11), text_color=C["text_muted"]).pack(anchor="w")

        conf_row = ctk.CTkFrame(ml_inner, fg_color="transparent")
        conf_row.pack(fill="x", pady=(12, 0))
        ctk.CTkLabel(conf_row, text="Confianca", font=("Roboto", 11), text_color=C["text_muted"]).pack(side="left")
        
        self._ml_conf_bar = ctk.CTkProgressBar(conf_row, height=6, progress_color=C["purple"],
                                       fg_color=C["border"], corner_radius=3)
        self._ml_conf_bar.set(0)
        self._ml_conf_bar.pack(side="left", fill="x", expand=True, padx=10)
        
        self._ml_conf_pct = ctk.CTkLabel(conf_row, text="-%", font=("Roboto", 11, "bold"),
                     text_color=C["purple"])
        self._ml_conf_pct.pack(side="left")

        # -- Dica Financeira --
        tip_frame = ctk.CTkFrame(row2, fg_color=C["card"], corner_radius=12, border_width=1, border_color=C["border"])
        tip_frame.grid(row=0, column=1, padx=(6, 6), sticky="nsew")

        tip_inner = ctk.CTkFrame(tip_frame, fg_color="transparent")
        tip_inner.pack(fill="both", padx=20, pady=16)

        ctk.CTkLabel(tip_inner, text="Dica Financeira",
                     font=("Roboto", 14, "bold"), text_color=C["warning"]).pack(anchor="w")

        if receitas > 0 and despesas / receitas > 0.8:
            dica = "Atencao! Suas despesas representam mais de 80% da sua renda. Revise seus gastos."
            dica_cor = C["danger"]
        elif receitas > 0 and despesas / receitas < 0.5:
            dica = "Otimo! Seus gastos estao abaixo de 50% da renda. Continue assim!"
            dica_cor = C["success"]
        else:
            dica = "Mantenha seus gastos essenciais abaixo de 50% da renda para uma saude financeira estavel."
            dica_cor = C["text"]

        ctk.CTkLabel(tip_inner, text=dica, font=("Roboto", 13), text_color=dica_cor,
                     wraplength=280).pack(anchor="w", pady=(10, 0))

        if receitas > 0:
            pct_gasto = (despesas / receitas) * 100
            summary_frame = ctk.CTkFrame(tip_inner, fg_color="transparent")
            summary_frame.pack(fill="x", pady=(12, 0))
            ctk.CTkLabel(summary_frame, text="Gastos/Renda", font=("Roboto", 11), text_color=C["text_muted"]).pack(side="left")
            pct_color = C["success"] if pct_gasto < 50 else C["warning"] if pct_gasto < 80 else C["danger"]
            pct_bar = ctk.CTkProgressBar(summary_frame, height=6, progress_color=pct_color,
                                          fg_color=C["border"], corner_radius=3)
            pct_bar.set(min(pct_gasto / 100, 1.0))
            pct_bar.pack(side="left", fill="x", expand=True, padx=10)
            ctk.CTkLabel(summary_frame, text=f"{pct_gasto:.0f}%", font=("Roboto", 11, "bold"),
                         text_color=pct_color).pack(side="left")

        # ═══════════════════════════════════════════════
        # LINHA 3 — Progresso das Metas
        # ═══════════════════════════════════════════════
        goals_frame = ctk.CTkFrame(self.cards_frame, fg_color=C["card"], corner_radius=12, border_width=1, border_color=C["border"])
        goals_frame.grid(row=2, column=0, columnspan=4, padx=6, pady=(0, 12), sticky="nsew")

        goals_inner = ctk.CTkFrame(goals_frame, fg_color="transparent")
        goals_inner.pack(fill="both", padx=20, pady=16)

        ctk.CTkLabel(goals_inner, text="Progresso das Metas",
                     font=("Roboto", 16, "bold"), text_color=C["text"]).pack(anchor="w", pady=(0, 12))

        if metas:
            h_frame = ctk.CTkFrame(goals_inner, fg_color="transparent")
            h_frame.pack(fill="x", pady=(0, 6))
            _gw = [2, 2, 2, 4, 1]
            for ci, w in enumerate(_gw):
                h_frame.grid_columnconfigure(ci, weight=w, uniform="dash_goal")
            for ci, txt in enumerate(["Meta", "Valor Alvo", "Valor Atual", "Progresso", "Status"]):
                ctk.CTkLabel(h_frame, text=txt, font=("Roboto", 11, "bold"), text_color=C["accent"],
                             anchor="center").grid(row=0, column=ci, sticky="ew", padx=6)

            for idx, meta in enumerate(metas[:5]):
                r_frame = ctk.CTkFrame(goals_inner, fg_color=C["card_hover"] if idx % 2 == 0 else "transparent", corner_radius=6)
                r_frame.pack(fill="x", pady=1)
                for ci, w in enumerate(_gw):
                    r_frame.grid_columnconfigure(ci, weight=w, uniform="dash_goal")

                title = meta.get('title', 'Meta')
                target = float(meta.get('target_amount', 0) or 0)
                current = float(meta.get('current_amount', 0) or 0)
                status = meta.get('status', 'active')
                prog_val = (current / target) if target > 0 else 0

                _px = 6
                ctk.CTkLabel(r_frame, text=title, font=("Roboto", 12, "bold"), text_color=C["text"], anchor="center").grid(
                    row=0, column=0, sticky="ew", padx=_px, pady=8)
                ctk.CTkLabel(r_frame, text=f"R$ {target:,.2f}", font=("Roboto", 12), text_color=C["text_sec"], anchor="center").grid(
                    row=0, column=1, sticky="ew", padx=_px)
                ctk.CTkLabel(r_frame, text=f"R$ {current:,.2f}", font=("Roboto", 12), text_color=C["text_sec"], anchor="center").grid(
                    row=0, column=2, sticky="ew", padx=_px)

                prog_container = ctk.CTkFrame(r_frame, fg_color="transparent")
                prog_container.grid(row=0, column=3, sticky="ew", padx=_px)
                prog_container.grid_columnconfigure(0, weight=1)
                p_bar = ctk.CTkProgressBar(prog_container, height=8, corner_radius=4,
                                            progress_color=C["accent"], fg_color=C["border"])
                p_bar.set(min(prog_val, 1.0))
                p_bar.grid(row=0, column=0, sticky="ew", padx=(0, 6))
                ctk.CTkLabel(prog_container, text=f"{prog_val*100:.0f}%", font=("Roboto", 10),
                             text_color=C["text_sec"], width=36, anchor="center").grid(row=0, column=1)

                _STATUS_MAP = {"active": ("Ativa", C["warning"]), "completed": ("Concluida", C["success"]), "cancelled": ("Cancelada", C["danger"])}
                s_text, s_color = _STATUS_MAP.get(status, (status.capitalize(), C["warning"]))
                ctk.CTkLabel(r_frame, text=s_text, font=("Roboto", 11, "bold"), text_color=s_color,
                             anchor="center").grid(row=0, column=4, sticky="ew", padx=_px)
        else:
            empty = ctk.CTkFrame(goals_inner, fg_color="transparent")
            empty.pack(pady=20)
            ctk.CTkLabel(empty, text="Nenhuma meta definida", font=("Roboto", 14), text_color=C["text_muted"]).pack()
            ctk.CTkLabel(empty, text="Crie metas na aba Metas para acompanhar seu progresso aqui.",
                         font=("Roboto", 12), text_color=C["text_muted"]).pack(pady=(4, 0))


    def create_charts(self, transacoes=None):
        # Limpa área de gráficos se já existir
        if hasattr(self, 'chart_frame'):
            self.chart_frame.destroy()
        C = self.COLORS
        self.chart_frame = ctk.CTkFrame(self.main_area, fg_color=C["card"], corner_radius=12, border_width=1, border_color=C["border"])
        self.chart_frame.pack(pady=(0, 10), padx=26, fill="both", expand=True)

        # Usa o ChartGenerator para criar os gráficos
        from src.utils.chart_generator import ChartGenerator
        if transacoes is None:
            transacoes = self.transaction_controller.get_transactions()
        chart_gen = ChartGenerator()
        chart_gen.create_monthly_charts(transacoes, self.chart_frame)
    
    def create_report_options(self):
        from src.views.components.action_card import ModernActionCard

        # Container principal com Grid
        options_frame = ctk.CTkFrame(self.main_area, fg_color="transparent")
        options_frame.pack(pady=20, padx=20, fill="both", expand=True)
        
        options_frame.grid_columnconfigure((0, 1, 2), weight=1)
        options_frame.grid_rowconfigure((0, 1), weight=0)

        # --- Seção 1: Relatórios PDF ---
        ctk.CTkLabel(options_frame, text="Documentos & Relatórios", font=("Outfit", 18, "bold"), text_color="#fff").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 20))

        # Card Transações
        card_trans = ModernActionCard(
            options_frame,
            title="Relatório de Transações",
            description="Gere um PDF detalhado com todas as suas movimentações recentes.",
            icon="📄",
            command=self.generate_transaction_report,
            height=200
        )
        card_trans.grid(row=1, column=0, padx=10, pady=10, sticky="ew")

        # Card Metas
        card_goals = ModernActionCard(
            options_frame,
            title="Progresso de Metas",
            description=" Visualize o status e projeção futura de seus objetivos financeiros.",
            icon="🎯",
            command=self.generate_goal_report,
            height=200
        )
        card_goals.grid(row=1, column=1, padx=10, pady=10, sticky="ew")
        
        # --- Seção 2: Dados e Backup ---
        ctk.CTkLabel(options_frame, text="Gerenciamento de Dados", font=("Outfit", 18, "bold"), text_color="#fff").grid(row=2, column=0, columnspan=3, sticky="w", pady=(30, 20))

        # Exportar CSV
        card_exp_csv = ModernActionCard(
            options_frame,
            title="Exportar CSV",
            description="Baixe seus dados em formato CSV compatível com Excel.",
            icon="📊",
            command=self.export_transactions_csv,
            height=180
        )
        card_exp_csv.grid(row=3, column=0, padx=10, pady=10, sticky="ew")

        # Importar CSV
        card_imp_csv = ModernActionCard(
            options_frame,
            title="Importar CSV",
            description="Carregue transações de outros bancos ou planilhas.",
            icon="📥",
            command=self.import_transactions_csv,
            height=180
        )
        card_imp_csv.grid(row=3, column=1, padx=10, pady=10, sticky="ew")

        # Backup JSON
        card_backup = ModernActionCard(
            options_frame,
            title="Backup Completo",
            description="Salve uma cópia de segurança de todos os seus dados.",
            icon="💾",
            command=self.export_all_data_json,
            height=180
        )
        card_backup.grid(row=3, column=2, padx=10, pady=10, sticky="ew")

    def add_transaction(self):
        tipo = tipo_para_en(self.tipo_var.get())
        categoria = self.categoria_var.get()
        subcategoria = self.subcategoria_entry.get()
        valor = self.valor_entry.get()
        descricao = self.desc_entry.get()
        data = self.data_entry.get()

        # Validação simples
        if not categoria or not valor or not data:
            self.show_trans_error("Preencha todos os campos obrigatórios!")
            return
        try:
            valor = float(valor)
        except ValueError:
            self.show_trans_error("Valor inválido!")
            return

        # Validação do valor usando ValidationUtils
        from src.utils.message_utils import ValidationUtils
        is_valid, message = ValidationUtils.validate_positive_number(valor)
        if not is_valid:
            self.show_trans_error(message)
            return

        # Converte data DD-MM-YYYY para YYYY-MM-DD para o BD
        data_iso = parse_date_display_to_iso(data)
        if not data_iso:
            self.show_trans_error("Formato de data inválido! Use DD-MM-YYYY.")
            return

        # Adiciona transação
        if self.transaction_controller.add_transaction(tipo, categoria, valor, descricao, data_iso, subcategoria):
            from src.utils.message_utils import MessageUtils
            MessageUtils.show_success(self.main_area, "Transação adicionada com sucesso!")
            self.categoria_var.set(self.categorias_receita[0])
            self.subcategoria_entry.delete(0, 'end')
            self.valor_entry.delete(0, 'end')
            self.desc_entry.delete(0, 'end')
            self.data_entry.delete(0, 'end')
            self.data_entry.insert(0, get_current_date_display())
            self.update_transaction_list()
            # Atualiza dashboard se visível
            if hasattr(self, 'cards_frame') and self.cards_frame.winfo_exists():
                self.create_summary_cards()
            if hasattr(self, 'chart_frame') and self.chart_frame.winfo_exists():
                self.create_charts()
        else:
            self.show_trans_error("Erro ao adicionar transação!")

    def show_trans_error(self, msg):
        # Mensagem de erro na tabela de transações usando grid
        if self.closed:
            return
        error_label = ctk.CTkLabel(self.trans_list_frame, text=msg, text_color="#ff4444", font=("Roboto", 12))
        # Usa pack para não misturar gerenciadores de geometria no mesmo pai
        error_label.pack(fill="x", pady=5)
        def safe_destroy():
            if not self.closed:
                error_label.destroy()
        self.trans_list_frame.after(3000, safe_destroy)

    def edit_transaction(self, trans):
        if not trans:
            self.show_trans_error("Transação não encontrada!")
            return
        # Cria popup de edição
        edit_win = ctk.CTkToplevel(self)
        edit_win.title("Editar Transação")
        edit_win.geometry("600x350")
        edit_win.grab_set()

        # Helper para evitar KeyError
        def get_val(key, default=""):
            return trans.get(key, default) or default

        # Campos
        ctk.CTkLabel(edit_win, text="Tipo:").grid(row=0, column=0, padx=10, pady=10, sticky="e")
        tipo_var = ctk.StringVar(value=tipo_para_pt(get_val('type')).lower())
        tipo_combo = ctk.CTkComboBox(edit_win, values=["receita", "despesa", "investimento"], variable=tipo_var, width=120)
        tipo_combo.grid(row=0, column=1, padx=5, pady=10, sticky="w")

        ctk.CTkLabel(edit_win, text="Categoria:").grid(row=1, column=0, padx=10, pady=10, sticky="e")
        categoria_var = ctk.StringVar(value=get_val('category'))
        categoria_combo = ctk.CTkComboBox(edit_win, values=self.categorias_receita+self.categorias_despesa+self.categorias_investimento, variable=categoria_var, width=120)
        categoria_combo.grid(row=1, column=1, padx=5, pady=10, sticky="w")

        ctk.CTkLabel(edit_win, text="Subcategoria:").grid(row=2, column=0, padx=10, pady=10, sticky="e")
        subcategoria_entry = ctk.CTkEntry(edit_win, width=120)
        subcategoria_entry.insert(0, get_val('subcategory'))
        subcategoria_entry.grid(row=2, column=1, padx=5, pady=10, sticky="w")

        ctk.CTkLabel(edit_win, text="Valor:").grid(row=3, column=0, padx=10, pady=10, sticky="e")
        valor_entry = ctk.CTkEntry(edit_win, width=120)
        valor_entry.insert(0, str(get_val('amount', 0)))
        valor_entry.grid(row=3, column=1, padx=5, pady=10, sticky="w")

        ctk.CTkLabel(edit_win, text="Descrição:").grid(row=4, column=0, padx=10, pady=10, sticky="e")
        desc_entry = ctk.CTkEntry(edit_win, width=250)
        desc_entry.insert(0, get_val('description'))
        desc_entry.grid(row=4, column=1, padx=5, pady=10, sticky="w")

        ctk.CTkLabel(edit_win, text="Data (DD-MM-YYYY):").grid(row=5, column=0, padx=10, pady=10, sticky="e")
        data_entry = ctk.CTkEntry(edit_win, width=120)
        # Converte data para DD-MM-YYYY para exibição
        data_display = parse_iso_to_display(get_val('date'))
        data_entry.insert(0, data_display)
        data_entry.grid(row=5, column=1, padx=5, pady=10, sticky="w")

        def salvar_edicao():
            tipo_db = tipo_para_en(tipo_var.get())
            try:
                valor = float(valor_entry.get())
            except ValueError:
                self.show_trans_error("Valor inválido!")
                return
            
            # Validação do valor usando ValidationUtils
            from src.utils.message_utils import ValidationUtils
            is_valid, message = ValidationUtils.validate_positive_number(valor)
            if not is_valid:
                self.show_trans_error(message)
                return
            
            # Converte data DD-MM-YYYY para YYYY-MM-DD
            data_iso = parse_date_display_to_iso(data_entry.get())
            if not data_iso:
                self.show_trans_error("Formato de data inválido! Use DD-MM-YYYY.")
                return
                
            ok = self.transaction_controller.update_transaction(
                get_val('id'), tipo_db, categoria_var.get(), subcategoria_entry.get(), valor, desc_entry.get(), data_iso
            )
            if ok:
                from src.utils.message_utils import MessageUtils
                MessageUtils.show_success(self.main_area, "Transação atualizada com sucesso!")
                edit_win.destroy()
                self.update_transaction_list()
                # Atualiza dashboard se visível
                if hasattr(self, 'cards_frame') and self.cards_frame.winfo_exists():
                    self.create_summary_cards()
                if hasattr(self, 'chart_frame') and self.chart_frame.winfo_exists():
                    self.create_charts()
            else:
                self.show_trans_error("Erro ao atualizar transação!")

        salvar_btn = ctk.CTkButton(edit_win, text="Salvar", command=salvar_edicao, width=100)
        salvar_btn.grid(row=6, column=0, columnspan=2, pady=20)

    def delete_transaction(self, trans_id):
        from src.utils.message_utils import MessageUtils
        from src.utils.loading_utils import ConfirmationDialog
        
        # Busca dados da transação para mostrar na confirmação
        transactions = self.transaction_controller.get_transactions()
        trans = next((t for t in transactions if t.get('id') == trans_id), None)
        
        if not trans:
            MessageUtils.show_error(self.main_area, "Transação não encontrada!")
            return
        
        # Confirmação antes de excluir
        desc_text = trans.get('description') or trans.get('category', 'Transação')
        amount_text = trans.get('amount', 0)
        trans_desc = f"{desc_text} - R$ {amount_text:.2f}"
        if not ConfirmationDialog.show(self, "Confirmar Exclusão", 
                                     f"Tem certeza que deseja excluir a transação '{trans_desc}'?"):
            return
        
        # Excluir transação
        if self.transaction_controller.delete_transaction(trans_id):
            MessageUtils.show_success(self.main_area, "Transação excluída com sucesso!")
            self.update_transaction_list()
            # Atualiza dashboard se visível
            if hasattr(self, 'cards_frame') and self.cards_frame.winfo_exists():
                self.create_summary_cards()
            if hasattr(self, 'chart_frame') and self.chart_frame.winfo_exists():
                self.create_charts()
        else:
            self.show_trans_error("Erro ao excluir transação!")

    def update_categoria_options(self, *args):
        from src.controllers.category_controller import CategoryController
        
        tipo = self.tipo_var.get()
        tipo_en = tipo_para_en(tipo)
        
        # Busca categorias do banco de dados
        category_controller = CategoryController(self.user)
        categories = category_controller.get_categories(tipo_en)
        
        self.categoria_combo.configure(values=categories)
        if categories:
            self.categoria_var.set(categories[0])
    
    def add_custom_category(self):
        """Adiciona uma nova categoria personalizada"""
        from src.controllers.category_controller import CategoryController
        from src.utils.message_utils import MessageUtils
        
        # Janela para adicionar categoria
        cat_win = ctk.CTkToplevel(self)
        cat_win.title("Nova Categoria")
        cat_win.geometry("400x200")
        cat_win.grab_set()
        
        ctk.CTkLabel(cat_win, text="Adicionar Nova Categoria", font=("Roboto", 16, "bold")).pack(pady=20)
        
        # Campo de nome da categoria
        ctk.CTkLabel(cat_win, text="Nome da categoria:").pack(pady=10)
        cat_entry = ctk.CTkEntry(cat_win, width=200)
        cat_entry.pack(pady=5)
        
        def salvar_categoria():
            nome = cat_entry.get().strip()
            if not nome:
                MessageUtils.show_error(cat_win, "Digite um nome para a categoria!")
                return
            
            tipo = self.tipo_var.get()
            tipo_en = tipo_para_en(tipo)
            
            category_controller = CategoryController(self.user)
            if category_controller.add_custom_category(tipo_en, nome):
                MessageUtils.show_success(cat_win, "Categoria adicionada com sucesso!")
                # Atualiza lista de categorias
                self.update_categoria_options()
                cat_win.destroy()
            else:
                MessageUtils.show_error(cat_win, "Categoria já existe!")
        
        ctk.CTkButton(cat_win, text="Salvar", command=salvar_categoria, width=100).pack(pady=20)

    def add_goal(self):
        from src.utils.message_utils import MessageUtils, ValidationUtils
        
        nome = self.meta_nome_entry.get()
        valor_alvo = self.meta_valor_entry.get()
        deadline = self.meta_deadline_entry.get()

        if not nome or not valor_alvo or not deadline:
            MessageUtils.show_error(self.main_area, "Preencha todos os campos!")
            return

        # Validação do valor
        is_valid, message = ValidationUtils.validate_positive_number(valor_alvo)
        if not is_valid:
            MessageUtils.show_error(self.main_area, message)
            return
        
        valor_alvo = float(valor_alvo)

        # Validação do formato de data (DD-MM-YYYY) e conversão para ISO
        prazo_convertido = parse_date_display_to_iso(deadline)
        if not prazo_convertido:
            MessageUtils.show_error(self.main_area, "Prazo inválido! Use o formato DD-MM-YYYY.")
            return

        # Adiciona a meta (usa assinatura do controller: title, target_amount, deadline)
        if self.goal_controller.add_goal(nome, valor_alvo, prazo_convertido):
            MessageUtils.show_success(self.main_area, "Meta adicionada com sucesso!")
            # Limpa os campos
            self.meta_nome_entry.delete(0, 'end')
            self.meta_valor_entry.delete(0, 'end')
            self.meta_deadline_entry.delete(0, 'end')
            self.show_goals()
        else:
            MessageUtils.show_error(self.main_area, "Erro ao adicionar meta!")

    def delete_goal(self, meta):
        """Exclui uma meta."""
        from src.utils.message_utils import MessageUtils
        from src.utils.loading_utils import ConfirmationDialog
        
        # Confirmação antes de excluir
        nome_meta = meta.get('title', 'Meta')
        if not ConfirmationDialog.show(self, "Confirmar Exclusão", 
                                     f"Tem certeza que deseja excluir a meta '{nome_meta}'?"):
            return
        
        meta_id = meta.get('id')
        if self.goal_controller.delete_goal(meta_id):
            MessageUtils.show_success(self.main_area, "Meta excluída com sucesso!")
            self.show_goals()  # Atualiza a lista de metas após a exclusão
        else:
            MessageUtils.show_error(self.main_area, "Erro ao excluir meta!")

    def edit_goal(self, meta):
        """Abre um layout para editar uma meta."""
        edit_win = ctk.CTkToplevel(self) 
        edit_win.title("Editar Meta")
        edit_win.geometry("400x300")
        edit_win.grab_set()

        # Campos
        ctk.CTkLabel(edit_win, text="Nome da Meta:", font=("Roboto", 12)).pack(pady=5)
        nome_entry = ctk.CTkEntry(edit_win, width=300)
        nome_entry.insert(0, meta.get('title', ''))
        nome_entry.pack(pady=5)

        ctk.CTkLabel(edit_win, text="Valor Alvo:", font=("Roboto", 12)).pack(pady=5)
        valor_entry = ctk.CTkEntry(edit_win, width=300)
        valor_entry.insert(0, str(meta.get('target_amount', 0)))
        valor_entry.pack(pady=5)

        ctk.CTkLabel(edit_win, text="Prazo (DD-MM-YYYY):", font=("Roboto", 12)).pack(pady=5)
        prazo_entry = ctk.CTkEntry(edit_win, width=300)
        # Converte o prazo para o formato DD-MM-YYYY
        
        deadline_iso = meta.get('deadline', '')
        prazo_formatado = parse_iso_to_display(deadline_iso)
        prazo_entry.insert(0, prazo_formatado)
        prazo_entry.pack(pady=5)

        def salvar_edicao():
            from src.utils.message_utils import MessageUtils
            nome = nome_entry.get()
            valor_alvo = valor_entry.get()
            prazo = prazo_entry.get()

            if not nome or not valor_alvo or not prazo:
                MessageUtils.show_error(edit_win, "Preencha todos os campos!")
                return

            try:
                valor_alvo = float(valor_alvo)
            except ValueError:
                MessageUtils.show_error(edit_win, "Valor inválido! Insira um número válido.")
                return

            # Converte o prazo para o formato YYYY-MM-DD antes de salvar
            prazo_convertido = parse_date_display_to_iso(prazo)
            if not prazo_convertido:
                MessageUtils.show_error(edit_win, "Prazo inválido! Use o formato DD-MM-YYYY.")
                return

            meta_id = meta.get('id')
            if self.goal_controller.update_goal(meta_id, nome, valor_alvo, prazo_convertido):
                MessageUtils.show_success(self.main_area, "Meta atualizada com sucesso!")
                edit_win.destroy()
                self.show_goals()
            else:
                MessageUtils.show_error(self.main_area, "Erro ao atualizar meta!")

        salvar_btn = ctk.CTkButton(edit_win, text="Salvar", command=salvar_edicao, width=100)
        salvar_btn.pack(pady=20)

    def generate_transaction_report(self):
        """Gera relatório PDF de transações com seleção de período"""
        from tkinter import filedialog, messagebox
        from src.utils.pdf_generator import PDFGenerator
        import os
        
        # Janela de seleção de período
        period_win = ctk.CTkToplevel(self)
        period_win.title("Período do Relatório")
        period_win.geometry("400x200")
        period_win.grab_set()
        
        ctk.CTkLabel(period_win, text="Selecione o período:", font=("Roboto", 14, "bold")).pack(pady=10)
        
        # Frame para datas
        date_frame = ctk.CTkFrame(period_win, fg_color="transparent")
        date_frame.pack(pady=10, padx=20, fill="x")
        
        ctk.CTkLabel(date_frame, text="Data inicial (DD-MM-YYYY):").pack(anchor="w")
        start_date_entry = ctk.CTkEntry(date_frame, width=200)
        start_date_entry.pack(pady=5, anchor="w")
        
        ctk.CTkLabel(date_frame, text="Data final (DD-MM-YYYY):").pack(anchor="w")
        end_date_entry = ctk.CTkEntry(date_frame, width=200)
        end_date_entry.pack(pady=5, anchor="w")
        
        def generate_report():
            start_date = start_date_entry.get()
            end_date = end_date_entry.get()
            
            if not start_date or not end_date:
                messagebox.showerror("Erro", "Preencha ambas as datas!")
                return
                
            # Converte datas para formato do BD
            start_iso = parse_date_display_to_iso(start_date)
            end_iso = parse_date_display_to_iso(end_date)
            if not start_iso or not end_iso:
                messagebox.showerror("Erro", "Formato de data inválido! Use DD-MM-YYYY.")
                return
            
            # Seleciona local de salvamento
            filename = filedialog.asksaveasfilename(
                defaultextension=".pdf",
                filetypes=[("PDF files", "*.pdf")],
                title="Salvar relatório como..."
            )
            
            if not filename:
                return
                
            try:
                from src.utils.loading_utils import LoadingManager
                
                # Mostra loading
                loading_manager = LoadingManager(period_win)
                loading_manager.show_loading("Gerando relatório...")
                
                # Busca transações do período
                transactions = self.transaction_controller.get_transactions(
                    start_date=start_iso,
                    end_date=end_iso
                )
                
                # Gera PDF
                pdf_gen = PDFGenerator(self.user)
                pdf_gen.generate_financial_report(transactions, [], filename)
                
                # Esconde loading e mostra sucesso
                loading_manager.hide_loading()
                messagebox.showinfo("Sucesso", f"Relatório salvo em:\n{filename}")
                period_win.destroy()
                
            except Exception as e:
                if 'loading_manager' in locals():
                    loading_manager.hide_loading()
                messagebox.showerror("Erro", f"Erro ao gerar relatório:\n{str(e)}")
        
        ctk.CTkButton(period_win, text="Gerar Relatório", command=generate_report, width=150).pack(pady=20)

    def generate_goal_report(self):
        """Gera relatório PDF de metas"""
        from tkinter import filedialog, messagebox
        from src.utils.pdf_generator import PDFGenerator
        import os
        
        # Seleciona local de salvamento
        filename = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
            title="Salvar relatório de metas como..."
        )
        
        if not filename:
            return
            
        try:
            from src.utils.loading_utils import LoadingManager
            
            # Mostra loading
            loading_manager = LoadingManager(self)
            loading_manager.show_loading("Gerando relatório de metas...")
            
            # Busca todas as metas
            goals = self.goal_controller.get_goals()
            
            # Gera PDF (sem transações, só metas)
            pdf_gen = PDFGenerator(self.user)
            pdf_gen.generate_financial_report([], goals, filename)
            
            # Esconde loading e mostra sucesso
            loading_manager.hide_loading()
            messagebox.showinfo("Sucesso", f"Relatório de metas salvo em:\n{filename}")
            
        except Exception as e:
            if 'loading_manager' in locals():
                loading_manager.hide_loading()
            messagebox.showerror("Erro", f"Erro ao gerar relatório:\n{str(e)}")

    def export_transactions_csv(self):
        """Exporta transações para CSV"""
        from src.utils.data_import_export import DataImportExport
        
        data_export = DataImportExport(self.transaction_controller, self.goal_controller, self.user)
        if data_export.export_transactions_csv(self):
            # Atualiza lista se visível
            if hasattr(self, 'trans_list_frame') and self.trans_list_frame.winfo_exists():
                self.update_transaction_list()

    def import_transactions_csv(self):
        """Importa transações de CSV"""
        from src.utils.data_import_export import DataImportExport
        
        data_import = DataImportExport(self.transaction_controller, self.goal_controller, self.user)
        if data_import.import_transactions_csv(self):
            # Atualiza lista e dashboard se visível
            if hasattr(self, 'trans_list_frame') and self.trans_list_frame.winfo_exists():
                self.update_transaction_list()
            if hasattr(self, 'cards_frame') and self.cards_frame.winfo_exists():
                self.create_summary_cards()
            if hasattr(self, 'chart_frame') and self.chart_frame.winfo_exists():
                self.create_charts()

    def export_all_data_json(self):
        """Exporta todos os dados para JSON"""
        from src.utils.data_import_export import DataImportExport
        
        data_export = DataImportExport(self.transaction_controller, self.goal_controller, self.user)
        data_export.export_all_data_json(self)

    def send_chat_message(self):
        user_input = self.chat_input.get()
        if not user_input.strip():
            return
            
        # Adiciona mensagem do usuário
        self._add_chat_message("Você", user_input, "user")
        self.chat_input.delete(0, 'end')
        
        # Tenta processar como comando local primeiro
        if self._process_local_command(user_input):
            return

        # Inicia thread para processar resposta via API
        threading.Thread(target=self._get_bot_response, args=(user_input,)).start()

    def _process_local_command(self, text):
        """Processa comandos simples via Regex para quando a IA não estiver disponível"""
        import re
        from datetime import datetime
        
        text = text.lower()
        
        # Padrão: (gastei/recebi/investi) (R$)? (valor) (em/no/na)? (categoria/descrição)
        match = re.search(r'(gastei|paguei|recebi|investi)\s+(?:r\$)?\s*([\d,.]+)\s*(?:em|no|na|com)?\s*(.*)', text)
        
        if match:
            acao, valor_str, descricao = match.groups()
            
            # Converte valor
            try:
                valor = float(valor_str.replace(',', '.'))
            except ValueError:
                self._add_chat_message("FinBot", "Não entendi o valor. Use formato 00.00", "error")
                return True
                
            # Determina Tipo e Categoria sugerida
            if acao in ['gastei', 'paguei']:
                start_msg = "💸 Registrando despesa..."
                tipo = "despesa"
                cat_padrao = "Outros"
                if any(x in descricao for x in ['almoço', 'jantar', 'comida', 'mercado']): cat_padrao = "Alimentação"
                elif any(x in descricao for x in ['uber', 'gasolina', 'onibus']): cat_padrao = "Transporte"
            elif acao in ['recebi', 'ganhei']:
                start_msg = "💰 Registrando receita..."
                tipo = "receita"
                cat_padrao = "Outros"
                if 'salário' in descricao: cat_padrao = "Salário"
            elif acao in ['investi', 'apliquei']:
                start_msg = "📈 Registrando investimento..."
                tipo = "investimento"
                cat_padrao = "Outros"
            else:
                 tipo = "despesa"
                 cat_padrao = "Outros"
                 start_msg = "💸 Registrando..."
            
            self._add_chat_message("FinBot", start_msg)
            
            # Mapeamento para inglês (base de dados)
            tipo_map = {"receita": "income", "despesa": "expense", "investimento": "investment"}
            tipo_en = tipo_map.get(tipo, "expense")

            try:
                self.transaction_controller.add_transaction(
                    description=descricao.capitalize() if descricao else "Nova Transação",
                    amount=valor,
                    date=datetime.now().strftime('%Y-%m-%d'),
                    type=tipo_en,
                    category=cat_padrao,
                    subcategory=""
                )
                self._add_chat_message("FinBot", f"Feito! {tipo.capitalize()} de R$ {valor:.2f} registrada como '{cat_padrao}'.")
                
                # Atualizar cards (tenta atualizar se possível)
                if hasattr(self, 'create_summary_cards'):
                     self.create_summary_cards()
            except Exception as e:
                self._add_chat_message("FinBot", f"Erro ao salvar: {str(e)}", "error")

            return True
            
        return False
        
    def _get_bot_response(self, user_input):
        # Mostra indicador de carregamento na thread principal (invocando via after se necessario, mas aqui vamos simplificar pois Tkinter n gosta de thread mexendo em UI. O ideal seria usar after, mas o codigo original fazia direto. Vamos tentar manter simples)
        # Nota: Mexer em UI de outra thread pode causar crash. O correto é usar self.after
        
        # Como estamos em thread separada, não podemos criar Widgets diretamente.
        # Vamos apenas pegar a resposta e usar after para mostrar.
        
        try:
            resposta = self.chatbot_controller.get_response(user_input)
            self.after(0, lambda: self._add_chat_message("FinBot", resposta, "bot"))
        except Exception as e:
            self.after(0, lambda: self._add_chat_message("FinBot", f"Desculpe, erro na IA: {str(e)}", "error"))
    
    def _ask_suggestion(self, suggestion):
        """Faz uma pergunta sugerida"""
        self.chat_input.delete(0, 'end')
        self.chat_input.insert(0, suggestion)
        self.send_chat_message()
    
    def show_chatbot(self):
        # Inicia sessão de chat persistente
        if hasattr(self, 'chatbot_controller'):
            self.chatbot_controller.start_session()
            
        self.clear_main_area()
        C = self.COLORS
        
        # Container principal com fundo ligeiramente diferente para destacar do resto da app
        container = ctk.CTkFrame(self.main_area, fg_color=C["bg"])
        container.pack(fill="both", expand=True)

        # Barra Superior do Bot
        bot_bar = ctk.CTkFrame(container, fg_color=C["sidebar"], height=60, corner_radius=0)
        bot_bar.pack(fill="x", side="top")
        bot_bar.pack_propagate(False)

        bot_status = ctk.CTkFrame(bot_bar, fg_color="transparent")
        bot_status.pack(side="left", padx=20)
        
        ctk.CTkLabel(bot_status, text="🤖", font=("Segoe UI Emoji", 24)).pack(side="left", padx=(0, 10))
        
        status_info = ctk.CTkFrame(bot_status, fg_color="transparent")
        status_info.pack(side="left")
        ctk.CTkLabel(status_info, text="FinBot IA", font=("Outfit", 16, "bold"), text_color=C["text"]).pack(anchor="w")
        
        online_dot = ctk.CTkFrame(status_info, fg_color="transparent")
        online_dot.pack(anchor="w")
        ctk.CTkFrame(online_dot, fg_color=C["success"], width=8, height=8, corner_radius=4).pack(side="left", pady=4)
        ctk.CTkLabel(online_dot, text="Online • Consultor de Finanças", font=("Roboto", 10), text_color=C["text_sec"]).pack(side="left", padx=5)

        # Área Central de Mensagens
        chat_wrapper = ctk.CTkFrame(container, fg_color="transparent")
        chat_wrapper.pack(fill="both", expand=True, padx=20, pady=(20, 10))

        self.chat_output = ctk.CTkScrollableFrame(
            chat_wrapper, 
            fg_color="transparent", 
            border_width=0
        )
        self.chat_output.pack(fill="both", expand=True)
        self.chat_output.grid_columnconfigure(0, weight=1)

        # Área Inferior: Sugestões + Input
        bottom_area = ctk.CTkFrame(container, fg_color="transparent")
        bottom_area.pack(fill="x", side="bottom", padx=20, pady=(0, 20))

        # Sugestões (Chips Estilizados)
        chips_frame = ctk.CTkFrame(bottom_area, fg_color="transparent", height=40)
        chips_frame.pack(fill="x", pady=(0, 15))
        
        suggestions = [
            ("💰", "Como economizar?"), 
            ("📈", "Onde investir?"), 
            ("🆘", "Sair do vermelho"),
            ("📊", "Analisar gastos")
        ]
        
        for icon, text in suggestions:
            ctk.CTkButton(
                chips_frame, 
                text=f"{icon} {text}", 
                command=lambda s=text: self._ask_suggestion(s),
                font=("Roboto", 11),
                fg_color=C["card_hover"],
                text_color=C["text_sec"],
                hover_color=C["border"],
                height=32,
                corner_radius=16,
                border_width=1,
                border_color=C["border"]
            ).pack(side="left", padx=4)

        # Barra de Mensagem (Design Premium)
        input_container = ctk.CTkFrame(bottom_area, fg_color=C["card_hover"], height=56, corner_radius=28, border_width=1, border_color=C["border"])
        input_container.pack(fill="x")
        input_container.pack_propagate(False)

        self.chat_input = ctk.CTkEntry(
            input_container, 
            placeholder_text="Pergunte algo como 'Vale a pena investir em CDB?'", 
            font=("Roboto", 13),
            fg_color="transparent",
            border_width=0,
            text_color=C["text"]
        )
        self.chat_input.pack(side="left", fill="both", expand=True, padx=(25, 10))
        self.chat_input.bind("<Return>", lambda e: self.send_chat_message())

        send_btn = ctk.CTkButton(
            input_container, 
            text="↑", # Seta para cima (estilo iOS/Premium)
            font=("Roboto", 18, "bold"),
            width=40, 
            height=40, 
            corner_radius=20, 
            fg_color=C["accent"],
            hover_color="#4090e0",
            command=self.send_chat_message
        )
        send_btn.pack(side="right", padx=8)

        # Mensagem inicial com delay visual
        self.after(300, lambda: self._add_chat_message("FinBot", "Olá! Sou o FinBot, seu assistente inteligente. Como posso ajudar com suas finanças hoje?", "bot"))

        # Correção do Scroll do Mouse: Bind recursivo
        self._bind_mouse_wheel_to_all_custom(self.chat_output, self.chat_output)

    def _bind_mouse_wheel_to_all_custom(self, widget, target_scrollable):
        """Bind recursivo do mouse wheel para que o scroll funcione em qualquer lugar.
        target_scrollable: O CTkScrollableFrame que deve receber o evento.
        """
        def _on_mouse_wheel(event):
            try:
                if event.num == 4 or (hasattr(event, 'delta') and event.delta > 0):
                    target_scrollable._parent_canvas.yview_scroll(-1, "units")
                elif event.num == 5 or (hasattr(event, 'delta') and event.delta < 0):
                    target_scrollable._parent_canvas.yview_scroll(1, "units")
            except: pass

        widget.bind("<Button-4>", _on_mouse_wheel)
        widget.bind("<Button-5>", _on_mouse_wheel)
        widget.bind("<MouseWheel>", _on_mouse_wheel)
        
        for child in widget.winfo_children():
            self._bind_mouse_wheel_to_all_custom(child, target_scrollable)

    def _bind_mouse_wheel_to_all(self, widget):
        # Mantido para retrocompatibilidade se necessário, mas prefira o _custom
        self._bind_mouse_wheel_to_all_custom(widget, self.chat_output)
        C = self.COLORS
        # Frame da mensagem (Bolha)
        bubble_frame = ctk.CTkFrame(self.chat_output, fg_color="transparent")
        bubble_frame.pack(fill="x", pady=6, padx=10)

        # Cores e alinhamento do container
        if message_type == "user":
            bg_color = C["accent"]
            text_color = "#ffffff"
            align = "e" # Direita
            side_padding = (60, 5)
            # Bordas arredondadas especiais (estilo bolha de chat)
            corner_radius = 18
        elif message_type == "error":
            bg_color = "#3d1117"
            text_color = C["danger"]
            align = "w" # Esquerda
            side_padding = (5, 60)
            corner_radius = 12
        else: # bot
            bg_color = C["card_hover"]
            text_color = C["text"]
            align = "w" # Esquerda
            side_padding = (5, 60)
            corner_radius = 18

        # Container interno para o texto
        msg_container = ctk.CTkFrame(bubble_frame, fg_color="transparent")
        msg_container.pack(side="right" if align == "e" else "left", padx=side_padding)

        # Nome do remetente (discreto para bot)
        if message_type != "user":
            name_lbl = ctk.CTkLabel(
                msg_container, 
                text=f"{sender}  •  {datetime.now().strftime('%H:%M')}", 
                font=("Roboto", 10, "bold"), 
                text_color=C["text_muted"],
                anchor="w"
            )
            name_lbl.pack(anchor="w", padx=12, pady=(0, 2))

        # Bolha de conteúdo
        content = ctk.CTkLabel(
            msg_container, 
            text=message, 
            font=("Roboto", 13), 
            text_color=text_color, 
            fg_color=bg_color, 
            corner_radius=corner_radius,
            wraplength=480,
            justify="left",
            padx=16,
            pady=10
        )
        content.pack(anchor="e" if align == "e" else "w")

        # Auto-scroll com proteção
        self.chat_output.update_idletasks()
        try:
            canvas = getattr(self.chat_output, '_parent_canvas', None)
            if canvas:
                canvas.yview_moveto(1.0)
                # Re-aplica binds de scroll nos novos widgets (as bolhas novas)
                self._bind_mouse_wheel_to_all(bubble_frame)
        except Exception:
            pass
    
    def logout(self):
        """Desloga o usuário e retorna à tela de login."""
        self.closed = True
        try:
            from src.config.supabase_client import get_supabase_client
            get_supabase_client().auth.sign_out()
        except Exception:
            pass

        # Destroi janela atual e abre novo processo de login
        root = self.master
        for widget in root.winfo_children():
            widget.destroy()

        from src.views.login_view import LoginView
        login = LoginView(root)
        login.pack(fill="both", expand=True)

    def clear_main_area(self):
        # Remove todos os widgets da área principal com segurança
        if hasattr(self, 'main_area') and self.main_area.winfo_exists():
            for widget in self.main_area.winfo_children():
                if widget.winfo_exists():
                    widget.destroy()

    def suggest_category_ml(self, event=None):
        description = self.desc_entry.get()
        if len(description) < 3: return
        
        suggestion = self.ml_controller.suggest_category(description)
        predicted_cat = suggestion.get('category')
        confidence = suggestion.get('confidence', 0)
        
        if predicted_cat and confidence > 0.4:
            # Verifica se categoria existe na lista atual
            current_values = self.categoria_combo.cget("values")
            # Se a categoria prevista estiver na lista, seleciona
            if predicted_cat in current_values and predicted_cat != self.categoria_var.get():
                self.categoria_var.set(predicted_cat)
                
                # Feedback visual
                original_bg = self.desc_entry.cget("fg_color")
                self.desc_entry.configure(fg_color="#311b92") # Roxo ML
                self.after(500, lambda: self.desc_entry.configure(fg_color=original_bg))
