import os
import json
from pathlib import Path
from datetime import datetime, timedelta
from google import genai
from google.genai import types as genai_types
from dotenv import load_dotenv
from src.utils.logger import get_controller_logger
from src.utils.security import rate_limiter, SecurityValidator
from src.utils.cache import app_cache
from src.config.settings import AI_ENABLED

# Carrega respostas fallback do JSON externo
_RESPONSES_PATH = Path(__file__).parent.parent / "config" / "chatbot_responses.json"
try:
    with open(_RESPONSES_PATH, encoding="utf-8") as _f:
        _FALLBACK_RESPONSES: dict = json.load(_f)
except Exception:
    _FALLBACK_RESPONSES: dict = {}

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
        """Configura a API do Gemini de forma otimizada"""
        if not self.api_key:
            self.logger.warning("GEMINI_API_KEY não configurada. Chatbot funcionará apenas com respostas pré-definidas.")
            self.api_available = False
            return
        
        try:
            self.client = genai.Client(api_key=self.api_key)
            self._model_name = "gemini-2.0-flash"
            self.chat = None  # será criado por sessão
            self.api_available = True
            self.logger.info("Gemini API configurada com sucesso")
        except Exception as e:
            self.logger.error(f"Erro ao configurar Gemini: {e}")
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

            # Supabase retorna lista de dicts; acesso por chave, não por índice
            total_income = sum(float(t.get('amount', 0) or 0) for t in transactions if t.get('type') == 'income')
            total_expenses = sum(float(t.get('amount', 0) or 0) for t in transactions if t.get('type') == 'expense')
            total_investments = sum(float(t.get('amount', 0) or 0) for t in transactions if t.get('type') == 'investment')
            balance = total_income - total_expenses

            # Busca metas
            goals = self.goal_controller.get_goals()
            active_goals = [g for g in goals if g.get('status') == 'active']

            # Categorias de gastos mais frequentes
            expense_categories: dict = {}
            for t in transactions:
                if t.get('type') == 'expense':
                    cat = t.get('category', 'Outros')
                    expense_categories[cat] = expense_categories.get(cat, 0) + float(t.get('amount', 0) or 0)

            top_expenses = sorted(expense_categories.items(), key=lambda x: x[1], reverse=True)[:5]

            return (
                f"DADOS FINANCEIROS ATUAIS (últimos 3 meses):\n"
                f"- Receitas: R$ {total_income:.2f}\n"
                f"- Despesas: R$ {total_expenses:.2f}\n"
                f"- Investimentos: R$ {total_investments:.2f}\n"
                f"- Saldo: R$ {balance:.2f}\n"
                f"- Principais gastos: {', '.join([f'{cat} (R$ {val:.2f})' for cat, val in top_expenses]) or 'Nenhum'}\n"
                f"- Metas ativas: {len(active_goals)} metas\n"
                f"- Status: {'Positivo' if balance > 0 else 'Negativo'}\n"
            )
        except Exception as e:
            self.logger.error(f"Erro ao obter dados financeiros do usuário: {e}")
            return "Dados financeiros não disponíveis no momento."
    
    def get_response(self, message):
        """Obtém resposta com rate limiting e validação"""
        # Rate limiting
        user_id = getattr(self.user, 'id', 'anonymous')
        if not rate_limiter.is_allowed(f"chat_{user_id}"):
            return "Muitas mensagens. Aguarde um momento antes de continuar."
        
        # Sanitização da entrada
        message = SecurityValidator.sanitize_string(message, 500)
        
        if not message.strip():
            return "Por favor, digite uma pergunta válida."
        
        # Usa Gemini se disponível e configurado
        if AI_ENABLED and self.api_available:
            try:
                if self.chat is None:
                    self.chat = self.client.chats.create(model=self._model_name)
                context_message = f"""
Dados financeiros atuais do usuário:
{self._get_user_financial_data()}

MENSAGEM DO USUÁRIO: "{message}"

Responda de forma clara e objetiva sobre finanças.
"""

                response = self.chat.send_message(context_message)
                self.logger.info("Resposta do Gemini gerada")
                return self._format_response_with_line_breaks(response.text)
                
            except Exception as e:
                self.logger.error(f"Erro Gemini: {e}")
                return self._get_intelligent_fallback_response(message)
        else:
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
        """Respostas quando o Gemini não está disponível - carregadas do JSON externo"""
        if topic and topic in _FALLBACK_RESPONSES:
            return _FALLBACK_RESPONSES[topic]
        return self._get_contextual_response(message)
    
    def _get_contextual_response(self, message):
        """Gera resposta contextual quando não identifica tópico específico"""
        message_lower = message.lower()
        # Detecta padrões comuns mesmo sem palavras-chave exatas
        if any(word in message_lower for word in ['tenho', 'posso', 'quero', 'preciso', 'como', 'o que', 'qual']):
            return _FALLBACK_RESPONSES.get("contextual", "Como posso te ajudar com suas finanças?")
        return _FALLBACK_RESPONSES.get("default", "Olá! Sou o FinBot. Como posso te ajudar?")
    
    def _ensure_chat(self):
        """Garante que a sessão de chat está inicializada."""
        if self.chat is None and self.api_available:
            self.chat = self.client.chats.create(model=self._model_name)
        return self.chat is not None and self.api_available

    def get_financial_advice(self, user_context):
        """Obtém conselhos financeiros personalizados"""
        if not self._ensure_chat():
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
        if not self._ensure_chat():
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
        if not self._ensure_chat():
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
        if not self._ensure_chat():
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