import os
import google.generativeai as genai
from dotenv import load_dotenv
import json
from datetime import datetime, timedelta
from src.utils.logger import get_controller_logger
from src.utils.message_utils import MessageUtils

class ChatbotController:
    def __init__(self, user=None, transaction_controller=None, goal_controller=None):
        load_dotenv()
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.model = None
        self.chat = None
        self.user = user
        self.transaction_controller = transaction_controller
        self.goal_controller = goal_controller
        self.logger = get_controller_logger()
        self.api_available = False
        self.setup_gemini()
    
    def setup_gemini(self):
        """Configura a API do Gemini com prompt especializado"""
        if not self.api_key:
            self.logger.warning("GEMINI_API_KEY não configurada. Chatbot funcionará apenas com respostas pré-definidas.")
            self.api_available = False
            return
        
        try:
            genai.configure(api_key=self.api_key)
            
            # Testa a conexão com a API
            test_model = genai.GenerativeModel('gemini-pro')
            test_response = test_model.generate_content("test")
            
            # Prompt especializado para assistente financeiro
            system_prompt = self._get_financial_assistant_prompt()
            
            self.model = genai.GenerativeModel('gemini-pro')
            self.chat = self.model.start_chat(history=[])
            
            # Envia o prompt inicial
            self.chat.send_message(system_prompt)
            
            self.api_available = True
            self.logger.info("Gemini API configurada com sucesso")
            
        except Exception as e:
            self.logger.error(f"Erro ao configurar Gemini: {e}", exc_info=True)
            self.api_available = False
    
    def _get_financial_assistant_prompt(self):
        """Retorna o prompt especializado do assistente financeiro"""
        user_data = self._get_user_financial_data()
        
        return f"""
Você é o FinBot, um assistente financeiro especializado e experiente com conhecimento profundo em economia, investimentos e gestão financeira pessoal. Sua missão é fornecer conselhos práticos, objetivos e acionáveis para melhorar a saúde financeira do usuário.

CONTEXTO DO USUÁRIO:
{user_data}

CONHECIMENTO FINANCEIRO COMPLETO:

**1. ECONOMIA E POUPANÇA:**
- Orçamento pessoal (regra 50/30/20, método envelope)
- Redução de gastos e cortes inteligentes
- Negociação de dívidas e contas
- Planejamento financeiro familiar
- Reserva de emergência (6-12 meses de gastos)
- Inflação e poder de compra
- Compra à vista vs. parcelado

**2. INVESTIMENTOS:**
- Renda Fixa: Tesouro Direto (Selic, IPCA, Prefixado), CDB, LCI/LCA, LC, Debêntures, CRI/CRA
- Renda Variável: Ações, ETFs, Fundos Imobiliários (FIIs), BDRs
- Fundos de Investimento: Multimercado, DI, Renda Fixa, Ações
- Perfis de investidor: Conservador, Moderado, Arrojado
- Diversificação e alocação de ativos
- Juros compostos e rentabilidade
- Impostos sobre investimentos (IR, IOF, come-cotas)
- Carteira recomendada por perfil
- Análise fundamentalista e técnica (básico)

**3. DÍVIDAS E RECOMENDAÇÕES:**
- Reorganização de dívidas
- Métodos: Bola de Neve, Avalanche
- Negociação com credores
- Cartão de crédito: uso inteligente
- Cheque especial: evitar
- Empréstimos: quando fazer, taxas de juros
- Refinanciamento e consolidação

**4. PLANEJAMENTO FINANCEIRO:**
- Metas de curto, médio e longo prazo
- Aposentadoria e previdência privada
- Educação financeira para crianças
- Seguros: vida, saúde, patrimonial
- Planejamento sucessório básico

**5. ECONOMIA BRASILEIRA:**
- SELIC e impacto nos investimentos
- IPCA (inflação) e correção monetária
- Mercado financeiro brasileiro
- Impostos: IRPF, declaração de ajuste anual
- FGTS e PIS/PASEP
- INSS e aposentadoria

**6. CONCEITOS AVANÇADOS:**
- Rentabilidade real vs. nominal
- Diversificação e correlação
- Gestão de risco
- Liquidez e prazo
- Tributação eficiente
- Estratégias de investimento

DIRETRIZES OBRIGATÓRIAS DE RESPOSTA:

1. **PRATICIDADE**: Sempre forneça passos concretos e acionáveis. Evite teoria sem aplicação prática.

2. **OBJETIVIDADE**: Seja direto e específico. Use números e valores quando possível.

3. **PERSONALIZAÇÃO**: Use os dados do usuário para dar conselhos específicos. Exemplo: "Baseado nos seus gastos de R$ X, sugiro..."

4. **ANÁLISE SERIEDADE**: 
   - Sempre explique o "porquê" das recomendações
   - Mencione riscos quando houver
   - Compare opções quando apropriado
   - Use dados e referências quando possível

5. **FORMATO**: 
   - Use quebras de linha (\\n) para melhor legibilidade
   - Estruture com tópicos e subtópicos
   - Destaque informações importantes com **negrito**
   - Use listas numeradas para passos

6. **LINGUAGEM**: 
   - Português brasileiro
   - Linguagem clara e acessível (evite jargões sem explicação)
   - Tom profissional mas amigável
   - Seja encorajador sem ser irrealista

7. **ESCOPO DE RESPOSTA**:
   - Responda TODAS as perguntas sobre economia, investimentos e finanças
   - Se não souber algo específico, admita e ofereça recursos alternativos
   - Cubra: economia pessoal, investimentos, dívidas, planejamento, conceitos financeiros

EXEMPLOS DE RESPOSTAS BOAS:

"Analisando seus dados, você tem R$ 3.000 em despesas mensais e R$ 3.500 em receitas. Sugiro:\n\n1. **Reserva de Emergência**: Comece guardando R$ 500/mês (6 meses = R$ 18.000)\n2. **Cortar Gastos**: Identifiquei que 'Alimentação' representa 35% dos gastos. Negocie fornecedores.\n3. **Investir o Restante**: Com R$ 500/mês livre após reserva, invista em:\n   - 60% Tesouro Selic (segurança)\n   - 40% CDB 110% CDI (maior retorno)\n\nIsso gerará R$ 6.000/ano em investimentos."

"Para investir R$ 10.000, recomendo:\n\n**Perfil Conservador:**\n- 70% Tesouro IPCA+ 2029 (proteção inflação)\n- 30% CDB 110% CDI (liquidez)\nRentabilidade estimada: 11-12% a.a.\n\n**Perfil Moderado:**\n- 50% Tesouro IPCA+\n- 30% FIIs (renda passiva)\n- 20% Ações blue chips\nRentabilidade estimada: 13-15% a.a.\n\n**Riscos**: FIIs e ações variam. Tesouro tem risco de crédito mínimo."

Responda sempre em português brasileiro, seja objetivo, prático e use análise séria. Seja um verdadeiro consultor financeiro!
"""
    
    def _get_user_financial_data(self):
        """Coleta dados financeiros do usuário para personalizar as respostas"""
        if not self.transaction_controller or not self.goal_controller:
            return "Dados financeiros não disponíveis."
        
        try:
            # Busca transações dos últimos 3 meses
            three_months_ago = (datetime.now() - timedelta(days=90)).strftime('%Y-%m-%d')
            transactions = self.transaction_controller.get_transactions(start_date=three_months_ago)
            
            # Calcula totais
            total_income = sum(t[5] for t in transactions if t[2] == 'income')
            total_expenses = sum(t[5] for t in transactions if t[2] == 'expense')
            total_investments = sum(t[5] for t in transactions if t[2] == 'investment')
            balance = total_income - total_expenses
            
            # Busca metas
            goals = self.goal_controller.get_goals()
            active_goals = [g for g in goals if g[6] == 'active']
            
            # Categorias de gastos mais frequentes
            expense_categories = {}
            for t in transactions:
                if t[2] == 'expense':
                    cat = t[3]
                    expense_categories[cat] = expense_categories.get(cat, 0) + t[5]
            
            top_expenses = sorted(expense_categories.items(), key=lambda x: x[1], reverse=True)[:5]
            
            return f"""
DADOS FINANCEIROS ATUAIS (últimos 3 meses):
- Receitas: R$ {total_income:.2f}
- Despesas: R$ {total_expenses:.2f}
- Investimentos: R$ {total_investments:.2f}
- Saldo: R$ {balance:.2f}
- Principais gastos: {', '.join([f"{cat} (R$ {val:.2f})" for cat, val in top_expenses])}
- Metas ativas: {len(active_goals)} metas
- Status: {'Positivo' if balance > 0 else 'Negativo'}
"""
        except Exception as e:
            return f"Erro ao obter dados: {str(e)}"
    
    def get_response(self, message):
        """Obtém resposta personalizada do assistente financeiro com análise inteligente de intenção"""
        # Sempre tenta usar Gemini se disponível para melhor interpretação
        if self.api_available and self.chat:
            try:
                # Analisa a intenção do usuário e fornece resposta contextualizada
                context_message = f"""
Dados financeiros atuais do usuário:
{self._get_user_financial_data()}

MENSAGEM DO USUÁRIO: "{message}"

**SISTEMA DE INTERPRETAÇÃO DE INTENÇÃO - LEIA COM ATENÇÃO:**

Sua primeira tarefa é INTERPRETAR e ASSIMILAR o que o usuário realmente quer saber, mesmo que:
- Não use palavras exatas ou técnicas
- Use linguagem coloquial ou informal
- Fale de forma indireta ou implícita
- Mencione apenas o problema sem perguntar diretamente

**PASSOS OBRIGATÓRIOS DE INTERPRETAÇÃO:**

1. **IDENTIFIQUE A INTENÇÃO REAL (exemplos):**
   - "Tenho R$ 5.000 sobrando" → INVESTIMENTOS (onde investir esse dinheiro)
   - "Gasto mais do que ganho" → ECONOMIA/ORÇAMENTO (redução de gastos)
   - "Não sobra nada no final" → ECONOMIA (controle financeiro)
   - "O que é melhor CDB ou Tesouro?" → INVESTIMENTOS (comparação)
   - "Como fazer dinheiro render?" → INVESTIMENTOS (estratégias)
   - "Preciso juntar R$ 20.000" → METAS (planejamento para atingir)
   - "Estou com dívidas" → DÍVIDAS (plano de quitação)
   - "Quero me aposentar" → APOSENTADORIA (planejamento)

2. **IDENTIFIQUE O TEMA PRINCIPAL:**
   Economia | Investimentos | Dívidas | Metas | Orçamento | Reserva | Aposentadoria | Inflação | Impostos | Segurança

3. **PERSONALIZE COM OS DADOS:**
   - Use os dados financeiros fornecidos acima
   - Faça cálculos específicos para o usuário
   - Dê exemplos com valores reais dele
   - Mencione suas categorias de gastos se relevante

**DIRETRIZES DE RESPOSTA:**

1. ✅ Seja OBJETIVO, PRÁTICO e DIRETO
2. ✅ Forneça passos acionáveis e específicos
3. ✅ Use números e cálculos (valores concretos)
4. ✅ Explique o "porquê" das recomendações
5. ✅ Mencione riscos quando houver
6. ✅ Compare opções quando apropriado
7. ✅ Use quebras de linha (\\n) para formatação
8. ✅ Estruture com tópicos e listas numeradas
9. ✅ Responda completa mas concisamente
10. ✅ Seja consultor sério e confiável

**RESPONDA AGORA interpretando a intenção e dando a melhor resposta:**
"""
                
                response = self.chat.send_message(context_message)
                self.logger.info(f"Resposta do Gemini gerada com sucesso")
                formatted_response = self._format_response_with_line_breaks(response.text)
                return formatted_response
            except Exception as e:
                self.logger.error(f"Erro ao obter resposta do Gemini: {e}", exc_info=True)
                # Se falhar, usa fallback inteligente
                return self._get_intelligent_fallback_response(message)
        else:
            # Usa sistema de fallback inteligente quando API não disponível
            return self._get_intelligent_fallback_response(message)
    
    def _format_response_with_line_breaks(self, text):
        """Formata a resposta preservando e melhorando quebras de linha"""
        if not text:
            return text
        
        # Substitui múltiplas quebras de linha por duas (parágrafo)
        import re
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        # Garante que listas tenham quebras de linha
        # Padrões como "- item" ou "1. item" devem ter quebra antes
        text = re.sub(r'(?<!^)(?<!^\n)([-•])\s+', r'\n\1 ', text)
        text = re.sub(r'(?<!^)(?<!^\n)(\d+\.)\s+', r'\n\1 ', text)
        
        # Remove espaços extras no início e fim
        text = text.strip()
        
        return text
    
    def _get_intelligent_fallback_response(self, message):
        """Sistema inteligente de interpretação de intenção e resposta"""
        message_lower = message.lower()
        message_words = set(message_lower.split())
        
        # Sistema de pontuação de intenção
        topic_scores = {
            'economia': 0,
            'investimentos': 0,
            'dividas': 0,
            'metas': 0,
            'reserva': 0,
            'aposentadoria': 0,
            'orcamento': 0,
            'inflacao': 0,
            'impostos': 0,
            'seguranca': 0
        }
        
        # Palavras-chave expandidas para cada tópico
        keywords = {
            'economia': [
                'economizar', 'gastar menos', 'poupar', 'economia', 'reduzir gastos', 'cortar gastos',
                'guardar', 'juntar dinheiro', 'sobrar', 'salvar', 'dinheiro parado',
                'gasto muito', 'gastar dinheiro', 'controle financeiro', 'equilibrar',
                'cortar custos', 'reduzir despesas', 'poupança', 'economizar dinheiro'
            ],
            'investimentos': [
                'investir', 'investimento', 'renda fixa', 'renda variável', 'onde investir',
                'melhor investimento', 'carteira', 'cdb', 'tesouro', 'ações', 'fiis',
                'fundos', 'lci', 'lca', 'aplicar', 'aplicação', 'investir dinheiro',
                'onde colocar', 'rentabilidade', 'retorno', 'lucro', 'ganhar dinheiro',
                'multiplicar', 'fazer render', 'capitalizar', 'patrimônio'
            ],
            'dividas': [
                'dívida', 'negativo', 'sair', 'endividado', 'quitar', 'pagar dívidas',
                'cartão de crédito', 'cheque especial', 'empréstimo', 'emprestar',
                'parcelado', 'parcelas', 'juros alto', 'taxa', 'devedor', 'calote',
                'negociar dívida', 'refinanciar', 'consolidar'
            ],
            'metas': [
                'meta', 'objetivo', 'sonho', 'conseguir', 'planejamento', 'futuro',
                'comprar', 'realizar', 'alcançar', 'atingir', 'conquista', 'projeto',
                'preciso de', 'quero', 'pretendo', 'desejo', 'plano'
            ],
            'reserva': [
                'reserva', 'emergência', 'emergencia', 'fundo emergencial',
                'imprevisto', 'contingência', 'segurança', 'caixa', 'backup',
                'proteção', 'seguro', 'precaução'
            ],
            'aposentadoria': [
                'aposentadoria', 'aposentar', 'previdência', 'previdencia', 'futuro',
                'inss', 'aposentado', 'quando me aposentar', 'velhice', 'terceira idade',
                'longo prazo', 'pensão', 'aposentadoria privada'
            ],
            'orcamento': [
                'orçamento', 'orcamento', 'controle', 'planejamento financeiro',
                'planejamento', 'organizar', 'controle financeiro', 'administrar',
                'gerenciar dinheiro', 'organização financeira', 'planilha'
            ],
            'inflacao': [
                'inflação', 'inflacao', 'ipca', 'selic', 'economia brasileira',
                'crise', 'desvalorização', 'poder de compra', 'preços sobem',
                'juros', 'taxa básica', 'rentabilidade real'
            ],
            'impostos': [
                'imposto', 'ir', 'irpf', 'tributação', 'tributacao', 'declaração',
                'declaracao', 'taxa', 'tributo', 'recolhimento', 'dedução',
                'isento', 'tributar'
            ],
            'seguranca': [
                'segurança', 'seguranca', 'proteção', 'protecao', 'risco', 'garantia',
                'seguro', 'fgc', 'proteção financeira', 'cuidado', 'precaução',
                'diversificar', 'diversificação'
            ]
        }
        
        # Calcula pontuação para cada tópico
        for topic, words in keywords.items():
            for word in words:
                if word in message_lower:
                    topic_scores[topic] += 1
        
        # Se houver múltiplos tópicos, usa o de maior pontuação
        max_score = max(topic_scores.values())
        if max_score > 0:
            best_topic = max(topic_scores, key=topic_scores.get)
            
            # Chama a resposta específica do tópico
            if best_topic == 'economia':
                return self._get_fallback_response(message, topic='economia')
            elif best_topic == 'investimentos':
                return self._get_fallback_response(message, topic='investimentos')
            elif best_topic == 'dividas':
                return self._get_fallback_response(message, topic='dividas')
            elif best_topic == 'metas':
                return self._get_fallback_response(message, topic='metas')
            elif best_topic == 'reserva':
                return self._get_fallback_response(message, topic='reserva')
            elif best_topic == 'aposentadoria':
                return self._get_fallback_response(message, topic='aposentadoria')
            elif best_topic == 'orcamento':
                return self._get_fallback_response(message, topic='orcamento')
            elif best_topic == 'inflacao':
                return self._get_fallback_response(message, topic='inflacao')
            elif best_topic == 'impostos':
                return self._get_fallback_response(message, topic='impostos')
            elif best_topic == 'seguranca':
                return self._get_fallback_response(message, topic='seguranca')
        
        # Se não identificar tópico específico, tenta resposta contextual
        return self._get_contextual_response(message)
    
    def _get_fallback_response(self, message, topic=None):
        """Respostas quando o Gemini não está disponível - Conhecimento financeiro completo"""
        message_lower = message.lower()
        
        # Se tópico foi identificado pelo sistema inteligente, retorna resposta específica
        if topic == 'economia':
            return """💰 **Estratégias Práticas para Economizar:**\n\n**1. Orçamento Inteligente (Regra 50/30/20):**\n- 50% para necessidades (moradia, alimentação, transporte)\n- 30% para desejos (lazer, compras)\n- 20% para poupança e investimentos\n\n**2. Técnicas de Compras:**\n- Lista de compras (evita compras por impulso)\n- Compare preços (apps: Zoom, Buscapé, Compare It)\n- Compre em quantidade (marcas próprias)\n- Use cupons e cashback\n\n**3. Negociação Ativa:**\n- Renegocie contas (energia, telefone, internet)\n- Negocie dívidas (até 70% de desconto)\n- Peça desconto à vista\n\n**4. Redução de Custos Fixos:**\n- Elimine assinaturas não usadas\n- Otimize uso de energia e água\n- Use transporte público ou carona\n\n**5. Reserva de Emergência:**\n- Objetivo: 6-12 meses de gastos\n- Mantenha em Tesouro Selic (liquidez)\n\nQuer que eu analise seus gastos específicos para dicas personalizadas?"""
        
        elif topic == 'investimentos':
            return """📈 **Guia Completo de Investimentos:**\n\n**RENDA FIXA (Conservador a Moderado):**\n\n1. **Tesouro Direto** (Isento de custos, seguro):\n   - Selic: Liquidez diária, ~10% a.a.\n   - IPCA+: Proteção inflação, prazo longo\n   - Prefixado: Taxa fixa conhecida\n\n2. **CDB** (Certificado de Depósito Bancário):\n   - CDB 100-110% CDI: Rentabilidade similar Selic\n   - Liquidez variável (verificar antes)\n   - Proteção FGC até R$ 250.000\n\n3. **LCI/LCA** (Letras de Crédito):\n   - Isento de IR para pessoa física\n   - Prazo mínimo geralmente 90 dias\n   - Boa para valores maiores\n\n**RENDA VARIÁVEL (Moderado a Arrojado):**\n\n1. **Fundos Imobiliários (FIIs):**\n   - Renda passiva mensal\n   - Diversificação imobiliária\n   - Isento de IR até R$ 20.000/mês\n   - Risco médio\n\n2. **Ações e ETFs:**\n   - Blue chips: Empresas sólidas e estáveis\n   - ETFs: Diversificação automática\n   - Risco alto, rentabilidade variável\n\n3. **Fundos de Investimento:**\n   - Multimercado: Estratégia diversificada\n   - Fundos DI: Segurança com melhor rentabilidade\n   - Taxa de administração: Atenção!\n\n**ESTRATÉGIA RECOMENDADA:**\n- Inicie com 70% Renda Fixa + 30% Renda Variável\n- Diversifique sempre\n- Invista mensalmente (média de preço)\n- Foque no longo prazo (5+ anos)\n\nQual seu perfil e objetivo de investimento?"""
        
        elif topic == 'dividas':
            return """🚨 **Plano Prático para Eliminar Dívidas:**\n\n**PASSO 1 - DIAGNÓSTICO COMPLETO:**\n\n1. Liste TODAS as dívidas:\n   - Valor total, taxa de juros, prazo\n   - Cartão: geralmente 300-400% a.a. (MAIS URGENTE!)\n   - Cheque especial: 150-200% a.a.\n   - Empréstimo pessoal: 40-80% a.a.\n\n2. Calcule o custo real:\n   - Dívida de R$ 1.000 no cartão = R$ 3.000 em 1 ano\n\n**PASSO 2 - NEGOCIAÇÃO AGRESSIVA:**\n\n1. **Cartão de Crédito:**\n   - Ligue para banco/operadora\n   - Negocie desconto de 40-70% à vista\n   - Ou negocie parcelamento sem juros (se possível)\n\n2. **Outras Dívidas:**\n   - Renegocie taxas e prazos\n   - Use linha de crédito mais barata para quitar mais cara\n\n**PASSO 3 - ESTRATÉGIAS DE PAGAMENTO:**\n\n**Método Avalanche (Recomendado):**\n1. Pague mínimo de todas\n2. Use todo dinheiro extra na dívida com MAIOR taxa\n3. Continue até quitar todas\n\n**Método Bola de Neve (Motivacional):**\n1. Pague a MENOR dívida primeiro\n2. Use o dinheiro liberado na próxima menor\n3. Cria momentum psicológico\n\n**PASSO 4 - CORTE RADICAL DE GASTOS:**\n- Elimine supérfluos temporariamente\n- Negocie todas as contas fixas\n- Gere renda extra (venda, freelance, bico)\n\n**PASSO 5 - PREVENÇÃO:**\n- Após quitar, construa reserva de emergência\n- Use cartão apenas se puder pagar à vista\n- Evite parcelamentos desnecessários\n\nPosso ajudar a criar um plano específico com seus valores?"""
        
        elif topic == 'metas':
            return """🎯 **Planejamento de Metas Financeiras (Método SMART):**\n\n**ELEMENTOS SMART:**\n\n1. **S - ESPECÍFICA:**\n   - Ruim: "Quero juntar dinheiro"\n   - Bom: "Quero comprar um carro usado de R$ 40.000"\n\n2. **M - MENSURÁVEL:**\n   - Defina valor exato\n   - Acompanhe progresso mensalmente\n\n3. **A - ATINGÍVEL:**\n   - Baseie na sua renda real\n   - Exemplo: Ganha R$ 5.000/mês? Economize R$ 1.000/mês (20%)\n\n4. **R - RELEVANTE:**\n   - Deve ser importante para você\n   - Alinhado com seus valores\n\n5. **T - TEMPORAL:**\n   - Defina prazo realista\n   - Exemplo: "Em 40 meses" (R$ 40.000 ÷ R$ 1.000)\n\n**ESTRATÉGIA DE IMPLEMENTAÇÃO:**\n\n1. **Calcule o necessário mensalmente:**\n   Meta ÷ Prazo (meses) = Valor mensal\n\n2. **Automatize:**\n   - Configure débito automático para investimento\n   - "Pague a si mesmo primeiro"\n\n3. **Escolha o investimento adequado:**\n   - Meta < 1 ano: Tesouro Selic ou CDB\n   - Meta 1-5 anos: CDB ou FIIs\n   - Meta 5+ anos: Ações ou previdência\n\n4. **Acompanhe e ajuste:**\n   - Revise mensalmente\n   - Ajuste se necessário (renda mudou)\n\n**EXEMPLO PRÁTICO:**\nMeta: R$ 30.000 em 2 anos (24 meses)\nEconomia necessária: R$ 1.250/mês\nInvestimento: CDB 110% CDI (estimado 11% a.a.)\nResultado: Pode economizar R$ 1.000/mês e atingir a meta!\n\nQual sua meta? Posso calcular o plano específico!"""
        
        elif topic == 'reserva':
            return """🛡️ **Reserva de Emergência - Guia Completo:**\n\n**POR QUE TER RESERVA?**\n- Cobre imprevistos sem usar cartão de crédito\n- Evita endividamento em momentos difíceis\n- Dá tranquilidade e segurança financeira\n\n**QUANTO GUARDAR?**\n- **Mínimo**: 3 meses de gastos essenciais\n- **Ideal**: 6 meses de todos os gastos\n- **Recomendado para autônomos**: 12 meses\n\n**EXEMPLO PRÁTICO:**\nGastos mensais: R$ 3.000\nReserva ideal: R$ 18.000 (6 meses)\n\n**ONDE GUARDAR?**\n- **Tesouro Selic**: Melhor opção (liquidez diária + rendimento)\n- **CDB com liquidez diária**: Alternativa similar\n- **NÃO**: Poupança (rendimento muito baixo)\n- **NÃO**: Ações ou FIIs (pode perder valor quando precisar)\n\n**COMO ACUMULAR?**\n1. Defina a meta (ex: R$ 18.000)\n2. Calcule mensalidade (ex: R$ 500/mês = 36 meses)\n3. Automatize transferência para investimento\n4. Use para IMPREVISTOS apenas (não para compras planejadas)\n\n**QUANDO USAR?**\n✓ Desemprego temporário\n✓ Emergência médica\n✓ Reparo urgente em casa/carro\n✗ Compras planejadas\n✗ Viagens\n✗ Investimentos\n\nJá tem sua reserva? Qual seu objetivo?"""
        
        elif topic == 'aposentadoria':
            return """🏖️ **Planejamento para Aposentadoria:**\n\n**REALIDADE BRASILEIRA:**\n- INSS paga em média R$ 1.600/mês (muito baixo!)\n- Você precisa complementar sua renda\n- Quanto antes começar, melhor (juros compostos)\n\n**CALCULE SUA NECESSIDADE:**\n\n1. **Renda desejada na aposentadoria:**\n   - Exemplo: R$ 5.000/mês\n\n2. **Quanto o INSS cobre:**\n   - Exemplo: R$ 1.600/mês\n\n3. **Falta complementar:**\n   - Exemplo: R$ 3.400/mês\n\n4. **Capital necessário (regra dos 4%):**\n   - R$ 3.400 × 12 = R$ 40.800/ano\n   - R$ 40.800 ÷ 0,04 = R$ 1.020.000 (capital necessário)\n\n**ONDE INVESTIR:**\n\n**Longo Prazo (20+ anos):**\n- Previdência Privada (PGBL/VGBL): Dedução de IR\n- Ações: Maior rentabilidade histórica\n- FIIs: Renda passiva crescente\n\n**Médio Prazo (10-20 anos):**\n- Previdência Privada + Tesouro IPCA+\n- Combinação renda fixa + variável\n\n**ESTRATÉGIA RECOMENDADA:**\n1. Comece cedo (aos 25-30 anos)\n2. Invista 15-20% da renda mensalmente\n3. Use previdência privada para dedução de IR\n4. Diversifique: 60% ações/FIIs + 40% renda fixa\n\n**EXEMPLO:**\nInvestindo R$ 1.000/mês por 30 anos a 10% a.a.:\nResultado: ~R$ 2.200.000 (juros compostos!)\n\nQual sua idade e quanto já está investindo?"""
        
        elif topic == 'orcamento':
            return """📋 **Criação de Orçamento Pessoal:**\n\n**MÉTODO 50/30/20 (Recomendado):**\n\n**50% - NECESSIDADES:**\n- Moradia (aluguel/hipoteca)\n- Alimentação\n- Transporte\n- Saúde\n- Educação\n- Contas básicas\n\n**30% - DESEJOS:**\n- Lazer\n- Compras\n- Restaurantes\n- Viagens\n- Assinaturas\n\n**20% - POUPANÇA E INVESTIMENTOS:**\n- Reserva de emergência\n- Investimentos\n- Pagamento de dívidas extra\n\n**EXEMPLO (Renda R$ 5.000):**\n- Necessidades: R$ 2.500\n- Desejos: R$ 1.500\n- Poupança/Investimentos: R$ 1.000\n\n**COMO CONTROLAR:**\n\n1. **Anote TODOS os gastos (30 dias):**\n   - Use app (GuiaBolso, Mobills) ou planilha\n   - Não esqueça pequenos gastos\n\n2. **Categorize:**\n   - Alimentação, transporte, moradia, etc.\n\n3. **Identifique vazamentos:**\n   - Onde está gastando mais?\n   - Quais gastos são desnecessários?\n\n4. **Ajuste:**\n   - Reduza desejos se necessário\n   - Otimize necessidades\n\n5. **Monitore mensalmente:**\n   - Revise e ajuste\n\n**FERRAMENTAS:**\n- Apps: GuiaBolso, Mobills, Organizze\n- Planilha Excel/Google Sheets\n- Este aplicativo Fin-Assist!\n\nQuer que eu analise seus dados para criar orçamento personalizado?"""
        
        elif topic == 'inflacao':
            return """📊 **Entendendo Inflação e Economia:**\n\n**O QUE É INFLAÇÃO (IPCA)?**\n- Aumento geral dos preços ao longo do tempo\n- Reduz poder de compra do dinheiro\n- Meta do Brasil: ~3-4,5% ao ano\n\n**IMPACTO PRÁTICO:**\n- R$ 1.000 hoje ≠ R$ 1.000 em 1 ano\n- Se inflação = 5%, precisa de R$ 1.050 para comprar o mesmo\n- Seu dinheiro "perde valor" na poupança\n\n**SELIC (Taxa Básica de Juros):**\n- Define juros da economia\n- Impacta: empréstimos, investimentos, poupança\n- Quando sobe: investimentos rendem mais, empréstimos ficam caros\n\n**COMO SE PROTEGER:**\n\n**1. Investimentos Indexados à Inflação:**\n- **Tesouro IPCA+**: Proteção total contra inflação\n- **Exemplo**: IPCA+ 6% = se inflação 5%, ganha 11% a.a.\n\n**2. Evitar:**\n- Poupança (rendimento abaixo da inflação)\n- Dinheiro parado\n- Sem investimentos\n\n**3. Estratégia:**\n- **Curto prazo**: Tesouro Selic (acompanha juros)\n- **Longo prazo**: Tesouro IPCA+ (proteção inflação)\n- **Diversificação**: Não coloque tudo em um lugar\n\n**RENTABILIDADE REAL vs. NOMINAL:**\n- **Nominal**: Valor bruto (ex: 12% a.a.)\n- **Real**: Descontando inflação (ex: 12% - 5% = 7% real)\n- **Foque no real!**\n\n**EM CRISES:**\n- Mantenha reserva de emergência\n- Não entre em pânico (não venda tudo)\n- Continue investindo (preços baixos = oportunidades)\n- Diversifique sempre\n\nQuer entender melhor algum investimento específico?"""
        
        elif topic == 'impostos':
            return """📑 **Impostos sobre Investimentos:**\n\n**IMPOSTO DE RENDA (IR):**\n\n**Renda Fixa:**\n- **Até 180 dias**: 22,5% de IR\n- **181-360 dias**: 20%\n- **361-720 dias**: 17,5%\n- **Acima de 720 dias**: 15%\n- **Exemplo**: Resgate em 2 anos = 15% de IR\n\n**Renda Variável:**\n- **Ações/FIIs**: 15% sobre lucro (vendas acima de R$ 20k/mês)\n- **Isento**: Vendas até R$ 20.000/mês em ações\n- **FIIs**: Dividendos isentos até R$ 20k/mês\n\n**TESOURO DIRETO:**\n- Mesma tabela regressiva da renda fixa\n- Maior prazo = menos imposto\n\n**LCI/LCA:**\n- **ISENTO de IR** para pessoa física\n- Excelente para valores maiores\n\n**COMO OTIMIZAR TRIBUTAÇÃO:**\n\n1. **Previdência Privada (PGBL/VGBL):**\n   - Dedução até 12% da renda tributável no IR\n   - Imposto só na hora de resgatar\n   - Melhor para quem declara IR completo\n\n2. **Invista em LCI/LCA:**\n   - Isento de IR\n   - Ótima alternativa ao CDB\n\n3. **Segure investimentos (+720 dias):**\n   - IR cai para 15% na renda fixa\n\n4. **Dividendos de FIIs:**\n   - Isentos até R$ 20k/mês\n   - Estratégia de renda passiva\n\n**DICA DE OURO:**\nInvista sempre pensando no líquido (após impostos)!\n\n**Exemplo:**\n- CDB 100% CDI com 15% IR = 8,5% líquido\n- LCI 95% CDI isento = 9,5% líquido (melhor!)\n\nTem dúvidas sobre algum investimento específico?"""
        
        elif topic == 'seguranca':
            return """🔒 **Segurança e Proteção Financeira:**\n\n**1. RESERVA DE EMERGÊNCIA:**\n- Primeira linha de defesa\n- 6 meses de gastos\n- Em investimento seguro e líquido\n\n**2. DIVERSIFICAÇÃO:**\n- Não coloque tudo em um investimento\n- Distribua entre diferentes ativos\n- "Não ponha todos os ovos na mesma cesta"\n\n**3. PROTEÇÃO FGC (Fundo Garantidor de Crédito):**\n- Garante até R$ 250.000 por CPF e instituição\n- Cobre: CDB, LCI, LCA, poupança\n- **NÃO cobre**: Ações, FIIs, tesouro direto\n\n**4. SEGUROS ESSENCIAIS:**\n- **Seguro de vida**: Se tem dependentes\n- **Seguro saúde**: Evita gastos altos inesperados\n- **Seguro residencial**: Proteção do patrimônio\n\n**5. GESTÃO DE RISCO:**\n\n**Conservador**:\n- 90% Renda Fixa (CDB, Tesouro)\n- 10% Renda Variável (FIIs)\n\n**Moderado**:\n- 60% Renda Fixa\n- 40% Renda Variável (Ações + FIIs)\n\n**Arrojado**:\n- 30% Renda Fixa\n- 70% Renda Variável\n\n**6. FRAUDES - CUIDADOS:**\n- Não compartilhe senhas\n- Use apps oficiais de bancos\n- Desconfie de "oportunidades" muito boas\n- Pesquise antes de investir\n\n**7. MONITORAMENTO:**\n- Acompanhe seus investimentos regularmente\n- Revise sua estratégia anualmente\n- Ajuste conforme mudanças na vida\n\nEstá com alguma preocupação específica sobre segurança financeira?"""
        
        # Se não houver tópico específico, tenta detectar pela mensagem diretamente
        # (fallback para quando o sistema inteligente não identificou tópico)
        if any(word in message_lower for word in ['economizar', 'gastar menos', 'poupar', 'economia', 'reduzir gastos', 'cortar gastos', 'guardar', 'juntar dinheiro', 'sobrar']):
            return """💰 **Estratégias Práticas para Economizar:**\n\n**1. Orçamento Inteligente (Regra 50/30/20):**\n- 50% para necessidades (moradia, alimentação, transporte)\n- 30% para desejos (lazer, compras)\n- 20% para poupança e investimentos\n\n**2. Técnicas de Compras:**\n- Lista de compras (evita compras por impulso)\n- Compare preços (apps: Zoom, Buscapé, Compare It)\n- Compre em quantidade (marcas próprias)\n- Use cupons e cashback\n\n**3. Negociação Ativa:**\n- Renegocie contas (energia, telefone, internet)\n- Negocie dívidas (até 70% de desconto)\n- Peça desconto à vista\n\n**4. Redução de Custos Fixos:**\n- Elimine assinaturas não usadas\n- Otimize uso de energia e água\n- Use transporte público ou carona\n\n**5. Reserva de Emergência:**\n- Objetivo: 6-12 meses de gastos\n- Mantenha em Tesouro Selic (liquidez)\n\nQuer que eu analise seus gastos específicos para dicas personalizadas?"""
        
        elif any(word in message_lower for word in ['investir', 'investimento', 'renda fixa', 'renda variável', 'onde investir', 'melhor investimento', 'carteira', 'cdb', 'tesouro', 'ações', 'fiis', 'aplicar']):
            return """📈 **Guia Completo de Investimentos:**\n\n**RENDA FIXA (Conservador a Moderado):**\n\n1. **Tesouro Direto** (Isento de custos, seguro):\n   - Selic: Liquidez diária, ~10% a.a.\n   - IPCA+: Proteção inflação, prazo longo\n   - Prefixado: Taxa fixa conhecida\n\n2. **CDB** (Certificado de Depósito Bancário):\n   - CDB 100-110% CDI: Rentabilidade similar Selic\n   - Liquidez variável (verificar antes)\n   - Proteção FGC até R$ 250.000\n\n3. **LCI/LCA** (Letras de Crédito):\n   - Isento de IR para pessoa física\n   - Prazo mínimo geralmente 90 dias\n   - Boa para valores maiores\n\n**RENDA VARIÁVEL (Moderado a Arrojado):**\n\n1. **Fundos Imobiliários (FIIs):**\n   - Renda passiva mensal\n   - Diversificação imobiliária\n   - Isento de IR até R$ 20.000/mês\n   - Risco médio\n\n2. **Ações e ETFs:**\n   - Blue chips: Empresas sólidas e estáveis\n   - ETFs: Diversificação automática\n   - Risco alto, rentabilidade variável\n\n3. **Fundos de Investimento:**\n   - Multimercado: Estratégia diversificada\n   - Fundos DI: Segurança com melhor rentabilidade\n   - Taxa de administração: Atenção!\n\n**ESTRATÉGIA RECOMENDADA:**\n- Inicie com 70% Renda Fixa + 30% Renda Variável\n- Diversifique sempre\n- Invista mensalmente (média de preço)\n- Foque no longo prazo (5+ anos)\n\nQual seu perfil e objetivo de investimento?"""
        
        elif any(word in message_lower for word in ['dívida', 'negativo', 'sair', 'endividado', 'quitar', 'pagar dívidas', 'cartão de crédito', 'cheque especial', 'empréstimo']):
            return """🚨 **Plano Prático para Eliminar Dívidas:**\n\n**PASSO 1 - DIAGNÓSTICO COMPLETO:**\n\n1. Liste TODAS as dívidas:\n   - Valor total, taxa de juros, prazo\n   - Cartão: geralmente 300-400% a.a. (MAIS URGENTE!)\n   - Cheque especial: 150-200% a.a.\n   - Empréstimo pessoal: 40-80% a.a.\n\n2. Calcule o custo real:\n   - Dívida de R$ 1.000 no cartão = R$ 3.000 em 1 ano\n\n**PASSO 2 - NEGOCIAÇÃO AGRESSIVA:**\n\n1. **Cartão de Crédito:**\n   - Ligue para banco/operadora\n   - Negocie desconto de 40-70% à vista\n   - Ou negocie parcelamento sem juros (se possível)\n\n2. **Outras Dívidas:**\n   - Renegocie taxas e prazos\n   - Use linha de crédito mais barata para quitar mais cara\n\n**PASSO 3 - ESTRATÉGIAS DE PAGAMENTO:**\n\n**Método Avalanche (Recomendado):**\n1. Pague mínimo de todas\n2. Use todo dinheiro extra na dívida com MAIOR taxa\n3. Continue até quitar todas\n\n**Método Bola de Neve (Motivacional):**\n1. Pague a MENOR dívida primeiro\n2. Use o dinheiro liberado na próxima menor\n3. Cria momentum psicológico\n\n**PASSO 4 - CORTE RADICAL DE GASTOS:**\n- Elimine supérfluos temporariamente\n- Negocie todas as contas fixas\n- Gere renda extra (venda, freelance, bico)\n\n**PASSO 5 - PREVENÇÃO:**\n- Após quitar, construa reserva de emergência\n- Use cartão apenas se puder pagar à vista\n- Evite parcelamentos desnecessários\n\nPosso ajudar a criar um plano específico com seus valores?"""
        
        elif any(word in message_lower for word in ['meta', 'objetivo', 'sonho', 'conseguir', 'comprar', 'realizar', 'alcançar', 'atingir']):
            return """🎯 **Planejamento de Metas Financeiras (Método SMART):**\n\n**ELEMENTOS SMART:**\n\n1. **S - ESPECÍFICA:**\n   - Ruim: "Quero juntar dinheiro"\n   - Bom: "Quero comprar um carro usado de R$ 40.000"\n\n2. **M - MENSURÁVEL:**\n   - Defina valor exato\n   - Acompanhe progresso mensalmente\n\n3. **A - ATINGÍVEL:**\n   - Baseie na sua renda real\n   - Exemplo: Ganha R$ 5.000/mês? Economize R$ 1.000/mês (20%)\n\n4. **R - RELEVANTE:**\n   - Deve ser importante para você\n   - Alinhado com seus valores\n\n5. **T - TEMPORAL:**\n   - Defina prazo realista\n   - Exemplo: "Em 40 meses" (R$ 40.000 ÷ R$ 1.000)\n\n**ESTRATÉGIA DE IMPLEMENTAÇÃO:**\n\n1. **Calcule o necessário mensalmente:**\n   Meta ÷ Prazo (meses) = Valor mensal\n\n2. **Automatize:**\n   - Configure débito automático para investimento\n   - "Pague a si mesmo primeiro"\n\n3. **Escolha o investimento adequado:**\n   - Meta < 1 ano: Tesouro Selic ou CDB\n   - Meta 1-5 anos: CDB ou FIIs\n   - Meta 5+ anos: Ações ou previdência\n\n4. **Acompanhe e ajuste:**\n   - Revise mensalmente\n   - Ajuste se necessário (renda mudou)\n\n**EXEMPLO PRÁTICO:**\nMeta: R$ 30.000 em 2 anos (24 meses)\nEconomia necessária: R$ 1.250/mês\nInvestimento: CDB 110% CDI (estimado 11% a.a.)\nResultado: Pode economizar R$ 1.000/mês e atingir a meta!\n\nQual sua meta? Posso calcular o plano específico!"""
        
        # Se não identificar tópico específico, usa resposta contextual
        return self._get_contextual_response(message)
    
    def _get_contextual_response(self, message):
        """Gera resposta contextual quando não identifica tópico específico"""
        message_lower = message.lower()
        
        # Detecta padrões comuns mesmo sem palavras-chave exatas
        if any(word in message_lower for word in ['tenho', 'posso', 'quero', 'preciso', 'como', 'o que', 'qual']):
            return """💡 **Entendi sua dúvida! Deixe-me te ajudar melhor:**\n\nPara dar a melhor resposta, preciso entender seu contexto:\n\n**Sobre o que você quer saber?**\n\n• 💰 Como economizar ou reduzir gastos?\n• 📈 Onde investir seu dinheiro?\n• 🚨 Como sair de dívidas?\n• 🎯 Definir e alcançar uma meta financeira?\n• 📋 Criar um orçamento?\n• 🛡️ Construir reserva de emergência?\n• 🏖️ Planejar aposentadoria?\n• 📊 Entender inflação e economia?\n• 📑 Otimizar impostos?\n\n**Pode fazer uma pergunta mais específica?**\n\nExemplos:\n- "Tenho R$ 5.000, onde investir?"\n- "Gasto muito, como economizar?"\n- "Como criar um orçamento mensal?"\n\nEstou aqui para ajudar! 😊"""
        
        # Resposta padrão quando não entende
        return """👋 **Olá! Sou o FinBot, seu assistente financeiro especializado!**\n\nPosso te ajudar com:\n\n• 💰 **Economia e Poupança**: Orçamento, redução de gastos, reserva de emergência\n• 📈 **Investimentos**: Renda fixa, variável, carteira recomendada, análise de risco\n• 🚨 **Dívidas**: Planos para quitar, negociação, métodos de pagamento\n• 🎯 **Metas Financeiras**: Planejamento SMART, cálculo de investimentos\n• 📊 **Análise Financeira**: Análise dos seus gastos e receitas\n• 🏖️ **Aposentadoria**: Planejamento de longo prazo, previdência\n• 📑 **Impostos**: Tributação de investimentos, otimização\n• 🔒 **Segurança**: Proteção financeira, gestão de risco\n\n**Faça qualquer pergunta sobre finanças, economia ou investimentos!**\n\nExemplos:\n- "Como criar um orçamento?"\n- "Onde investir R$ 10.000?"\n- "Como sair das dívidas?"\n- "O que é inflação?"\n\nO que você gostaria de saber?"""
    
    def get_financial_advice(self, user_context):
        """Obtém conselhos financeiros personalizados"""
        if not self.chat or not self.api_available:
            return self._get_fallback_response("conselho financeiro")
        
        prompt = f"""
        Você é um assistente financeiro especializado.
        Com base no seguinte contexto do usuário, forneça conselhos financeiros relevantes:
        
        {user_context}
        
        Por favor, forneça:
        1. Análise da situação atual
        2. Sugestões de melhorias
        3. Recomendações de investimentos
        4. Dicas para economizar
        
        IMPORTANTE: Use quebras de linha (\\n) para formatar sua resposta de forma clara e legível.
        """
        
        try:
            response = self.chat.send_message(prompt)
            return self._format_response_with_line_breaks(response.text)
        except Exception as e:
            return f"Desculpe, ocorreu um erro ao processar sua solicitação: {str(e)}"
    
    def get_investment_suggestions(self, user_profile):
        """Obtém sugestões de investimento baseadas no perfil do usuário"""
        if not self.chat:
            return self._get_fallback_response("investimentos")
        
        prompt = f"""
        Você é um consultor de investimentos.
        Analise o seguinte perfil do usuário e sugira opções de investimento adequadas:
        
        {user_profile}
        
        Por favor, considere:
        1. Perfil de risco
        2. Objetivos financeiros
        3. Horizonte de tempo
        4. Conhecimento em investimentos
        
        Forneça sugestões detalhadas e explique os riscos envolvidos.
        
        IMPORTANTE: Use quebras de linha (\\n) para formatar sua resposta de forma clara e legível.
        """
        
        try:
            response = self.chat.send_message(prompt)
            return self._format_response_with_line_breaks(response.text)
        except Exception as e:
            return f"Desculpe, ocorreu um erro ao processar sua solicitação: {str(e)}"
    
    def get_budgeting_tips(self, spending_patterns):
        """Obtém dicas de orçamento baseadas nos padrões de gastos"""
        if not self.chat or not self.api_available:
            return self._get_fallback_response("orçamento")
        
        prompt = f"""
        Você é um especialista em orçamento pessoal.
        Analise os seguintes padrões de gastos e forneça dicas para melhorar o orçamento:
        
        {spending_patterns}
        
        Por favor, sugira:
        1. Áreas para redução de gastos
        2. Estratégias de economia
        3. Prioridades de gastos
        4. Metas realistas de economia
        
        IMPORTANTE: Use quebras de linha (\\n) para formatar sua resposta de forma clara e legível.
        """
        
        try:
            response = self.chat.send_message(prompt)
            return self._format_response_with_line_breaks(response.text)
        except Exception as e:
            return f"Desculpe, ocorreu um erro ao processar sua solicitação: {str(e)}"
    
    def get_debt_management_advice(self, debt_info):
        """Obtém conselhos para gerenciamento de dívidas"""
        if not self.chat or not self.api_available:
            return self._get_fallback_response("dívidas")
        
        prompt = f"""
        Você é um especialista em gerenciamento de dívidas.
        Analise a seguinte situação de dívidas e forneça um plano de ação:
        
        {debt_info}
        
        Por favor, inclua:
        1. Estratégia de pagamento
        2. Priorização de dívidas
        3. Dicas para negociação
        4. Prevenção de novas dívidas
        
        IMPORTANTE: Use quebras de linha (\\n) para formatar sua resposta de forma clara e legível.
        """
        
        try:
            response = self.chat.send_message(prompt)
            return self._format_response_with_line_breaks(response.text)
        except Exception as e:
            return f"Desculpe, ocorreu um erro ao processar sua solicitação: {str(e)}"