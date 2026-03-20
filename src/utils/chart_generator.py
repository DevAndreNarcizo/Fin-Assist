import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import datetime
from collections import defaultdict
import customtkinter as ctk

class ChartGenerator:
    def __init__(self):
        self.colors = {
            'income': '#3fb950',      # Verde
            'expense': '#f85149',     # Vermelho
            'investment': '#d29922'   # Amarelo
        }
    
    def create_monthly_pie_chart(self, transactions, master_frame):
        """Cria gráfico de pizza com distribuição financeira do mês"""
        # Filtra transações do mês atual
        now = datetime.datetime.now()
        transacoes_mes = []
        
        for t in transactions:
            data_str = t.get('date', '')
            try:
                # Tenta com hora completa
                data_dt = datetime.datetime.strptime(data_str, '%Y-%m-%d %H:%M:%S')
            except ValueError:
                try:
                    # Tenta só com data
                    data_dt = datetime.datetime.strptime(data_str, '%Y-%m-%d')
                except Exception:
                    continue
            if data_dt.month == now.month and data_dt.year == now.year:
                transacoes_mes.append(t)
        
        # Calcula valores por tipo
        valores = []
        labels = []
        cores = []
        
        for tipo in ['income', 'expense', 'investment']:
            valor = sum(float(t.get('amount', 0) or 0) for t in transacoes_mes if t.get('type') == tipo)
            if valor > 0:
                valores.append(valor)
                labels.append(tipo.capitalize())
                cores.append(self.colors[tipo])
        
        if sum(valores) == 0:
            return None
            
        # Cria o gráfico
        fig, ax = plt.subplots(figsize=(4, 4), dpi=100)
        ax.pie(valores, labels=labels, autopct='%1.1f%%', colors=cores, textprops={'color':"w", 'fontsize': 11})
        ax.set_title('Distribuicao Financeira do Mes', color='#ccc', fontsize=13, fontweight='bold', pad=12)
        fig.patch.set_facecolor('#161b22')
        
        # Cria canvas
        canvas = FigureCanvasTkAgg(fig, master=master_frame)
        canvas.draw()
        
        return canvas
    
    def create_expense_ranking(self, transactions, master_frame):
        """Cria ranking de gastos por categoria/subcategoria"""
        # Filtra transações do mês atual
        now = datetime.datetime.now()
        transacoes_mes = []
        
        for t in transactions:
            data_str = t.get('date', '')
            try:
                data_dt = datetime.datetime.strptime(data_str, '%Y-%m-%d %H:%M:%S')
            except ValueError:
                try:
                    data_dt = datetime.datetime.strptime(data_str, '%Y-%m-%d')
                except Exception:
                    continue
            if data_dt.month == now.month and data_dt.year == now.year:
                transacoes_mes.append(t)
        
        # Agrupa despesas por categoria/subcategoria
        gastos = defaultdict(float)
        for t in transacoes_mes:
            if t.get('type') == 'expense':
                chave = t.get('category', 'Sem Categoria')
                sub = t.get('subcategory')
                if sub:  # Subcategoria
                    chave += f" / {sub}"
                gastos[chave] += float(t.get('amount', 0) or 0)
        
        # Ordena do maior para o menor
        ranking = sorted(gastos.items(), key=lambda x: x[1], reverse=True)
        
        # Cria frame para o ranking
        ranking_frame = ctk.CTkFrame(master_frame, fg_color="transparent")
        ctk.CTkLabel(ranking_frame, text="Principais Gastos do Mes",
                    font=("Roboto", 14, "bold"), text_color="#fff").pack(anchor="w", pady=(10, 12), padx=10)

        if ranking:
            total_gastos = sum(v for _, v in ranking[:8])
            for i, (cat, val) in enumerate(ranking[:8]):
                item = ctk.CTkFrame(ranking_frame, fg_color="#1c2333" if i % 2 == 0 else "transparent", corner_radius=6)
                item.pack(fill="x", padx=10, pady=1)

                pct = (val / total_gastos * 100) if total_gastos > 0 else 0
                ctk.CTkLabel(item, text=cat, font=("Roboto", 12), text_color="#ddd",
                             anchor="w").pack(side="left", padx=(10, 0), pady=6)
                ctk.CTkLabel(item, text=f"R$ {val:,.2f}", font=("Roboto", 12, "bold"),
                             text_color="#f85149", anchor="e").pack(side="right", padx=(0, 10))
                ctk.CTkLabel(item, text=f"{pct:.0f}%", font=("Roboto", 10),
                             text_color="#777", anchor="e").pack(side="right", padx=(0, 8))
        else:
            ctk.CTkLabel(ranking_frame, text="Nenhuma despesa registrada.",
                         font=("Roboto", 12), text_color="#666").pack(anchor="w", padx=10, pady=20)
        
        return ranking_frame
    
    def create_monthly_charts(self, transactions, master_frame):
        """Cria layout completo com gráfico de pizza e ranking de gastos"""
        # Título da seção
        ctk.CTkLabel(master_frame, text="Visao Geral do Mes",
                     font=("Roboto", 16, "bold"), text_color="#fff").pack(anchor="w", padx=20, pady=(16, 8))

        # Layout: gráfico à esquerda, ranking à direita
        chart_content = ctk.CTkFrame(master_frame, fg_color="transparent")
        chart_content.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        chart_content.grid_columnconfigure(0, weight=1)
        chart_content.grid_columnconfigure(1, weight=1)
        chart_content.grid_rowconfigure(0, weight=1)

        # Gráfico de pizza
        pie_canvas = self.create_monthly_pie_chart(transactions, chart_content)
        if pie_canvas:
            pie_canvas.get_tk_widget().grid(row=0, column=0, padx=6, pady=6, sticky="nsew")
        else:
            empty_frame = ctk.CTkFrame(chart_content, fg_color="#1c2333", corner_radius=10)
            empty_frame.grid(row=0, column=0, padx=6, pady=6, sticky="nsew")
            ctk.CTkLabel(empty_frame, text="📊", font=("TkDefaultFont", 40), text_color="#444").pack(pady=(30, 8))
            ctk.CTkLabel(empty_frame, text="Sem transacoes no mes atual",
                         font=("Roboto", 13), text_color="#666").pack()
            ctk.CTkLabel(empty_frame, text="Adicione transacoes para ver os graficos.",
                         font=("Roboto", 11), text_color="#555").pack(pady=(4, 30))

        # Ranking de gastos
        ranking_frame = self.create_expense_ranking(transactions, chart_content)
        ranking_frame.grid(row=0, column=1, padx=6, pady=6, sticky="nsew")

        return chart_content