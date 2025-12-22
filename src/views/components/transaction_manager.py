import customtkinter as ctk
from src.utils.security import SecurityValidator, InputSanitizer
from src.utils.message_utils import MessageUtils
from src.utils.date_utils import parse_date_display_to_iso, parse_iso_to_display, get_current_date_display

class TransactionManager:
    """Componente responsável pelo gerenciamento de transações"""
    
    def __init__(self, parent, transaction_controller, ml_controller):
        self.parent = parent
        self.transaction_controller = transaction_controller
        self.ml_controller = ml_controller
        
        # Categorias
        self.categorias_receita = ["Salário", "Freelance", "Rendimentos", "Prêmios", "Outros"]
        self.categorias_despesa = ["Alimentação", "Transporte", "Moradia", "Educação", "Lazer", "Saúde", "Outros"]
        self.categorias_investimento = ["Ações", "FIIs", "CDB", "Tesouro Direto", "Outros"]
    
    def create_transaction_form(self, container):
        """Cria formulário de transações otimizado"""
        add_frame = ctk.CTkFrame(container, fg_color="#232323", corner_radius=15)
        add_frame.pack(fill="x", pady=(0, 20))
        
        # Header
        header = ctk.CTkFrame(add_frame, fg_color="#2b2b2b", height=40, corner_radius=15)
        header.pack(fill="x")
        ctk.CTkLabel(header, text="➕ Nova Movimentação", font=("Roboto", 14, "bold")).pack(side="left", padx=15, pady=8)
        
        # Form body
        form_body = ctk.CTkFrame(add_frame, fg_color="transparent")
        form_body.pack(fill="x", padx=15, pady=15)
        
        # Linha 1
        row1 = ctk.CTkFrame(form_body, fg_color="transparent")
        row1.pack(fill="x", pady=(0, 15))
        
        # Tipo
        col1 = ctk.CTkFrame(row1, fg_color="transparent")
        col1.pack(side="left", fill="x", expand=True, padx=(0, 10))
        ctk.CTkLabel(col1, text="Tipo", font=("Roboto", 12), text_color="#aaa").pack(anchor="w", pady=(0, 5))\n        self.tipo_var = ctk.StringVar(value="receita")
        ctk.CTkComboBox(col1, values=["receita", "despesa", "investimento"], 
                       variable=self.tipo_var, command=self.update_categoria_options).pack(fill="x")
        
        # Categoria
        col2 = ctk.CTkFrame(row1, fg_color="transparent")
        col2.pack(side="left", fill="x", expand=True, padx=(0, 10))
        ctk.CTkLabel(col2, text="Categoria", font=("Roboto", 12), text_color="#aaa").pack(anchor="w", pady=(0, 5))
        
        self.categoria_var = ctk.StringVar()
        self.categoria_combo = ctk.CTkComboBox(col2, values=self.categorias_receita, variable=self.categoria_var)
        self.categoria_combo.pack(fill="x")
        
        # Valor
        col3 = ctk.CTkFrame(row1, fg_color="transparent")
        col3.pack(side="left", fill="x", expand=True, padx=(0, 10))
        ctk.CTkLabel(col3, text="Valor (R$)", font=("Roboto", 12), text_color="#aaa").pack(anchor="w", pady=(0, 5))
        self.valor_entry = ctk.CTkEntry(col3, placeholder_text="0.00")
        self.valor_entry.pack(fill="x")
        
        # Data
        col4 = ctk.CTkFrame(row1, fg_color="transparent")
        col4.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(col4, text="Data", font=("Roboto", 12), text_color="#aaa").pack(anchor="w", pady=(0, 5))
        self.data_entry = ctk.CTkEntry(col4)
        self.data_entry.insert(0, get_current_date_display())
        self.data_entry.pack(fill="x")
        
        # Linha 2
        row2 = ctk.CTkFrame(form_body, fg_color="transparent")
        row2.pack(fill="x")
        
        # Descrição
        desc_frame = ctk.CTkFrame(row2, fg_color="transparent")
        desc_frame.pack(side="left", fill="x", expand=True, padx=(0, 10))
        ctk.CTkLabel(desc_frame, text="Descrição", font=("Roboto", 12), text_color="#aaa").pack(anchor="w", pady=(0, 5))
        self.desc_entry = ctk.CTkEntry(desc_frame, placeholder_text="Ex: Compras do mês...")
        self.desc_entry.pack(fill="x")
        
        # Botão
        btn_frame = ctk.CTkFrame(row2, fg_color="transparent")
        btn_frame.pack(side="left")
        ctk.CTkLabel(btn_frame, text="", font=("Roboto", 12)).pack(pady=(0, 5))  # Spacer
        ctk.CTkButton(btn_frame, text="Adicionar", command=self.add_transaction, 
                     height=32, fg_color="#4CAF50").pack()
        
        return add_frame
    
    def add_transaction(self):
        """Adiciona transação com validação robusta"""
        try:
            # Coleta dados
            tipo = self._tipo_para_en(self.tipo_var.get())
            categoria = self.categoria_var.get()
            valor = self.valor_entry.get()
            descricao = self.desc_entry.get()
            data = self.data_entry.get()
            
            # Validações
            if not categoria or not valor or not data:
                MessageUtils.show_error(self.parent, "Preencha todos os campos obrigatórios!")
                return
            
            # Valida valor
            is_valid, msg = SecurityValidator.validate_amount(valor)
            if not is_valid:
                MessageUtils.show_error(self.parent, msg)
                return
            
            valor = float(valor)
            
            # Valida data
            data_iso = parse_date_display_to_iso(data)
            if not data_iso:
                MessageUtils.show_error(self.parent, "Formato de data inválido! Use DD-MM-YYYY.")
                return
            
            # Sanitiza descrição
            descricao = SecurityValidator.sanitize_string(descricao, 200)
            
            # Adiciona transação
            if self.transaction_controller.add_transaction(tipo, categoria, valor, descricao, data_iso):\n                MessageUtils.show_success(self.parent, "Transação adicionada com sucesso!")
                self._clear_form()
            else:\n                MessageUtils.show_error(self.parent, "Erro ao adicionar transação!")
                
        except Exception as e:\n            MessageUtils.show_error(self.parent, f"Erro: {str(e)}")
    
    def _clear_form(self):
        """Limpa formulário após sucesso"""
        self.valor_entry.delete(0, 'end')
        self.desc_entry.delete(0, 'end')
        self.data_entry.delete(0, 'end')
        self.data_entry.insert(0, get_current_date_display())
    
    def update_categoria_options(self, *args):
        """Atualiza opções de categoria baseado no tipo"""
        tipo = self.tipo_var.get()
        if tipo == "receita":
            categorias = self.categorias_receita
        elif tipo == "despesa":
            categorias = self.categorias_despesa
        else:
            categorias = self.categorias_investimento
        
        self.categoria_combo.configure(values=categorias)
        if categorias:
            self.categoria_var.set(categorias[0])
    
    def _tipo_para_en(self, tipo):
        """Converte tipo PT para EN"""
        mapping = {"receita": "income", "despesa": "expense", "investimento": "investment"}
        return mapping.get(tipo.lower(), tipo)