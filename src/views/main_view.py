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
    
    def setup_ui(self):
        # Configuração do frame principal (Fundo bem escuro)
        self.configure(fg_color="#121212")
        
        # Barra lateral (Comprida/vertical)
        self.sidebar = ctk.CTkFrame(self, width=220, fg_color="#1a1a1a", corner_radius=0)
        self.sidebar.pack(side="left", fill="y", padx=0, pady=0)
        self.sidebar.pack_propagate(False) # Garante largura fixa
        
        # Área principal (Fundo levemente mais claro que sidebar ou igual ao main)
        self.main_area = ctk.CTkFrame(self, fg_color="#121212")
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
        self.active_btn = name
        for btn_name, frame in self.nav_buttons.items():
            if btn_name == name:
                frame.configure(fg_color="#1a3a1a", border_width=1, border_color="#4CAF50")
                frame._text_lbl.configure(text_color="#4CAF50")
                frame._icon_lbl.configure(text_color="#4CAF50")
            else:
                frame.configure(fg_color="transparent", border_width=0)
                frame._text_lbl.configure(text_color="#e0e0e0")
                frame._icon_lbl.configure(text_color="#aaaaaa")

    def _create_nav_item(self, key, icon, label, command):
        """Cria um item de navegação com ícone e texto perfeitamente alinhados."""
        frame = ctk.CTkFrame(self.sidebar, fg_color="transparent", corner_radius=8, height=45,
                             border_width=0, border_color="#4CAF50")
        frame.pack(pady=2, padx=12, fill="x")
        frame.pack_propagate(False)

        icon_lbl = ctk.CTkLabel(frame, text=icon, font=("TkDefaultFont", 18),
                                width=34, anchor="center", text_color="#aaaaaa")
        icon_lbl.pack(side="left", padx=(6, 2))

        text_lbl = ctk.CTkLabel(frame, text=label, font=("Roboto", 13),
                                anchor="w", text_color="#e0e0e0")
        text_lbl.pack(side="left", fill="x", expand=True)

        frame._icon_lbl = icon_lbl
        frame._text_lbl = text_lbl

        def click(e=None):
            command()
            self.set_active_tab(key)

        def enter(e):
            if getattr(self, 'active_btn', None) != key:
                frame.configure(fg_color="#252525")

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
            ctk.CTkLabel(logo_frame, text="Fin-Assist PRO", font=("Outfit", 18, "bold"), text_color="#fff").pack(pady=(10, 0))
        except Exception:
            ctk.CTkLabel(logo_frame, text="Fin-Assist PRO", font=("Outfit", 18, "bold"), text_color="#fff").pack()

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

        logout_icon = ctk.CTkLabel(logout_frame, text="🚪", font=("TkDefaultFont", 18),
                                   width=34, anchor="center", text_color="#ef9a9a")
        logout_icon.pack(side="left", padx=(6, 2))

        logout_text = ctk.CTkLabel(logout_frame, text="Sair", font=("Roboto", 13),
                                   anchor="w", text_color="#ef9a9a")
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
            font=("Roboto", 24, "bold"),
            text_color="#ffffff"
        ).pack(pady=20)

        # Loading placeholder enquanto os dados são buscados em background
        loading_label = ctk.CTkLabel(
            self.main_area,
            text="⏳ Carregando dados...",
            font=("Roboto", 14),
            text_color="#aaa"
        )
        loading_label.pack(pady=40)

        def _fetch():
            saldo = self.transaction_controller.get_balance()
            transacoes = self.transaction_controller.get_transactions()
            metas = self.goal_controller.get_goals()
            ml_prediction = self.ml_controller.predict_next_month_spending()
            return saldo, transacoes, metas, ml_prediction

        def _on_data(result):
            if result is None or self.closed:
                return
            if loading_label.winfo_exists():
                loading_label.destroy()
            _, transacoes, _, _ = result
            self.create_summary_cards(data=result)
            self.create_charts(transacoes=transacoes)

        self._run_db_async(_fetch, _on_data)
    
    def show_transactions(self):
        self.clear_main_area()
        
        # Título
        ctk.CTkLabel(self.main_area, text="Gerenciamento de Transações", font=("Outfit", 24, "bold"), text_color="#ffffff").pack(pady=(20, 10))

        # Container Principal
        content_frame = ctk.CTkFrame(self.main_area, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=20, pady=10)

        # --- Card de Adicionar Transação ---
        add_frame = ctk.CTkFrame(content_frame, fg_color="#232323", corner_radius=15)
        add_frame.pack(fill="x", pady=(0, 20))
        
        # Header do Card
        header = ctk.CTkFrame(add_frame, fg_color="#2b2b2b", height=40, corner_radius=15)
        header.pack(fill="x")
        ctk.CTkLabel(header, text="➕ Nova Movimentação", font=("Roboto", 14, "bold"), text_color="#fff").pack(side="left", padx=15, pady=8)

        # Corpo do Form (Usando Pack Row/Col para estabilidade total)
        form_body = ctk.CTkFrame(add_frame, fg_color="transparent")
        form_body.pack(fill="x", padx=15, pady=15)

        # ---> LINHA 1 <---
        row1 = ctk.CTkFrame(form_body, fg_color="transparent")
        row1.pack(fill="x", pady=(0, 15))

        # Coluna 1: Tipo
        col1 = ctk.CTkFrame(row1, fg_color="transparent")
        col1.pack(side="left", fill="x", expand=True, padx=(0, 10))
        ctk.CTkLabel(col1, text="Tipo", font=("Roboto", 12), text_color="#aaa").pack(anchor="w", pady=(0, 5))
        self.tipo_var = ctk.StringVar(value="receita")
        ctk.CTkComboBox(col1, values=["receita", "despesa", "investimento"], variable=self.tipo_var, command=self.update_categoria_options).pack(fill="x")

        # Coluna 2: Categoria
        col2 = ctk.CTkFrame(row1, fg_color="transparent")
        col2.pack(side="left", fill="x", expand=True, padx=(0, 10))
        ctk.CTkLabel(col2, text="Categoria", font=("Roboto", 12), text_color="#aaa").pack(anchor="w", pady=(0, 5))
        
        cat_inner = ctk.CTkFrame(col2, fg_color="transparent")
        cat_inner.pack(fill="x")
        self.categoria_var = ctk.StringVar()
        self.categoria_combo = ctk.CTkComboBox(cat_inner, values=self.categorias_receita, variable=self.categoria_var)
        self.categoria_combo.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(cat_inner, text="+", command=self.add_custom_category, width=30, fg_color="#333").pack(side="right", padx=(5, 0))

        # Coluna 3: Subcategoria
        col3 = ctk.CTkFrame(row1, fg_color="transparent")
        col3.pack(side="left", fill="x", expand=True, padx=(0, 10))
        ctk.CTkLabel(col3, text="Subcategoria (Opcional)", font=("Roboto", 12), text_color="#aaa").pack(anchor="w", pady=(0, 5))
        self.subcategoria_entry = ctk.CTkEntry(col3, placeholder_text="Ex: Uber")
        self.subcategoria_entry.pack(fill="x")

        # Coluna 4: Data
        col4 = ctk.CTkFrame(row1, fg_color="transparent")
        col4.pack(side="left", fill="x", expand=True, padx=(0, 0))
        ctk.CTkLabel(col4, text="Data", font=("Roboto", 12), text_color="#aaa").pack(anchor="w", pady=(0, 5))
        self.data_entry = ctk.CTkEntry(col4)
        self.data_entry.insert(0, get_current_date_display())
        self.data_entry.pack(fill="x")

        # ---> LINHA 2 <---
        row2 = ctk.CTkFrame(form_body, fg_color="transparent")
        row2.pack(fill="x")
        
        # Configura Grid para Row 2 (Descrição: 2 partes, Valor: 1 parte, Botão: 1 parte)
        row2.grid_columnconfigure(0, weight=2)
        row2.grid_columnconfigure((1, 2), weight=1)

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
        col_btn.grid(row=0, column=2, sticky="ew", padx=(0, 0))
        ctk.CTkLabel(col_btn, text="", font=("Roboto", 12)).pack(pady=(0, 5)) # Spacer para alinhar com labels
        ctk.CTkButton(col_btn, text="Adicionar Transação", command=self.add_transaction, height=32, fg_color="#4CAF50", hover_color="#43A047").pack(fill="x")


        # --- Card de Lista e Filtros ---
        list_frame = ctk.CTkFrame(content_frame, fg_color="#232323", corner_radius=15)
        list_frame.pack(fill="both", expand=True)

        # Filtros Toolbar
        filters = ctk.CTkFrame(list_frame, fg_color="#2b2b2b", height=50, corner_radius=15)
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
        
        ctk.CTkButton(filters, text="Aplicar", command=self.update_transaction_list, width=80, fg_color="#333", hover_color="#444").pack(side="left", padx=10)

        # Área da Tabela
        self.trans_list_frame = ctk.CTkScrollableFrame(list_frame, fg_color="transparent")
        self.trans_list_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.update_transaction_list()
    
    def create_transaction_form(self):
        pass # Substituído pelo card na show_transactions
    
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
            headers_frame = ctk.CTkFrame(self.trans_list_frame, fg_color="#1a1a2e", corner_radius=6)
            headers_frame.pack(fill="x", pady=(0, 4))
            # Pesos proporcionais: Data Tipo Categoria Subcat Valor Descrição Ações
            _col_weights = [2, 1, 2, 2, 2, 4, 1]
            for ci, w in enumerate(_col_weights):
                headers_frame.grid_columnconfigure(ci, weight=w)

            _header_anchors = ["center", "center", "center", "center", "e", "w", "center"]
            headers = ["Data", "Tipo", "Categoria", "Subcat.", "Valor", "Descrição", "Ações"]
            for i, h in enumerate(headers):
                ctk.CTkLabel(
                    headers_frame, text=h,
                    font=("Roboto", 12, "bold"), text_color="#90caf9",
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
        _col_weights = [2, 1, 2, 2, 2, 4, 1]

        for i, t in enumerate(transacoes):
            row = ctk.CTkFrame(
                self.trans_list_frame,
                fg_color="#242424" if i % 2 == 0 else "#1c1c1c",
                corner_radius=5
            )
            row.pack(fill="x", pady=1)
            for ci, w in enumerate(_col_weights):
                row.grid_columnconfigure(ci, weight=w)

            tid = t.get('id')
            tipo = t.get('type', '')
            valor = float(t.get('amount', 0) or 0)
            color_val = "#4CAF50" if tipo == "income" else "#EF5350" if tipo == "expense" else "#FFCA28"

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
            ctk.CTkLabel(row, text=f"R$ {valor:,.2f}", font=("Roboto", 12, "bold"), text_color=color_val, anchor="e").grid(
                row=0, column=4, sticky="ew", padx=_px)
            ctk.CTkLabel(row, text=desc_short, font=("Roboto", 12), text_color="#d0d0d0", anchor="w").grid(
                row=0, column=5, sticky="ew", padx=_px)

            actions_frame = ctk.CTkFrame(row, fg_color="transparent")
            actions_frame.grid(row=0, column=6, padx=(4, 8))

            ctk.CTkButton(actions_frame, text="✏", width=32, height=28, fg_color="#2a2a40",
                          hover_color="#3a3a60", font=("Roboto", 13),
                          command=lambda x=t: self.edit_transaction(x)).pack(side="left", padx=2)
            ctk.CTkButton(actions_frame, text="✕", width=32, height=28, fg_color="#5c1a1a",
                          hover_color="#c62828", font=("Roboto", 13, "bold"), text_color="#ff6b6b",
                          command=lambda x=tid: self.delete_transaction(x)).pack(side="left", padx=2)
    
    def show_goals(self):
        self.clear_main_area()
        
        # Título
        ctk.CTkLabel(self.main_area, text="Metas & Objetivos", font=("Outfit", 24, "bold"), text_color="#ffffff").pack(pady=(20, 10))

        # Container Principal
        content_frame = ctk.CTkFrame(self.main_area, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=20, pady=10)

        # --- Card de Adicionar Meta ---
        add_frame = ctk.CTkFrame(content_frame, fg_color="#232323", corner_radius=15)
        add_frame.pack(fill="x", pady=(0, 20))
        
        # Header do Card
        header = ctk.CTkFrame(add_frame, fg_color="#2b2b2b", height=40, corner_radius=15)
        header.pack(fill="x")
        ctk.CTkLabel(header, text="🎯 Definir Novo Objetivo", font=("Roboto", 14, "bold"), text_color="#fff").pack(side="left", padx=15, pady=8)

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

        ctk.CTkButton(form_body, text="Criar Meta", command=self.add_goal, width=120, fg_color="#FF9800", hover_color="#F57C00").grid(row=1, column=3, padx=15, pady=(2, 10), sticky="w")


        # --- Card de Lista de Metas ---
        list_frame = ctk.CTkFrame(content_frame, fg_color="#232323", corner_radius=15)
        list_frame.pack(fill="both", expand=True)
        
        # Header Lista
        list_header = ctk.CTkFrame(list_frame, fg_color="#2b2b2b", height=40, corner_radius=15)
        list_header.pack(fill="x")
        ctk.CTkLabel(list_header, text="🏆 Meus Objetivos", font=("Roboto", 14, "bold"), text_color="#fff").pack(side="left", padx=15, pady=8)

        # Área da Tabela
        self.goal_list_frame = ctk.CTkScrollableFrame(list_frame, fg_color="transparent")
        self.goal_list_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.update_goal_list_ui() # Função auxiliar para renderizar a lista

    def create_goal_form(self):
        pass # Substituído
    
    def create_goal_list(self):
        self.update_goal_list_ui() # Mantém compatibilidade com chamadas antigas

    def update_goal_list_ui(self):
        # Verifica se a frame da lista existe antes de tentar atualizar
        if not hasattr(self, 'goal_list_frame'):
            return

        # Limpa widgets
        for widget in self.goal_list_frame.winfo_children():
            widget.destroy()

        # Cabeçalho da Tabela
        headers_frame = ctk.CTkFrame(self.goal_list_frame, fg_color="transparent")
        headers_frame.pack(fill="x", pady=(0, 5))
        headers_frame.grid_columnconfigure((0,1,2,3,4,5,6), weight=1)
        headers_frame.grid_columnconfigure(4, weight=2)

        headers = ["Meta", "Valor Alvo", "Valor Atual", "Prazo", "Progresso", "Status", "Ações"]
        for i, h in enumerate(headers):
            ctk.CTkLabel(headers_frame, text=h, font=("Roboto", 12, "bold"), text_color="#90caf9").grid(row=0, column=i, sticky="ew")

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

        row = ctk.CTkFrame(self.goal_list_frame, fg_color="#2b2b2b" if i % 2 == 0 else "#1f1f1f", corner_radius=5)
        row.pack(fill="x", pady=2)
        row.grid_columnconfigure((0, 1, 2, 3, 4, 5, 6), weight=1)
        row.grid_columnconfigure(4, weight=2)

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

        ctk.CTkLabel(row, text=title, font=("Roboto", 12)).grid(row=0, column=0, pady=8)
        ctk.CTkLabel(row, text=f"R$ {valor_alvo:,.2f}", font=("Roboto", 12)).grid(row=0, column=1)
        ctk.CTkLabel(row, text=f"R$ {valor_atual:,.2f}", font=("Roboto", 12)).grid(row=0, column=2)
        ctk.CTkLabel(row, text=deadline, font=("Roboto", 12)).grid(row=0, column=3)

        p_bar = ctk.CTkProgressBar(row, height=8, width=100)
        p_bar.set(min(progresso_val, 1.0))
        p_bar.grid(row=0, column=4, sticky="ew", padx=10)

        status_color = "#66bb6a" if status == "completed" else "#ffa726"
        ctk.CTkLabel(row, text=status.upper(), font=("Roboto", 10, "bold"), text_color=status_color).grid(row=0, column=5)

        actions_frame = ctk.CTkFrame(row, fg_color="transparent")
        actions_frame.grid(row=0, column=6)

        ctk.CTkButton(actions_frame, text="✏️", width=30, height=25, fg_color="#333", hover_color="#555",
                      command=lambda m=meta: self.edit_goal(m)).pack(side="left", padx=2)
        ctk.CTkButton(actions_frame, text="🗑️", width=30, height=25, fg_color="#c62828", hover_color="#d32f2f",
                      command=lambda m=meta: self.delete_goal(m)).pack(side="left", padx=2)
    
    def show_reports(self):
        self.clear_main_area()
        
        # Título
        title_label = ctk.CTkLabel(
            self.main_area,
            text="Relatórios",
            font=("Roboto", 24, "bold"),
            text_color="#ffffff"
        )
        title_label.pack(pady=20)
        
        # Opções de relatório
        self.create_report_options()
    
    def show_chatbot(self):
        self.clear_main_area()
        
        # Título
        title_label = ctk.CTkLabel(
            self.main_area,
            text="Assistente Financeiro",
            font=("Roboto", 24, "bold"),
            text_color="#ffffff"
        )
        title_label.pack(pady=20)
        
        # Área de chat
        self.create_chat_area()
    
    def is_number(self, val):
        try:
            float(val)
            return True
        except Exception:
            return False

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
        # Limpa área de cards se já existir
        if hasattr(self, 'cards_frame'):
            self.cards_frame.destroy()

        # Frame principal do Dashboard com Grid mais espaçado
        self.cards_frame = ctk.CTkFrame(self.main_area, fg_color="transparent")
        self.cards_frame.pack(pady=20, padx=20, fill="both")

        # Imports locais para evitar ciclo se houver
        from src.views.components.modern_card import ModernInfoCard

        # Configura Grid: 4 colunas iguais com espaçamento
        self.cards_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)
        self.cards_frame.grid_rowconfigure((0, 1, 2), weight=0)
        self.cards_frame.grid_rowconfigure(2, minsize=20)  # Espaçamento extra

        # --- Dados: usa o resultado pré-buscado ou faz fetch síncrono como fallback ---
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

        # --- Linha 1: Cards Financeiros (Modernos) ---
        # Cores mais sóbrias e "Flat Design"
        card_data = [
            ("Saldo Total", f"R$ {saldo:,.2f}", "💵", "#1E1E1E", "#4CAF50"),         # Dark Gray com Texto Verde
            ("Receitas", f"R$ {receitas:,.2f}", "📈", "#1E1E1E", "#81C784"),        # Dark Gray com Texto Verde Claro
            ("Despesas", f"R$ {despesas:,.2f}", "📉", "#1E1E1E", "#E57373"),        # Dark Gray com Texto Vermelho
            ("Investido", f"R$ {investimentos:,.2f}", "🚀", "#1E1E1E", "#FFD54F")  # Dark Gray com Texto Amarelo
        ]

        for i, (titulo, valor, icon, bg, txt_color) in enumerate(card_data):
            card = ModernInfoCard(
                self.cards_frame, 
                title=titulo, 
                value=valor, 
                icon=icon, 
                color=bg, 
                text_color=txt_color,
                height=140
            )
            card.grid(row=0, column=i, padx=10, pady=10, sticky="nsew")

        # --- Linha 2: Insights ML & Previsões ---
        
        # ML Card Customizado para combinar
        ml_frame = ctk.CTkFrame(self.cards_frame, fg_color="#2D2D2D", corner_radius=20)
        ml_frame.grid(row=1, column=0, columnspan=2, padx=10, pady=20, sticky="nsew")
        
        ctk.CTkLabel(ml_frame, text="🧠 Previsão Inteligente", font=("Outfit", 16, "bold"), text_color="#BB86FC").pack(anchor="w", padx=20, pady=(20,5))
        
        ctk.CTkLabel(ml_frame, text=f"Gasto Previsto: R$ {prev_gastos:,.2f}", font=("Outfit", 24), text_color="#fff").pack(anchor="w", padx=20, pady=0)
        ctk.CTkLabel(ml_frame, text="Baseado no seu histórico recente de consumo.", font=("Roboto", 12), text_color="#aaa").pack(anchor="w", padx=20, pady=(5, 20))
        
        # Barra de confiança estilizada
        conf_frame = ctk.CTkFrame(ml_frame, fg_color="transparent")
        conf_frame.pack(fill="x", padx=20, pady=(0, 20))
        ctk.CTkLabel(conf_frame, text="Nível de Confiança da IA:", font=("Roboto", 11), text_color="#aaa").pack(side="left")
        
        # Cor da barra baseada na confiança
        conf_color = "#00E676" if prev_conf > 0.8 else "#FFEA00" if prev_conf > 0.5 else "#FF1744"
        conf_bar = ctk.CTkProgressBar(conf_frame, width=150, height=8, progress_color=conf_color)
        conf_bar.set(prev_conf)
        conf_bar.pack(side="left", padx=10)
        ctk.CTkLabel(conf_frame, text=f"{prev_conf*100:.0f}%", font=("Roboto", 11, "bold"), text_color=conf_color).pack(side="left")


        # Card de Dica/Status (Placeholder para futura expansão)
        tip_frame = ctk.CTkFrame(self.cards_frame, fg_color="#2D2D2D", corner_radius=20)
        tip_frame.grid(row=1, column=2, columnspan=2, padx=10, pady=20, sticky="nsew")
        
        ctk.CTkLabel(tip_frame, text="💡 Dica Financeira", font=("Outfit", 16, "bold"), text_color="#FFD740").pack(anchor="w", padx=20, pady=(20,5))
        ctk.CTkLabel(tip_frame, text="Mantenha seus gastos essenciais abaixo de 50% da renda.", font=("Roboto", 14), text_color="#eee", wraplength=300).pack(anchor="w", padx=20, pady=10)


        # --- Linha 3: Tabela de Metas ---
        self.goals_container = ctk.CTkFrame(self.cards_frame, fg_color="#232323", corner_radius=10)
        self.goals_container.grid(row=2, column=0, columnspan=4, padx=8, pady=20, sticky="nsew")

        ctk.CTkLabel(self.goals_container, text="Progresso das Metas", font=("Roboto", 18, "bold"), text_color="#fff").pack(anchor="w", padx=20, pady=15)

        # metas já vem do data pré-buscado
        if metas:
            headers_frame = ctk.CTkFrame(self.goals_container, fg_color="transparent")
            headers_frame.pack(fill="x", padx=15)
            headers_frame.grid_columnconfigure(3, weight=1) # Coluna da barra de progresso expande
            
            columns = ["Meta", "Valor Alvo", "Valor Atual", "Progresso", "Status"]
            widths = [150, 100, 100, 200, 100] # Pesos relativos
            
            for i, col in enumerate(columns):
                 ctk.CTkLabel(headers_frame, text=col, font=("Roboto", 12, "bold"), text_color="#90caf9", anchor="w").grid(row=0, column=i, sticky="w", padx=5)

            # Lista scrollável se houver muitas metas (opcional, aqui lista fixa simples)
            for i, meta in enumerate(metas[:5]): # Top 5 metas
                row_frame = ctk.CTkFrame(self.goals_container, fg_color="#2b2b2b" if i%2==0 else "#232323", height=40)
                row_frame.pack(fill="x", padx=15, pady=2)
                row_frame.grid_columnconfigure(3, weight=1)

                # Dados (Supabase retorna dicts, não tuplas)
                title = meta.get('title', 'Meta')
                target = float(meta.get('target_amount', 0) or 0)
                current = float(meta.get('current_amount', 0) or 0)
                status = meta.get('status', 'active')

                progresso_val = (current / target) if target > 0 else 0
                progresso_pct = min(progresso_val * 100, 100)
                
                # Dados na UI
                ctk.CTkLabel(row_frame, text=title, font=("Roboto", 12), text_color="#fff", anchor="w", width=120).grid(row=0, column=0, sticky="w", padx=5)
                ctk.CTkLabel(row_frame, text=f"R$ {target:.2f}", font=("Roboto", 12), text_color="#eee", anchor="w", width=80).grid(row=0, column=1, sticky="w", padx=5)
                ctk.CTkLabel(row_frame, text=f"R$ {current:.2f}", font=("Roboto", 12), text_color="#eee", anchor="w", width=80).grid(row=0, column=2, sticky="w", padx=5)
                
                # Barra de Progresso Customizada
                progress_bar = ctk.CTkProgressBar(row_frame, height=10, corner_radius=5)
                progress_bar.set(progresso_val if progresso_val <= 1 else 1)
                progress_bar.grid(row=0, column=3, sticky="we", padx=10)
                
                # Status (traduzido para PT-BR)
                _STATUS_PT = {"active": "Ativo", "completed": "Concluído", "paused": "Pausado", "cancelled": "Cancelado"}
                status_pt = _STATUS_PT.get(status.lower(), status.capitalize())
                status_color = "#66bb6a" if status.lower() in ("completed", "concluído") else "#ffa726"
                ctk.CTkLabel(row_frame, text=status_pt, font=("Roboto", 11, "bold"), text_color=status_color, anchor="w").grid(row=0, column=4, sticky="w", padx=5)


        else:
            ctk.CTkLabel(self.goals_container, text="Comece definindo suas metas financeiras na aba Metas!", font=("Roboto", 14), text_color="#bbb").pack(pady=30)


    def create_charts(self, transacoes=None):
        # Limpa área de gráficos se já existir
        if hasattr(self, 'chart_frame'):
            self.chart_frame.destroy()
        self.chart_frame = ctk.CTkFrame(self.main_area, fg_color="#232323")
        self.chart_frame.pack(pady=10, padx=10, fill="both", expand=True)

        # Usa o ChartGenerator para criar os gráficos
        from src.utils.chart_generator import ChartGenerator
        if transacoes is None:
            transacoes = self.transaction_controller.get_transactions()
        chart_gen = ChartGenerator()
        chart_gen.create_monthly_charts(transacoes, self.chart_frame)
    
    def create_transaction_form(self):
        pass  # Substituído pelo card inline em show_transactions


    def create_goal_form(self):
        # Formulário para adicionar metas
        form_frame = ctk.CTkFrame(self.main_area, fg_color="transparent")
        form_frame.pack(pady=10, padx=10, fill="x")

        ctk.CTkLabel(form_frame, text="Adicionar Meta", font=("Roboto", 16, "bold"), text_color="#fff").pack(anchor="w", pady=(0, 10))

        # Campos do formulário
        ctk.CTkLabel(form_frame, text="Nome da Meta:", font=("Roboto", 12), text_color="#fff").pack(anchor="w")
        self.meta_nome_entry = ctk.CTkEntry(form_frame, width=300)
        self.meta_nome_entry.pack(anchor="w", pady=5)

        ctk.CTkLabel(form_frame, text="Valor Alvo:", font=("Roboto", 12), text_color="#fff").pack(anchor="w")
        self.meta_valor_entry = ctk.CTkEntry(form_frame, width=300)
        self.meta_valor_entry.pack(anchor="w", pady=5)

        ctk.CTkLabel(form_frame, text="Prazo (DD-MM-YYYY):", font=("Roboto", 12), text_color="#fff").pack(anchor="w")
        self.meta_deadline_entry = ctk.CTkEntry(form_frame, width=300)
        self.meta_deadline_entry.pack(anchor="w", pady=5)

        ctk.CTkButton(form_frame, text="Adicionar Meta", command=self.add_goal, width=150).pack(anchor="w", pady=10)

    def create_goal_list(self):
        # Cria um frame separado para a lista de metas
        metas_frame = ctk.CTkFrame(self.main_area, fg_color="#232323")
        metas_frame.pack(pady=10, padx=10, fill="both", expand=True)

        # Cabeçalho da tabela
        headers = ["Meta", "Valor Alvo", "Valor Atual", "Prazo", "Progresso", "Editar", "Excluir"]
        for j, h in enumerate(headers):
            header = ctk.CTkLabel(metas_frame, text=h, font=("Roboto", 12, "bold"), text_color="#90caf9", fg_color="#1a1a1a", width=14)
            header.grid(row=0, column=j, padx=1, pady=1, sticky="nsew")
            metas_frame.grid_columnconfigure(j, weight=1)

        # Obtém as metas do controlador
        metas = self.goal_controller.get_goals()

        if not metas:
            ctk.CTkLabel(metas_frame, text="Nenhuma meta cadastrada.", font=("Roboto", 12), text_color="#bbb").grid(row=1, column=0, columnspan=len(headers), pady=10, sticky="nsew")
            return

        for i, meta in enumerate(metas):
            bg = "#232323" if i % 2 == 0 else "#1a1a1a"
            title = meta.get('title', 'Meta')
            valor_alvo = float(meta.get('target_amount', 0) or 0)
            valor_atual = float(meta.get('current_amount', 0) or 0)
            deadline_str = meta.get('deadline', '')
            status = meta.get('status', 'active')
            
            # Exibir prazo no formato DD-MM-YYYY
            try:
                from datetime import datetime as _dt
                deadline = _dt.strptime(deadline_str, '%Y-%m-%d').strftime('%d-%m-%Y') if deadline_str else ''
            except Exception:
                deadline = deadline_str or ''
                
            progresso = (valor_atual / valor_alvo) * 100 if valor_alvo > 0 else 0

            ctk.CTkLabel(metas_frame, text=title, font=("Roboto", 12), text_color="#fff", fg_color=bg).grid(row=i+1, column=0, padx=1, pady=1, sticky="nsew")
            ctk.CTkLabel(metas_frame, text=f"R$ {valor_alvo:.2f}", font=("Roboto", 12), text_color="#fff", fg_color=bg).grid(row=i+1, column=1, padx=1, pady=1, sticky="nsew")
            ctk.CTkLabel(metas_frame, text=f"R$ {valor_atual:.2f}", font=("Roboto", 12), text_color="#fff", fg_color=bg).grid(row=i+1, column=2, padx=1, pady=1, sticky="nsew")
            ctk.CTkLabel(metas_frame, text=deadline, font=("Roboto", 12), text_color="#fff", fg_color=bg).grid(row=i+1, column=3, padx=1, pady=1, sticky="nsew")
            ctk.CTkLabel(metas_frame, text=f"{progresso:.1f}%", font=("Roboto", 12), text_color="#fff", fg_color=bg).grid(row=i+1, column=4, padx=1, pady=1, sticky="nsew")

            edit_btn = ctk.CTkButton(metas_frame, text="Editar", width=60, command=lambda m=meta: self.edit_goal(m))
            edit_btn.grid(row=i+1, column=5, padx=1, pady=1, sticky="nsew")

            del_btn = ctk.CTkButton(metas_frame, text="Excluir", width=60, fg_color="#E53935", hover_color="#b71c1c", command=lambda m=meta: self.delete_goal(m))
            del_btn.grid(row=i+1, column=6, padx=1, pady=1, sticky="nsew")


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

    def create_chat_area(self):
        # Área de chat
        chat_frame = ctk.CTkFrame(self.main_area, fg_color="transparent")
        chat_frame.pack(pady=10, padx=10, fill="both", expand=True)

        # Título e descrição
        title_frame = ctk.CTkFrame(chat_frame, fg_color="transparent")
        title_frame.pack(fill="x", pady=(0, 10))
        
        ctk.CTkLabel(title_frame, text="🤖 Assistente Financeiro FinBot", font=("Roboto", 18, "bold"), text_color="#4CAF50").pack(anchor="w")
        ctk.CTkLabel(title_frame, text="Seu mentor financeiro pessoal - pergunte sobre economia, investimentos e metas!", 
                    font=("Roboto", 12), text_color="#bbb").pack(anchor="w", pady=(5, 0))

        # Sugestões de perguntas
        suggestions_frame = ctk.CTkFrame(chat_frame, fg_color="#2b2b2b")
        suggestions_frame.pack(fill="x", pady=(0, 10))
        
        ctk.CTkLabel(suggestions_frame, text="💡 Perguntas Sugeridas:", font=("Roboto", 14, "bold"), text_color="#fff").pack(anchor="w", padx=10, pady=(10, 5))
        
        # Botões de sugestões
        suggestions_buttons = ctk.CTkFrame(suggestions_frame, fg_color="transparent")
        suggestions_buttons.pack(fill="x", padx=10, pady=(0, 10))
        
        suggestions = [
            "Como economizar dinheiro?",
            "Onde investir meu dinheiro?",
            "Como sair do negativo?",
            "Dicas para orçamento",
            "Análise dos meus gastos"
        ]
        
        for i, suggestion in enumerate(suggestions):
            btn = ctk.CTkButton(suggestions_buttons, text=suggestion, 
                               command=lambda s=suggestion: self._ask_suggestion(s),
                               width=150, height=30, font=("Roboto", 10))
            btn.grid(row=i//3, column=i%3, padx=5, pady=2, sticky="w")

        # Área de entrada
        input_frame = ctk.CTkFrame(chat_frame, fg_color="transparent")
        input_frame.pack(fill="x", pady=(0, 10))
        
        self.chat_input = ctk.CTkEntry(input_frame, placeholder_text="Digite sua pergunta sobre finanças...", 
                                      width=500, height=40, font=("Roboto", 12))
        self.chat_input.pack(side="left", padx=(0, 10))
        self.chat_input.bind("<Return>", lambda e: self.send_chat_message())

        ctk.CTkButton(input_frame, text="Enviar", command=self.send_chat_message, 
                     width=100, height=40, font=("Roboto", 12, "bold")).pack(side="left")

        # Área de saída do chat
        self.chat_output = ctk.CTkScrollableFrame(chat_frame, width=700, height=400, fg_color="#232323")
        self.chat_output.pack(fill="both", expand=True, pady=(0, 10))
        
        # Mensagem de boas-vindas
        self._add_chat_message("FinBot", "👋 Olá! Sou seu assistente financeiro pessoal. Como posso te ajudar hoje?", "bot")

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
        # row=999 para garantir que fique no final da tabela
        error_label.grid(row=999, column=0, columnspan=8, pady=5)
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
            nome = nome_entry.get()
            valor_alvo = valor_entry.get()
            prazo = prazo_entry.get()

            if not nome or not valor_alvo or not prazo:
                print("Preencha todos os campos!")
                return

            try:
                valor_alvo = float(valor_alvo)
            except ValueError:
                print("Valor inválido! Insira um número válido.")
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
        self.clear_main_area()
        
        # Container principal
        container = ctk.CTkFrame(self.main_area, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=20, pady=10)

        # Header com ícone
        header = ctk.CTkFrame(container, fg_color="transparent")
        header.pack(fill="x", pady=(0, 15))
        ctk.CTkLabel(header, text="🤖", font=("Segoe UI Emoji", 32)).pack(side="left", padx=(0,10))
        
        header_text = ctk.CTkFrame(header, fg_color="transparent")
        header_text.pack(side="left")
        ctk.CTkLabel(header_text, text="FinBot IA", font=("Outfit", 20, "bold"), text_color="#fff").pack(anchor="w")
        ctk.CTkLabel(header_text, text="Seu assistente financeiro pessoal 24h", font=("Roboto", 12), text_color="#aaa").pack(anchor="w")

        # Área de Chat (Scrollable)
        self.chat_output = ctk.CTkScrollableFrame(container, fg_color="#1a1a1a", border_width=1, border_color="#333", corner_radius=15)
        self.chat_output.pack(fill="both", expand=True, pady=(0, 20))

        # Configura tags de layout para mensagens
        self.chat_output.grid_columnconfigure(0, weight=1)

        # Área de Input e Sugestões
        controls_area = ctk.CTkFrame(container, fg_color="transparent")
        controls_area.pack(fill="x")

        # Sugestões (Chips)
        suggestions_scroll = ctk.CTkScrollableFrame(controls_area, height=50, fg_color="transparent", orientation="horizontal")
        suggestions_scroll.pack(fill="x", pady=(0, 10))
        
        suggestions = ["💰 Como economizar?", "📈 Onde investir?", "🆘 Sair do vermelho", "📊 Analisar gastos", "🎯 Criar meta"]
        for sug in suggestions:
            ctk.CTkButton(
                suggestions_scroll, 
                text=sug, 
                command=lambda s=sug: self._ask_suggestion(s),
                font=("Roboto", 11),
                fg_color="#333",
                hover_color="#444",
                height=28,
                corner_radius=14
            ).pack(side="left", padx=5)

        # Input Field moderna
        input_frame = ctk.CTkFrame(controls_area, fg_color="#2b2b2b", corner_radius=25, height=50)
        input_frame.pack(fill="x")
        input_frame.pack_propagate(False) # Mantém altura fixa

        self.chat_input = ctk.CTkEntry(
            input_frame, 
            placeholder_text="Digite sua pergunta sobre finanças...", 
            font=("Roboto", 13),
            fg_color="transparent",
            border_width=0,
            height=40
        )
        self.chat_input.pack(side="left", fill="both", expand=True, padx=15, pady=5)
        self.chat_input.bind("<Return>", lambda e: self.send_chat_message())

        send_btn = ctk.CTkButton(
            input_frame, 
            text="➤", 
            width=40, 
            height=40, 
            corner_radius=20, 
            fg_color="#4CAF50", 
            hover_color="#43A047",
            command=self.send_chat_message
        )
        send_btn.pack(side="right", padx=5, pady=5)

        # Mensagem inicial
        self._add_chat_message("FinBot", "Olá! Sou o FinBot 🤖\nPosso te ajudar a organizar suas finanças, dar dicas de investimento ou analisar seus gastos. O que vamos fazer hoje?", "bot")

    def _add_chat_message(self, sender, message, message_type="bot"):
        # Frame da mensagem (Bolha)
        bubble_frame = ctk.CTkFrame(self.chat_output, fg_color="transparent")
        bubble_frame.pack(fill="x", pady=5, padx=10)

        # Cores e alinhamento
        if message_type == "user":
            bg_color = "#2e7d32" # Verde escuro
            text_color = "#ffffff"
            anchor = "e" # Alinha à direita
            justify = "right"
            margin_side = "left" # Empurra para direita
        elif message_type == "error":
            bg_color = "#c62828" # Vermelho
            text_color = "#ffffff"
            anchor = "w"
            justify = "left"
            margin_side = "right"
        else: # bot
            bg_color = "#333333" # Cinza
            text_color = "#dddddd"
            anchor = "w"
            justify = "left"
            margin_side = "right"

        # Bolha de conteúdo
        content = ctk.CTkLabel(
            bubble_frame, 
            text=message, 
            font=("Roboto", 13), 
            text_color=text_color, 
            fg_color=bg_color, 
            corner_radius=15,
            wraplength=500,
            justify="left" 
        )
        
        # Spacer para empurrar a bolha para o lado certo
        if anchor == "e":
            content.pack(side="right", padx=(50, 0)) # Margem na esquerda para não ocupar tudo
        else:
            content.pack(side="left", padx=(0, 50)) # Margem na direita para não ocupar tudo

        # Auto-scroll
        self.chat_output.update_idletasks()
        try:
             self.chat_output._parent_canvas.yview_moveto(1.0)
        except:
            pass
    
    def _split_preserving_line_breaks(self, text):
        """Divide o texto preservando quebras de linha explícitas"""
        if not text:
            return [""]
        
        # Divide por quebras de linha
        lines = text.split('\n')
        result = []
        
        for line in lines:
            # Se a linha for muito longa (mais de 80 caracteres), quebra por palavras
            if len(line) > 80:
                words = line.split()
                current_line = ""
                for word in words:
                    if len(current_line + " " + word) <= 80:
                        current_line += " " + word if current_line else word
                    else:
                        if current_line:
                            result.append(current_line)
                        current_line = word
                if current_line:
                    result.append(current_line)
            else:
                result.append(line)
        
        return result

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
        # Remove todos os widgets da área principal
        for widget in self.main_area.winfo_children():
            widget.destroy()

    def get_goals(self):
        # Exemplo de retorno esperado
        return [
            {"nome": "Meta 1", "valor_alvo": 1000, "valor_atual": 500, "deadline": "2025-12-31"},
            {"nome": "Meta 2", "valor_alvo": 2000, "valor_atual": 1500, "deadline": "2025-11-30"}
        ]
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
