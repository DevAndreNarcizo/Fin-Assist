import customtkinter as ctk
import threading
from src.controllers.transaction_controller import TransactionController
from src.controllers.goal_controller import GoalController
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
        
        # Inicializa Controllers essenciais (ML e Chatbot são lazy-loaded)
        self.transaction_controller = TransactionController(user)
        self.goal_controller = GoalController(user)
        self._ml_controller = None
        self._chatbot_controller = None
        self._category_controller = None

        # Sistema de cache de seções — evita destruir/recriar widgets
        self._section_frames = {}   # nome -> CTkFrame container
        self._current_section = None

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

    @property
    def ml_controller(self):
        if self._ml_controller is None:
            from src.controllers.ml_controller import MLController
            self._ml_controller = MLController(self.user.id)
        return self._ml_controller

    @property
    def chatbot_controller(self):
        if self._chatbot_controller is None:
            from src.controllers.chatbot_controller import ChatbotController
            self._chatbot_controller = ChatbotController(self.user, self.transaction_controller, self.goal_controller)
        return self._chatbot_controller

    @property
    def category_controller(self):
        if self._category_controller is None:
            from src.controllers.category_controller import CategoryController
            self._category_controller = CategoryController(self.user)
        return self._category_controller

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

        # Prefetch de dados comuns e treino ML em background
        self._prefetch_and_train_background()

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
        _C = self.COLORS
        logout_btn = ctk.CTkButton(
            self.sidebar, text="Sair da conta", font=("Roboto", 13),
            fg_color="transparent", hover_color="#2d1215",
            text_color=_C["text_muted"], height=38, corner_radius=8,
            border_width=1, border_color=_C["border"],
            command=self.logout
        )
        logout_btn.pack(pady=(12, 16), padx=12, fill="x")
    
    def show_dashboard(self):
        frame, is_new = self._get_or_create_section("dashboard")
        self._dashboard_frame = frame

        if is_new:
            ctk.CTkLabel(
                frame, text="Dashboard",
                font=("Roboto", 22, "bold"), text_color=self.COLORS["text"]
            ).pack(pady=(10, 6))

            # Área de conteúdo dinâmico (cards + gráficos)
            self._dashboard_content = ctk.CTkFrame(frame, fg_color="transparent")
            self._dashboard_content.pack(fill="both", expand=True)

        self._refresh_dashboard()

    def _refresh_dashboard(self):
        """Atualiza apenas os dados do dashboard (sem recriar a estrutura)."""
        content = self._dashboard_content
        # Limpa referências antes de destruir para evitar double-destroy
        for attr in ('cards_frame', 'chart_frame'):
            if hasattr(self, attr):
                delattr(self, attr)
        for w in content.winfo_children():
            w.destroy()

        loading_label = ctk.CTkLabel(content, text="⏳ Carregando dados...", font=("Roboto", 14), text_color="#aaa")
        loading_label.pack(pady=40)

        def _fetch():
            saldo = self.transaction_controller.get_balance()
            transacoes = self.transaction_controller.get_transactions()
            metas = self.goal_controller.get_goals()
            return saldo, transacoes, metas

        def _on_data(result):
            if result is None or self.closed:
                return
            if not content.winfo_exists():
                return
            if loading_label.winfo_exists():
                loading_label.destroy()
            saldo, transacoes, metas = result
            # ML prediction em paralelo (não bloqueia os cards)
            ml_prediction = None
            self.create_summary_cards(data=(saldo, transacoes, metas, ml_prediction))
            self.create_charts(transacoes=transacoes)
            # Busca ML prediction em background e atualiza depois
            self._load_ml_prediction_async(saldo, transacoes, metas)

        self._run_db_async(_fetch, _on_data)

    def _load_ml_prediction_async(self, saldo, transacoes, metas):
        """Carrega previsão ML em background e atualiza os cards quando pronto."""
        def _fetch_ml():
            try:
                return self.ml_controller.predict_next_month_spending()
            except Exception:
                return None

        def _on_ml(prediction):
            if prediction and hasattr(self, 'cards_frame') and self.cards_frame.winfo_exists():
                self.create_summary_cards(data=(saldo, transacoes, metas, prediction))

        self._run_db_async(_fetch_ml, _on_ml)
    
    def show_transactions(self):
        frame, is_new = self._get_or_create_section("transactions")
        C = self.COLORS

        if not is_new:
            # Seção já construída — apenas atualiza dados
            self.update_transaction_list()
            return

        # Título
        ctk.CTkLabel(frame, text="Gerenciamento de Transacoes", font=("Outfit", 24, "bold"), text_color=C["text"]).pack(pady=(20, 10))

        # Container Principal
        content_frame = ctk.CTkFrame(frame, fg_color="transparent")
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
        row2.pack(fill="x", pady=(0, 15))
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
        ctk.CTkButton(
            desc_inner, text="✨", width=34, height=34,
            command=self.suggest_category_ml,
            fg_color=C["card_hover"], hover_color=C["border"],
            border_width=1, border_color=C["border"],
            corner_radius=8, font=("Roboto", 14)
        ).pack(side="right", padx=(5, 0))

        # Coluna Valor
        col_val = ctk.CTkFrame(row2, fg_color="transparent")
        col_val.grid(row=0, column=1, sticky="ew", padx=(0, 10))
        ctk.CTkLabel(col_val, text="Valor (R$)", font=("Roboto", 12), text_color="#aaa").pack(anchor="w", pady=(0, 5))
        self.valor_entry = ctk.CTkEntry(col_val, placeholder_text="0.00")
        self.valor_entry.pack(fill="x")

        # Coluna Parcelas
        col_parcela = ctk.CTkFrame(row2, fg_color="transparent")
        col_parcela.grid(row=0, column=2, sticky="ew")
        ctk.CTkLabel(col_parcela, text="Parcelas (opcional)", font=("Roboto", 12), text_color="#aaa").pack(anchor="w", pady=(0, 5))
        parcela_inner = ctk.CTkFrame(col_parcela, fg_color="transparent")
        parcela_inner.pack(fill="x")
        self.parcela_atual_entry = ctk.CTkEntry(parcela_inner, placeholder_text="Atual", width=60)
        self.parcela_atual_entry.pack(side="left")
        ctk.CTkLabel(parcela_inner, text="de", font=("Roboto", 12), text_color="#aaa").pack(side="left", padx=5)
        self.parcela_total_entry = ctk.CTkEntry(parcela_inner, placeholder_text="Total", width=60)
        self.parcela_total_entry.pack(side="left")

        # ---> LINHA 3: Botão <---
        row3 = ctk.CTkFrame(form_body, fg_color="transparent")
        row3.pack(fill="x")
        ctk.CTkButton(row3, text="Adicionar Transação", command=self.add_transaction, height=36, fg_color="#238636", hover_color="#2ea043", font=("Roboto", 13, "bold")).pack(side="right")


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
        
        self.update_transaction_list()
    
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

            # Guarda todas as transações para paginação
            self._all_transacoes = transacoes or []
            self._trans_page = 0
            self._trans_per_page = 50

            # Cabeçalho da Tabela
            headers_frame = ctk.CTkFrame(self.trans_list_frame, fg_color=self.COLORS["header"], corner_radius=6)
            headers_frame.pack(fill="x", pady=(0, 4))
            _col_weights = [2, 2, 2, 2, 2, 1, 3, 1]
            _col_minsizes = [100, 80, 110, 90, 100, 60, 150, 80]
            for ci, w in enumerate(_col_weights):
                headers_frame.grid_columnconfigure(ci, weight=w, minsize=_col_minsizes[ci], uniform="tcol")

            headers = ["Data", "Tipo", "Categoria", "Subcat.", "Valor", "Parcela", "Descrição", "Ações"]
            for i, h in enumerate(headers):
                ctk.CTkLabel(
                    headers_frame, text=h,
                    font=("Roboto", 12, "bold"), text_color=self.COLORS["accent"],
                    anchor="center"
                ).grid(row=0, column=i, sticky="ew", padx=8, pady=8)

            # Frame para linhas (separado do header para paginação)
            self._trans_rows_frame = ctk.CTkFrame(self.trans_list_frame, fg_color="transparent")
            self._trans_rows_frame.pack(fill="x")

            # Frame para botão de paginação
            self._trans_pag_frame = ctk.CTkFrame(self.trans_list_frame, fg_color="transparent")
            self._trans_pag_frame.pack(fill="x", pady=(8, 0))

            self._render_current_page()

        self._run_db_async(_fetch, _render)

    def _render_current_page(self):
        """Renderiza a página atual de transações com controles de paginação."""
        if not hasattr(self, '_trans_rows_frame') or not self._trans_rows_frame.winfo_exists():
            return

        # Limpa linhas anteriores
        for w in self._trans_rows_frame.winfo_children():
            w.destroy()

        total = len(self._all_transacoes)
        if total == 0:
            ctk.CTkLabel(self._trans_rows_frame, text="Nenhuma movimentação encontrada.",
                         text_color="#aaa").pack(pady=20)
            return

        start = self._trans_page * self._trans_per_page
        end = min(start + self._trans_per_page, total)
        page_items = self._all_transacoes[start:end]

        self._render_transaction_rows(page_items)

        # Controles de paginação
        for w in self._trans_pag_frame.winfo_children():
            w.destroy()

        total_pages = (total + self._trans_per_page - 1) // self._trans_per_page
        if total_pages <= 1:
            return

        C = self.COLORS
        pag_inner = ctk.CTkFrame(self._trans_pag_frame, fg_color="transparent")
        pag_inner.pack(pady=4)

        ctk.CTkButton(
            pag_inner, text="◀ Anterior", width=90, height=28,
            fg_color=C["card"], hover_color=C["card_hover"],
            state="normal" if self._trans_page > 0 else "disabled",
            command=self._trans_page_prev
        ).pack(side="left", padx=4)

        ctk.CTkLabel(
            pag_inner, text=f"Página {self._trans_page + 1} de {total_pages}  ({total} itens)",
            font=("Roboto", 11), text_color=C["text_sec"]
        ).pack(side="left", padx=12)

        ctk.CTkButton(
            pag_inner, text="Próximo ▶", width=90, height=28,
            fg_color=C["card"], hover_color=C["card_hover"],
            state="normal" if self._trans_page < total_pages - 1 else "disabled",
            command=self._trans_page_next
        ).pack(side="left", padx=4)

    def _trans_page_prev(self):
        if self._trans_page > 0:
            self._trans_page -= 1
            self._render_current_page()

    def _trans_page_next(self):
        total_pages = (len(self._all_transacoes) + self._trans_per_page - 1) // self._trans_per_page
        if self._trans_page < total_pages - 1:
            self._trans_page += 1
            self._render_current_page()

    def _render_transaction_rows(self, transacoes):
        """Renderiza linhas da tabela de transações no frame de linhas paginado."""
        parent = self._trans_rows_frame if hasattr(self, '_trans_rows_frame') and self._trans_rows_frame.winfo_exists() else self.trans_list_frame

        if not transacoes:
            ctk.CTkLabel(parent, text="Nenhuma movimentação encontrada.", text_color="#aaa").pack(pady=20)
            return

        # Mesmos pesos do cabeçalho
        _col_weights = [2, 2, 2, 2, 2, 1, 3, 1]
        _col_minsizes = [100, 80, 110, 90, 100, 60, 150, 80]

        for i, t in enumerate(transacoes):
            row = ctk.CTkFrame(
                parent,
                fg_color=self.COLORS["row_even"] if i % 2 == 0 else self.COLORS["row_odd"],
                corner_radius=5
            )
            row.pack(fill="x", pady=1)
            for ci, w in enumerate(_col_weights):
                row.grid_columnconfigure(ci, weight=w, minsize=_col_minsizes[ci], uniform="tcol")

            tid = t.get('id')
            tipo = t.get('type', '')
            valor = float(t.get('amount', 0) or 0)
            color_val = self.COLORS["success"] if tipo == "income" else self.COLORS["danger"] if tipo == "expense" else self.COLORS["warning"]

            # Descrição truncada para não vazar
            desc = t.get('description', '') or ''
            desc_short = desc[:35] + "…" if len(desc) > 35 else desc

            # Parcela
            inst_cur = t.get('installment_current')
            inst_tot = t.get('installment_total')
            parcela_text = f"{inst_cur}/{inst_tot}" if inst_cur and inst_tot else "—"

            _px = 8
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
            ctk.CTkLabel(row, text=parcela_text, font=("Roboto", 12), text_color=self.COLORS["purple"] if inst_cur else "#777", anchor="center").grid(
                row=0, column=5, sticky="ew", padx=_px)
            ctk.CTkLabel(row, text=desc_short, font=("Roboto", 12), text_color="#d0d0d0", anchor="center").grid(
                row=0, column=6, sticky="ew", padx=_px)

            actions_frame = ctk.CTkFrame(row, fg_color="transparent")
            actions_frame.grid(row=0, column=7, sticky="ew", padx=_px)

            ctk.CTkButton(actions_frame, text="✏", width=32, height=28, fg_color="#1c2333",
                          hover_color="#2d333b", font=("Roboto", 13),
                          command=lambda x=t: self.edit_transaction(x)).pack(side="left", padx=2)
            ctk.CTkButton(actions_frame, text="✕", width=32, height=28, fg_color="#3d1117",
                          hover_color="#6e2328", font=("Roboto", 13, "bold"), text_color="#f85149",
                          command=lambda x=tid: self.delete_transaction(x)).pack(side="left", padx=2)
    
    def show_goals(self):
        frame, is_new = self._get_or_create_section("goals")
        C = self.COLORS

        if not is_new:
            # Seção já construída — apenas atualiza dados
            self.update_goal_list_ui()
            return

        # Título
        ctk.CTkLabel(frame, text="Metas & Objetivos", font=("Outfit", 24, "bold"), text_color=C["text"]).pack(pady=(20, 10))

        # Container Principal
        content_frame = ctk.CTkFrame(frame, fg_color="transparent")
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

        actions_frame = ctk.CTkFrame(row, fg_color="transparent")
        actions_frame.grid(row=0, column=6, padx=_px)

        ctk.CTkButton(actions_frame, text="✏️", width=30, height=25, fg_color="#21262d", hover_color="#30363d",
                      command=lambda m=meta: self.edit_goal(m)).pack(side="left", padx=2)
        ctk.CTkButton(actions_frame, text="🗑️", width=30, height=25, fg_color="#6e2328", hover_color="#6e2328",
                      command=lambda m=meta: self.delete_goal(m)).pack(side="left", padx=2)
    
    def show_reports(self):
        frame, is_new = self._get_or_create_section("reports")
        self._reports_frame = frame
        C = self.COLORS

        if not is_new:
            return  # Seção estática — nada a atualizar

        ctk.CTkLabel(
            frame, text="Relatórios & Dados",
            font=("Outfit", 24, "bold"), text_color=C["text"]
        ).pack(pady=(20, 5))
        ctk.CTkLabel(
            frame, text="Exporte, importe e gerencie seus dados financeiros",
            font=("Roboto", 13), text_color=C["text_sec"]
        ).pack(pady=(0, 10))

        self.create_report_options()
    
    def is_number(self, val):
        try:
            float(val)
            return True
        except Exception:
            return False

    # ------------------------------------------------------------------
    # Background Prefetch & ML Training
    # ------------------------------------------------------------------
    def _prefetch_and_train_background(self):
        """Prefetch de dados comuns (aquece cache) + treino ML em background."""
        def _worker():
            try:
                # Aquece cache de transações, saldo e metas
                self.transaction_controller.get_transactions()
                self.transaction_controller.get_balance()
                self.goal_controller.get_goals()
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
    # Utilitário: executa função pesada em thread e atualiza UI via after
    # ------------------------------------------------------------------
    def _run_db_async(self, fetch_fn, callback_fn, loading_widget=None):
        """Executa fetch_fn em background e chama callback_fn(result) na thread da UI."""
        def _worker():
            try:
                result = fetch_fn()
            except Exception as exc:
                result = None
            finally:
                if loading_widget and loading_widget.winfo_exists():
                    self.after(0, loading_widget.destroy)
            self.after(0, lambda: callback_fn(result))

        threading.Thread(target=_worker, daemon=True).start()

    def create_summary_cards(self, data=None):
        C = self.COLORS
        if hasattr(self, 'cards_frame') and self.cards_frame.winfo_exists():
            self.cards_frame.destroy()

        parent = self._dashboard_content if hasattr(self, '_dashboard_content') and self._dashboard_content.winfo_exists() else self.main_area
        self.cards_frame = ctk.CTkFrame(parent, fg_color="transparent")
        self.cards_frame.pack(pady=(10, 20), padx=20, fill="both")

        from src.views.components.modern_card import ModernInfoCard

        self.cards_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        # --- Dados ---
        if data is not None:
            saldo, transacoes, metas, ml_prediction = data
        else:
            saldo = self.transaction_controller.get_balance()
            transacoes = self.transaction_controller.get_transactions()
            metas = self.goal_controller.get_goals()
            ml_prediction = self.ml_controller.predict_next_month_spending()

        receitas = sum(float(t.get('amount', 0) or 0) for t in transacoes if t.get('type') == 'income')
        despesas = sum(float(t.get('amount', 0) or 0) for t in transacoes if t.get('type') == 'expense')
        investimentos = sum(float(t.get('amount', 0) or 0) for t in transacoes if t.get('type') == 'investment')

        prev_gastos = ml_prediction.get('predicted_total', 0)
        prev_conf = ml_prediction.get('confidence', 0)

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

        # -- Previsão Inteligente --
        ml_frame = ctk.CTkFrame(row2, fg_color=C["card"], corner_radius=12, border_width=1, border_color=C["border"])
        ml_frame.grid(row=0, column=0, padx=(6, 6), sticky="nsew")

        ml_inner = ctk.CTkFrame(ml_frame, fg_color="transparent")
        ml_inner.pack(fill="both", padx=20, pady=16)

        ctk.CTkLabel(ml_inner, text="Previsao Inteligente",
                     font=("Roboto", 14, "bold"), text_color=C["purple"]).pack(anchor="w")
        ctk.CTkLabel(ml_inner, text=f"R$ {prev_gastos:,.2f}",
                     font=("Roboto", 26, "bold"), text_color=C["text"]).pack(anchor="w", pady=(6, 2))
        ctk.CTkLabel(ml_inner, text="Gasto previsto para os proximos 30 dias",
                     font=("Roboto", 11), text_color=C["text_muted"]).pack(anchor="w")

        conf_row = ctk.CTkFrame(ml_inner, fg_color="transparent")
        conf_row.pack(fill="x", pady=(12, 0))
        ctk.CTkLabel(conf_row, text="Confianca", font=("Roboto", 11), text_color=C["text_muted"]).pack(side="left")
        conf_color = C["success"] if prev_conf > 0.7 else C["warning"] if prev_conf > 0.4 else C["danger"]
        conf_bar = ctk.CTkProgressBar(conf_row, height=6, progress_color=conf_color,
                                       fg_color=C["border"], corner_radius=3)
        conf_bar.set(prev_conf)
        conf_bar.pack(side="left", fill="x", expand=True, padx=10)
        ctk.CTkLabel(conf_row, text=f"{prev_conf*100:.0f}%", font=("Roboto", 11, "bold"),
                     text_color=conf_color).pack(side="left")

        # Botão treinar
        ctk.CTkButton(
            ml_inner, text="Treinar IA", font=("Roboto", 11, "bold"),
            width=100, height=30, corner_radius=6,
            fg_color=C["card_hover"], hover_color=C["border"],
            border_width=1, border_color=C["border"],
            text_color=C["purple"], command=self.train_ml_with_feedback
        ).pack(anchor="w", pady=(10, 0))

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
        if hasattr(self, 'chart_frame') and self.chart_frame.winfo_exists():
            self.chart_frame.destroy()
        C = self.COLORS
        parent = self._dashboard_content if hasattr(self, '_dashboard_content') and self._dashboard_content.winfo_exists() else self.main_area
        self.chart_frame = ctk.CTkFrame(parent, fg_color=C["card"], corner_radius=12, border_width=1, border_color=C["border"])
        self.chart_frame.pack(pady=(0, 10), padx=26, fill="both", expand=True)

        # Usa o ChartGenerator para criar os gráficos
        from src.utils.chart_generator import ChartGenerator
        if transacoes is None:
            transacoes = self.transaction_controller.get_transactions()
        chart_gen = ChartGenerator()
        chart_gen.create_monthly_charts(transacoes, self.chart_frame)
    
    def create_report_options(self):
        from src.views.components.action_card import ModernActionCard
        C = self.COLORS

        parent = self._reports_frame if hasattr(self, '_reports_frame') and self._reports_frame.winfo_exists() else self.main_area
        options = ctk.CTkFrame(parent, fg_color="transparent")
        options.pack(pady=10, padx=24, fill="both", expand=True)
        options.grid_columnconfigure((0, 1, 2), weight=1)

        # --- Seção 1: Relatórios ---
        ctk.CTkLabel(
            options, text="Documentos & Relatórios",
            font=("Roboto", 16, "bold"), text_color=C["text"]
        ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 12))

        ModernActionCard(
            options, title="Relatório de Transações",
            description="Gere um PDF detalhado com todas as suas movimentações recentes.",
            icon="📄", command=self.generate_transaction_report, accent_color=C["accent"]
        ).grid(row=1, column=0, padx=(0, 8), pady=(0, 8), sticky="nsew")

        ModernActionCard(
            options, title="Progresso de Metas",
            description="Visualize o status e projeção futura de seus objetivos financeiros.",
            icon="🎯", command=self.generate_goal_report, accent_color=C["success"]
        ).grid(row=1, column=1, padx=8, pady=(0, 8), sticky="nsew")

        # --- Seção 2: Dados ---
        ctk.CTkLabel(
            options, text="Gerenciamento de Dados",
            font=("Roboto", 16, "bold"), text_color=C["text"]
        ).grid(row=2, column=0, columnspan=3, sticky="w", pady=(20, 12))

        ModernActionCard(
            options, title="Exportar CSV",
            description="Baixe seus dados em formato CSV compatível com Excel.",
            icon="📊", command=self.export_transactions_csv, accent_color=C["accent"]
        ).grid(row=3, column=0, padx=(0, 8), pady=(0, 8), sticky="nsew")

        ModernActionCard(
            options, title="Importar CSV",
            description="Carregue transações de outros bancos ou planilhas.",
            icon="📥", command=self.import_transactions_csv, accent_color=C["warning"]
        ).grid(row=3, column=1, padx=8, pady=(0, 8), sticky="nsew")

        ModernActionCard(
            options, title="Backup Completo",
            description="Salve uma cópia de segurança de todos os seus dados.",
            icon="💾", command=self.export_all_data_json, accent_color=C["success"]
        ).grid(row=3, column=2, padx=(8, 0), pady=(0, 8), sticky="nsew")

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

        # Parcelas (opcional)
        parcela_atual = None
        parcela_total = None
        p_atual_str = self.parcela_atual_entry.get().strip()
        p_total_str = self.parcela_total_entry.get().strip()
        if p_atual_str or p_total_str:
            try:
                parcela_atual = int(p_atual_str)
                parcela_total = int(p_total_str)
                if parcela_atual < 1 or parcela_total < 1 or parcela_atual > parcela_total:
                    self.show_trans_error("Parcela inválida! Ex: 1 de 6")
                    return
            except ValueError:
                self.show_trans_error("Parcelas devem ser números inteiros!")
                return

        # Adiciona transação
        if self.transaction_controller.add_transaction(
            tipo, categoria, valor, descricao, data_iso, subcategoria,
            installment_current=parcela_atual, installment_total=parcela_total
        ):
            from src.utils.message_utils import MessageUtils
            MessageUtils.show_success(self.main_area, "Transação adicionada com sucesso!")
            self.categoria_var.set(self.categorias_receita[0])
            self.subcategoria_entry.delete(0, 'end')
            self.valor_entry.delete(0, 'end')
            self.desc_entry.delete(0, 'end')
            self.parcela_atual_entry.delete(0, 'end')
            self.parcela_total_entry.delete(0, 'end')
            self.data_entry.delete(0, 'end')
            self.data_entry.insert(0, get_current_date_display())
            self.update_transaction_list()
            self._invalidate_section("dashboard")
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

        from src.utils.loading_utils import ConfirmationDialog
        C = ConfirmationDialog.C
        edit_win, content = ConfirmationDialog.create_styled_toplevel(
            self, "Editar Transação", width=520, height=480
        )

        def get_val(key, default=""):
            return trans.get(key, default) or default

        def make_field(parent, label_text, row):
            ctk.CTkLabel(
                parent, text=label_text, font=("Roboto", 12),
                text_color=C["text_sec"], anchor="w"
            ).grid(row=row, column=0, padx=(0, 12), pady=8, sticky="e")

        form = ctk.CTkFrame(content, fg_color="transparent")
        form.pack(fill="both", expand=True)
        form.columnconfigure(1, weight=1)

        make_field(form, "Tipo:", 0)
        tipo_var = ctk.StringVar(value=tipo_para_pt(get_val('type')).lower())
        ctk.CTkComboBox(form, values=["receita", "despesa", "investimento"], variable=tipo_var, width=200).grid(row=0, column=1, pady=8, sticky="w")

        make_field(form, "Categoria:", 1)
        categoria_var = ctk.StringVar(value=get_val('category'))
        ctk.CTkComboBox(form, values=self.categorias_receita+self.categorias_despesa+self.categorias_investimento, variable=categoria_var, width=200).grid(row=1, column=1, pady=8, sticky="w")

        make_field(form, "Subcategoria:", 2)
        subcategoria_entry = ctk.CTkEntry(form, width=200, placeholder_text="Opcional")
        subcategoria_entry.insert(0, get_val('subcategory'))
        subcategoria_entry.grid(row=2, column=1, pady=8, sticky="w")

        make_field(form, "Valor (R$):", 3)
        valor_entry = ctk.CTkEntry(form, width=200)
        valor_entry.insert(0, str(get_val('amount', 0)))
        valor_entry.grid(row=3, column=1, pady=8, sticky="w")

        make_field(form, "Descrição:", 4)
        desc_entry = ctk.CTkEntry(form, width=300, placeholder_text="Ex: Compras do mês")
        desc_entry.insert(0, get_val('description'))
        desc_entry.grid(row=4, column=1, pady=8, sticky="w")

        make_field(form, "Data:", 5)
        data_entry = ctk.CTkEntry(form, width=200, placeholder_text="DD-MM-YYYY")
        data_entry.insert(0, parse_iso_to_display(get_val('date')))
        data_entry.grid(row=5, column=1, pady=8, sticky="w")

        make_field(form, "Parcela:", 6)
        parcela_frame = ctk.CTkFrame(form, fg_color="transparent")
        parcela_frame.grid(row=6, column=1, pady=8, sticky="w")
        edit_parcela_atual = ctk.CTkEntry(parcela_frame, width=60, placeholder_text="Atual")
        edit_parcela_atual.pack(side="left")
        inst_cur = trans.get('installment_current')
        inst_tot = trans.get('installment_total')
        if inst_cur:
            edit_parcela_atual.insert(0, str(inst_cur))
        ctk.CTkLabel(parcela_frame, text="de", font=("Roboto", 12), text_color=C["text_sec"]).pack(side="left", padx=5)
        edit_parcela_total = ctk.CTkEntry(parcela_frame, width=60, placeholder_text="Total")
        edit_parcela_total.pack(side="left")
        if inst_tot:
            edit_parcela_total.insert(0, str(inst_tot))

        # Botões
        btn_frame = ctk.CTkFrame(content, fg_color="transparent")
        btn_frame.pack(fill="x", pady=(8, 0))

        def salvar_edicao():
            tipo_db = tipo_para_en(tipo_var.get())
            try:
                valor = float(valor_entry.get())
            except ValueError:
                self.show_trans_error("Valor inválido!")
                return

            from src.utils.message_utils import ValidationUtils
            is_valid, message = ValidationUtils.validate_positive_number(valor)
            if not is_valid:
                self.show_trans_error(message)
                return

            data_iso = parse_date_display_to_iso(data_entry.get())
            if not data_iso:
                self.show_trans_error("Formato de data inválido! Use DD-MM-YYYY.")
                return

            # Parcelas
            p_atual = edit_parcela_atual.get().strip()
            p_total = edit_parcela_total.get().strip()
            i_atual = int(p_atual) if p_atual else None
            i_total = int(p_total) if p_total else None

            ok = self.transaction_controller.update_transaction(
                get_val('id'), tipo_db, categoria_var.get(), subcategoria_entry.get(), valor, desc_entry.get(), data_iso,
                installment_current=i_atual, installment_total=i_total
            )
            if ok:
                from src.utils.message_utils import MessageUtils
                MessageUtils.show_success(self.main_area, "Transação atualizada com sucesso!")
                edit_win.destroy()
                self.update_transaction_list()
                self._invalidate_section("dashboard")
            else:
                self.show_trans_error("Erro ao atualizar transação!")

        ctk.CTkButton(
            btn_frame, text="Cancelar", font=("Roboto", 13, "bold"),
            width=140, height=38, corner_radius=8,
            fg_color=C["card_hover"], hover_color=C["border"],
            text_color=C["text_sec"], command=edit_win.destroy
        ).pack(side="left", expand=True, padx=(0, 8))

        ctk.CTkButton(
            btn_frame, text="Salvar", font=("Roboto", 13, "bold"),
            width=140, height=38, corner_radius=8,
            fg_color=C["accent"], hover_color="#4090e0",
            text_color="#ffffff", command=salvar_edicao
        ).pack(side="right", expand=True, padx=(8, 0))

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
            self._invalidate_section("dashboard")
        else:
            self.show_trans_error("Erro ao excluir transação!")

    def update_categoria_options(self, *args):
        tipo = self.tipo_var.get()
        tipo_en = tipo_para_en(tipo)

        # Busca categorias do banco de dados (controller cacheado)
        categories = self.category_controller.get_categories(tipo_en)
        
        self.categoria_combo.configure(values=categories)
        if categories:
            self.categoria_var.set(categories[0])
    
    def add_custom_category(self):
        """Adiciona uma nova categoria personalizada"""
        from src.utils.message_utils import MessageUtils
        from src.utils.loading_utils import ConfirmationDialog
        C = ConfirmationDialog.C

        cat_win, content = ConfirmationDialog.create_styled_toplevel(
            self, "Nova Categoria", width=420, height=220
        )

        ctk.CTkLabel(
            content, text="Nome da categoria", font=("Roboto", 12),
            text_color=C["text_sec"], anchor="w"
        ).pack(anchor="w", pady=(8, 2))
        cat_entry = ctk.CTkEntry(content, width=340, placeholder_text="Ex: Lazer, Transporte...")
        cat_entry.pack(anchor="w")
        cat_entry.focus_set()

        btn_frame = ctk.CTkFrame(content, fg_color="transparent")
        btn_frame.pack(fill="x", pady=(20, 0))

        def salvar_categoria():
            nome = cat_entry.get().strip()
            if not nome:
                MessageUtils.show_error(cat_win, "Digite um nome para a categoria!")
                return

            tipo = self.tipo_var.get()
            tipo_en = tipo_para_en(tipo)

            if self.category_controller.add_custom_category(tipo_en, nome):
                MessageUtils.show_success(self.main_area, "Categoria adicionada com sucesso!")
                self.update_categoria_options()
                cat_win.destroy()
            else:
                MessageUtils.show_error(cat_win, "Categoria já existe!")

        ctk.CTkButton(
            btn_frame, text="Cancelar", font=("Roboto", 13, "bold"),
            width=140, height=38, corner_radius=8,
            fg_color=C["card_hover"], hover_color=C["border"],
            text_color=C["text_sec"], command=cat_win.destroy
        ).pack(side="left", expand=True, padx=(0, 8))

        ctk.CTkButton(
            btn_frame, text="Salvar", font=("Roboto", 13, "bold"),
            width=140, height=38, corner_radius=8,
            fg_color=C["accent"], hover_color="#4090e0",
            text_color="#ffffff", command=salvar_categoria
        ).pack(side="right", expand=True, padx=(8, 0))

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
            self._invalidate_section("dashboard")
            self.update_goal_list_ui()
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
            self._invalidate_section("dashboard")
            self.update_goal_list_ui()
        else:
            MessageUtils.show_error(self.main_area, "Erro ao excluir meta!")

    def edit_goal(self, meta):
        """Abre um layout para editar uma meta."""
        from src.utils.loading_utils import ConfirmationDialog
        C = ConfirmationDialog.C
        edit_win, content = ConfirmationDialog.create_styled_toplevel(
            self, "Editar Meta", width=460, height=400
        )

        def make_field(parent, label_text):
            ctk.CTkLabel(
                parent, text=label_text, font=("Roboto", 12),
                text_color=C["text_sec"], anchor="w"
            ).pack(anchor="w", pady=(8, 2))

        make_field(content, "Nome da Meta")
        nome_entry = ctk.CTkEntry(content, width=380, placeholder_text="Ex: Viagem de Férias")
        nome_entry.insert(0, meta.get('title', ''))
        nome_entry.pack(anchor="w")

        make_field(content, "Valor Alvo (R$)")
        valor_entry = ctk.CTkEntry(content, width=380, placeholder_text="Ex: 5000.00")
        valor_entry.insert(0, str(meta.get('target_amount', 0)))
        valor_entry.pack(anchor="w")

        make_field(content, "Prazo (DD-MM-YYYY)")
        prazo_entry = ctk.CTkEntry(content, width=380, placeholder_text="DD-MM-YYYY")
        prazo_entry.insert(0, parse_iso_to_display(meta.get('deadline', '')))
        prazo_entry.pack(anchor="w")

        # Botões
        btn_frame = ctk.CTkFrame(content, fg_color="transparent")
        btn_frame.pack(fill="x", pady=(16, 0))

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

            prazo_convertido = parse_date_display_to_iso(prazo)
            if not prazo_convertido:
                MessageUtils.show_error(edit_win, "Prazo inválido! Use o formato DD-MM-YYYY.")
                return

            meta_id = meta.get('id')
            if self.goal_controller.update_goal(meta_id, nome, valor_alvo, prazo_convertido):
                MessageUtils.show_success(self.main_area, "Meta atualizada com sucesso!")
                edit_win.destroy()
                self._invalidate_section("dashboard")
                self.update_goal_list_ui()
            else:
                MessageUtils.show_error(self.main_area, "Erro ao atualizar meta!")

        ctk.CTkButton(
            btn_frame, text="Cancelar", font=("Roboto", 13, "bold"),
            width=140, height=38, corner_radius=8,
            fg_color=C["card_hover"], hover_color=C["border"],
            text_color=C["text_sec"], command=edit_win.destroy
        ).pack(side="left", expand=True, padx=(0, 8))

        ctk.CTkButton(
            btn_frame, text="Salvar", font=("Roboto", 13, "bold"),
            width=140, height=38, corner_radius=8,
            fg_color=C["accent"], hover_color="#4090e0",
            text_color="#ffffff", command=salvar_edicao
        ).pack(side="right", expand=True, padx=(8, 0))

    def generate_transaction_report(self):
        """Gera relatório PDF de transações com seleção de período"""
        from src.utils.pdf_generator import PDFGenerator
        from src.utils.message_utils import MessageUtils
        from src.utils.loading_utils import ConfirmationDialog
        import os
        C = ConfirmationDialog.C

        period_win, content = ConfirmationDialog.create_styled_toplevel(
            self, "Período do Relatório", width=440, height=300
        )

        ctk.CTkLabel(
            content, text="Data inicial (DD-MM-YYYY)", font=("Roboto", 12),
            text_color=C["text_sec"], anchor="w"
        ).pack(anchor="w", pady=(8, 2))
        start_date_entry = ctk.CTkEntry(content, width=340, placeholder_text="DD-MM-YYYY")
        start_date_entry.pack(anchor="w")

        ctk.CTkLabel(
            content, text="Data final (DD-MM-YYYY)", font=("Roboto", 12),
            text_color=C["text_sec"], anchor="w"
        ).pack(anchor="w", pady=(12, 2))
        end_date_entry = ctk.CTkEntry(content, width=340, placeholder_text="DD-MM-YYYY")
        end_date_entry.pack(anchor="w")

        btn_frame = ctk.CTkFrame(content, fg_color="transparent")
        btn_frame.pack(fill="x", pady=(20, 0))

        def generate_report():
            start_date = start_date_entry.get()
            end_date = end_date_entry.get()

            if not start_date or not end_date:
                MessageUtils.show_error(period_win, "Preencha ambas as datas!")
                return

            start_iso = parse_date_display_to_iso(start_date)
            end_iso = parse_date_display_to_iso(end_date)
            if not start_iso or not end_iso:
                MessageUtils.show_error(period_win, "Formato de data inválido! Use DD-MM-YYYY.")
                return

            from src.utils.file_dialog import save_file
            filename = save_file(
                title="Salvar relatório como...",
                defaultextension=".pdf",
                filetypes=[("PDF files", "*.pdf")]
            )

            if not filename:
                return

            try:
                from src.utils.loading_utils import LoadingManager
                loading_manager = LoadingManager(period_win)
                loading_manager.show_loading("Gerando relatório...")

                transactions = self.transaction_controller.get_transactions(
                    start_date=start_iso, end_date=end_iso
                )

                pdf_gen = PDFGenerator(self.user)
                pdf_gen.generate_financial_report(transactions, [], filename)

                loading_manager.hide_loading()
                MessageUtils.show_success(self.main_area, f"Relatório salvo em:\n{filename}")
                period_win.destroy()

            except Exception as e:
                if 'loading_manager' in locals():
                    loading_manager.hide_loading()
                MessageUtils.show_error(self.main_area, f"Erro ao gerar relatório:\n{str(e)}")

        ctk.CTkButton(
            btn_frame, text="Cancelar", font=("Roboto", 13, "bold"),
            width=140, height=38, corner_radius=8,
            fg_color=C["card_hover"], hover_color=C["border"],
            text_color=C["text_sec"], command=period_win.destroy
        ).pack(side="left", expand=True, padx=(0, 8))

        ctk.CTkButton(
            btn_frame, text="Gerar Relatório", font=("Roboto", 13, "bold"),
            width=160, height=38, corner_radius=8,
            fg_color=C["accent"], hover_color="#4090e0",
            text_color="#ffffff", command=generate_report
        ).pack(side="right", expand=True, padx=(8, 0))

    def generate_goal_report(self):
        """Gera relatório PDF de metas"""
        from src.utils.file_dialog import save_file
        from src.utils.pdf_generator import PDFGenerator
        from src.utils.message_utils import MessageUtils

        filename = save_file(
            title="Salvar relatório de metas como...",
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")]
        )

        if not filename:
            return

        try:
            from src.utils.loading_utils import LoadingManager
            loading_manager = LoadingManager(self)
            loading_manager.show_loading("Gerando relatório de metas...")

            goals = self.goal_controller.get_goals()

            pdf_gen = PDFGenerator(self.user)
            pdf_gen.generate_financial_report([], goals, filename)

            loading_manager.hide_loading()
            MessageUtils.show_success(self.main_area, f"Relatório de metas salvo em:\n{filename}")

        except Exception as e:
            if 'loading_manager' in locals():
                loading_manager.hide_loading()
            MessageUtils.show_error(self.main_area, f"Erro ao gerar relatório:\n{str(e)}")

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
        frame, is_new = self._get_or_create_section("chatbot")
        C = self.COLORS

        if not is_new:
            return  # Chat mantém estado — não recriar

        container = ctk.CTkFrame(frame, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=0, pady=0)

        # Área de Chat (ocupa quase tudo)
        self.chat_output = ctk.CTkScrollableFrame(
            container, fg_color=C["bg"], corner_radius=0
        )
        self.chat_output.pack(fill="both", expand=True)
        self.chat_output.grid_columnconfigure(0, weight=1)

        # Bottom bar
        bottom = ctk.CTkFrame(container, fg_color=C["card"], corner_radius=0, border_width=0)
        bottom.pack(fill="x", side="bottom")

        # Sugestões (chips)
        chips_frame = ctk.CTkFrame(bottom, fg_color="transparent")
        chips_frame.pack(fill="x", padx=16, pady=(12, 8))

        suggestions = [
            ("💰", "Como economizar?"), ("📈", "Onde investir?"),
            ("📊", "Analisar gastos"), ("🎯", "Criar meta"),
            ("🆘", "Sair do vermelho")
        ]
        for icon, text in suggestions:
            ctk.CTkButton(
                chips_frame, text=f"{icon} {text}",
                command=lambda s=f"{icon} {text}": self._ask_suggestion(s),
                font=("Roboto", 11), height=30, corner_radius=15,
                fg_color=C["card_hover"], hover_color=C["border"],
                border_width=1, border_color=C["border"],
                text_color=C["text_sec"]
            ).pack(side="left", padx=(0, 6))

        # Input bar
        input_frame = ctk.CTkFrame(
            bottom, fg_color=C["bg"], corner_radius=12,
            border_width=1, border_color=C["border"], height=48
        )
        input_frame.pack(fill="x", padx=16, pady=(0, 12))
        input_frame.pack_propagate(False)

        self.chat_input = ctk.CTkEntry(
            input_frame, placeholder_text="Pergunte sobre suas finanças...",
            font=("Roboto", 13), fg_color="transparent",
            border_width=0, height=40, text_color=C["text"]
        )
        self.chat_input.pack(side="left", fill="both", expand=True, padx=14, pady=4)
        self.chat_input.bind("<Return>", lambda e: self.send_chat_message())

        ctk.CTkButton(
            input_frame, text="↑", width=36, height=36,
            corner_radius=8, font=("Roboto", 16, "bold"),
            fg_color=C["accent"], hover_color="#4090e0",
            text_color="#ffffff", command=self.send_chat_message
        ).pack(side="right", padx=6, pady=6)

        # Mensagem de boas-vindas
        self._add_chat_message(
            "FinBot",
            "Olá! Sou o FinBot, seu assistente financeiro.\n"
            "Posso ajudar a organizar suas finanças, dar dicas de investimento ou analisar seus gastos.",
            "bot"
        )

    def _add_chat_message(self, sender, message, message_type="bot"):
        C = self.COLORS
        bubble = ctk.CTkFrame(self.chat_output, fg_color="transparent")
        bubble.pack(fill="x", pady=4, padx=16)

        if message_type == "user":
            bg = C["accent"]
            fg = "#ffffff"
            side = "right"
            pad = (80, 0)
            radius = 16
        elif message_type == "error":
            bg = "#3d1f23"
            fg = C["danger"]
            side = "left"
            pad = (0, 80)
            radius = 12
        else:
            bg = C["card"]
            fg = C["text"]
            side = "left"
            pad = (0, 80)
            radius = 12

        # Sender label for bot messages
        if message_type != "user":
            ctk.CTkLabel(
                bubble, text=f"{'⚠' if message_type == 'error' else '✦'} {sender}",
                font=("Roboto", 11, "bold"), text_color=C["text_muted"],
                anchor="w"
            ).pack(side="top", anchor="w", padx=4, pady=(0, 2))

        lbl = ctk.CTkLabel(
            bubble, text=message, font=("Roboto", 13),
            text_color=fg, fg_color=bg, corner_radius=radius,
            wraplength=520, justify="left", anchor="w"
        )
        lbl.pack(side=side, padx=pad)

        # Auto-scroll
        self.chat_output.update_idletasks()
        try:
            self.chat_output._parent_canvas.yview_moveto(1.0)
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
        """Esconde a seção atual (não destrói — permite troca instantânea)."""
        if self._current_section and self._current_section in self._section_frames:
            self._section_frames[self._current_section].pack_forget()
        # Destrói widgets órfãos que não pertencem a nenhuma seção cacheada
        cached = set(self._section_frames.values())
        for widget in self.main_area.winfo_children():
            if widget not in cached:
                widget.destroy()

    def _get_or_create_section(self, name):
        """Retorna (frame, is_new). Se já existe, mostra e retorna; se não, cria."""
        self.clear_main_area()
        self._current_section = name
        if name in self._section_frames:
            frame = self._section_frames[name]
            frame.pack(fill="both", expand=True)
            return frame, False
        frame = ctk.CTkFrame(self.main_area, fg_color=self.COLORS["bg"])
        frame.pack(fill="both", expand=True)
        self._section_frames[name] = frame
        return frame, True

    def _invalidate_section(self, name):
        """Remove seção do cache para forçar recriação na próxima visita."""
        if name in self._section_frames:
            try:
                self._section_frames[name].destroy()
            except Exception:
                pass
            del self._section_frames[name]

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
                self.desc_entry.configure(fg_color="#1c2333")
                self.after(500, lambda: self.desc_entry.configure(fg_color=original_bg))
