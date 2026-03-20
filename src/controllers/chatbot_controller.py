import os
import re
import json
from pathlib import Path
from datetime import datetime, timedelta
from dotenv import load_dotenv
from src.utils.logger import get_controller_logger
from src.utils.security import rate_limiter, SecurityValidator
from src.config.settings import AI_ENABLED

# Carrega respostas fallback do JSON externo
_RESPONSES_PATH = Path(__file__).parent.parent / "config" / "chatbot_responses.json"
try:
    with open(_RESPONSES_PATH, encoding="utf-8") as _f:
        _FALLBACK_RESPONSES: dict = json.load(_f)
except Exception:
    _FALLBACK_RESPONSES: dict = {}

# Cache TTL para dados financeiros do chatbot (5 minutos)
_FINANCIAL_DATA_CACHE_TTL = 300

# Palavras-chave para classificação de tópicos no fallback
_TOPIC_KEYWORDS = {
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

# Limite de mensagens no histórico de conversa
_MAX_HISTORY_MESSAGES = 10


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
        self._conversation_history = []  # Histórico de conversa para contexto
        self._cached_financial_data = None
        self._financial_data_timestamp = None
        self.setup_gemini()

    def setup_gemini(self):
        """Configura a API do Gemini de forma otimizada."""
        if not self.api_key:
            self.logger.warning("GEMINI_API_KEY não configurada. Chatbot funcionará apenas com respostas pré-definidas.")
            self.api_available = False
            return

        try:
            import google.generativeai as genai
            self.client = genai.Client(api_key=self.api_key)
            self._model_name = "gemini-2.0-flash"
            self.chat = None  # Será criado com system prompt na primeira mensagem
            self.api_available = True
            self.logger.info("Gemini API configurada com sucesso")
        except Exception as e:
            self.logger.error(f"Erro ao configurar Gemini: {e}")
            self.api_available = False

    def _get_system_prompt(self):
        """Retorna o system prompt base do assistente financeiro (sem dados do usuário). Cacheado após primeira chamada."""
        if hasattr(self, '_cached_system_prompt'):
            return self._cached_system_prompt
        self._cached_system_prompt = self._build_system_prompt()
        return self._cached_system_prompt

    def _build_system_prompt(self):
        return """Você é o FinBot, um assistente financeiro especializado e experiente com conhecimento profundo em economia, investimentos e gestão financeira pessoal. Sua missão é fornecer conselhos práticos, objetivos e acionáveis para melhorar a saúde financeira do usuário.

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

**3. DÍVIDAS E RECOMENDAÇÕES:**
- Reorganização de dívidas (Métodos: Bola de Neve, Avalanche)
- Negociação com credores
- Cartão de crédito: uso inteligente; Cheque especial: evitar
- Empréstimos: quando fazer, taxas de juros
- Refinanciamento e consolidação

**4. PLANEJAMENTO FINANCEIRO:**
- Metas de curto, médio e longo prazo
- Aposentadoria e previdência privada
- Seguros: vida, saúde, patrimonial

**5. ECONOMIA BRASILEIRA:**
- SELIC e impacto nos investimentos
- IPCA (inflação) e correção monetária
- Impostos: IRPF, declaração de ajuste anual
- FGTS, PIS/PASEP, INSS e aposentadoria

DIRETRIZES OBRIGATÓRIAS DE RESPOSTA:

1. **PRATICIDADE**: Sempre forneça passos concretos e acionáveis.
2. **OBJETIVIDADE**: Seja direto e específico. Use números e valores quando possível.
3. **PERSONALIZAÇÃO**: Use os dados do usuário para dar conselhos específicos.
4. **ANÁLISE**: Explique o "porquê" das recomendações. Mencione riscos quando houver.
5. **FORMATO**: Estruture com tópicos e subtópicos. Use listas numeradas para passos.
6. **LINGUAGEM**: Português brasileiro, claro e acessível, tom profissional mas amigável.
7. **ESCOPO**: Responda TODAS as perguntas sobre economia, investimentos e finanças.

Responda sempre em português brasileiro, seja objetivo, prático e use análise séria."""

    def _get_user_financial_data(self):
        """Coleta dados financeiros do usuário com cache para evitar refetch a cada mensagem."""
        if not self.transaction_controller or not self.goal_controller:
            return "Dados financeiros não disponíveis."

        # Verifica cache local (evita buscar do banco a cada mensagem)
        now = datetime.now()
        if (self._cached_financial_data is not None
                and self._financial_data_timestamp is not None
                and (now - self._financial_data_timestamp).total_seconds() < _FINANCIAL_DATA_CACHE_TTL):
            return self._cached_financial_data

        try:
            # Busca transações dos últimos 3 meses
            three_months_ago = (now - timedelta(days=90)).strftime('%Y-%m-%d')
            transactions = self.transaction_controller.get_transactions(start_date=three_months_ago)

            total_income = sum(float(t.get('amount', 0) or 0) for t in transactions if t.get('type') == 'income')
            total_expenses = sum(float(t.get('amount', 0) or 0) for t in transactions if t.get('type') == 'expense')
            total_investments = sum(float(t.get('amount', 0) or 0) for t in transactions if t.get('type') == 'investment')
            # Saldo correto: receitas - despesas - investimentos
            balance = total_income - total_expenses - total_investments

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

            # Monta string de metas ativas com detalhes
            goals_info = ""
            for g in active_goals[:5]:
                title = g.get('title', 'Meta')
                target = float(g.get('target_amount', 0) or 0)
                current = float(g.get('current_amount', 0) or 0)
                pct = (current / target * 100) if target > 0 else 0
                goals_info += f"  - {title}: R$ {current:.2f} / R$ {target:.2f} ({pct:.0f}%)\n"

            result = (
                f"DADOS FINANCEIROS ATUAIS (últimos 3 meses):\n"
                f"- Receitas: R$ {total_income:.2f}\n"
                f"- Despesas: R$ {total_expenses:.2f}\n"
                f"- Investimentos: R$ {total_investments:.2f}\n"
                f"- Saldo disponível: R$ {balance:.2f}\n"
                f"- Principais gastos: {', '.join([f'{cat} (R$ {val:.2f})' for cat, val in top_expenses]) or 'Nenhum'}\n"
                f"- Metas ativas: {len(active_goals)}\n"
                f"{goals_info}"
                f"- Situação: {'Positiva' if balance > 0 else 'Negativa - gastos superam receitas'}\n"
            )

            # Atualiza cache
            self._cached_financial_data = result
            self._financial_data_timestamp = now
            return result
        except Exception as e:
            self.logger.error(f"Erro ao obter dados financeiros do usuário: {e}")
            return "Dados financeiros não disponíveis no momento."

    def invalidate_financial_cache(self):
        """Invalida o cache de dados financeiros (chamar após transações)."""
        self._cached_financial_data = None
        self._financial_data_timestamp = None

    def get_response(self, message):
        """Obtém resposta com rate limiting, histórico de conversa e validação."""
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
                # Inicializa chat com system prompt na primeira mensagem
                if self.chat is None:
                    system_prompt = self._get_system_prompt()
                    self.chat = self.client.chats.create(
                        model=self._model_name,
                        config={"system_instruction": system_prompt}
                    )

                # Monta mensagem com contexto financeiro atualizado
                user_data = self._get_user_financial_data()
                context_message = (
                    f"[Contexto financeiro do usuário]\n{user_data}\n\n"
                    f"Pergunta do usuário: {message}"
                )

                response = self.chat.send_message(context_message)

                # Armazena no histórico local
                self._add_to_history("user", message)
                self._add_to_history("assistant", response.text)

                self.logger.info("Resposta do Gemini gerada")
                return self._format_response_with_line_breaks(response.text)

            except Exception as e:
                self.logger.error(f"Erro Gemini: {e}")
                # Reseta chat para tentar nova sessão na próxima mensagem
                self.chat = None
                return self._get_intelligent_fallback_response(message)
        else:
            return self._get_intelligent_fallback_response(message)

    def _add_to_history(self, role: str, content: str):
        """Adiciona mensagem ao histórico local, mantendo limite."""
        self._conversation_history.append({"role": role, "content": content})
        if len(self._conversation_history) > _MAX_HISTORY_MESSAGES:
            self._conversation_history = self._conversation_history[-_MAX_HISTORY_MESSAGES:]

    def reset_conversation(self):
        """Reseta a sessão de chat e histórico (nova conversa)."""
        self.chat = None
        self._conversation_history.clear()
        self.logger.info("Sessão de chat resetada")

    def _format_response_with_line_breaks(self, text):
        """Formata a resposta preservando e melhorando quebras de linha."""
        if not text:
            return text

        # Substitui múltiplas quebras de linha por duas (parágrafo)
        text = re.sub(r'\n{3,}', '\n\n', text)

        # Garante que listas tenham quebras de linha
        text = re.sub(r'(?<!^)(?<!^\n)([-•])\s+', r'\n\1 ', text)
        text = re.sub(r'(?<!^)(?<!^\n)(\d+\.)\s+', r'\n\1 ', text)

        return text.strip()

    def _get_intelligent_fallback_response(self, message):
        """Sistema inteligente de interpretação de intenção e resposta."""
        message_lower = message.lower()

        # Calcula pontuação para cada tópico
        topic_scores = {}
        for topic, words in _TOPIC_KEYWORDS.items():
            score = sum(1 for word in words if word in message_lower)
            if score > 0:
                topic_scores[topic] = score

        # Se houver tópico identificado, usa o de maior pontuação
        if topic_scores:
            best_topic = max(topic_scores, key=topic_scores.get)
            return self._get_fallback_response(message, topic=best_topic)

        # Se não identificar tópico específico, tenta resposta contextual
        return self._get_contextual_response(message)

    def _get_fallback_response(self, message, topic=None):
        """Respostas quando o Gemini não está disponível - carregadas do JSON externo."""
        if topic and topic in _FALLBACK_RESPONSES:
            return _FALLBACK_RESPONSES[topic]
        return self._get_contextual_response(message)

    def _get_contextual_response(self, message):
        """Gera resposta contextual quando não identifica tópico específico."""
        message_lower = message.lower()
        if any(word in message_lower for word in ['tenho', 'posso', 'quero', 'preciso', 'como', 'o que', 'qual']):
            return _FALLBACK_RESPONSES.get("contextual", "Como posso te ajudar com suas finanças?")
        return _FALLBACK_RESPONSES.get("default", "Olá! Sou o FinBot. Como posso te ajudar?")

    def _ensure_chat(self):
        """Garante que a sessão de chat está inicializada com system prompt."""
        if self.chat is None and self.api_available:
            system_prompt = self._get_system_prompt()
            self.chat = self.client.chats.create(
                model=self._model_name,
                config={"system_instruction": system_prompt}
            )
        return self.chat is not None and self.api_available

    def get_financial_advice(self, user_context):
        """Obtém conselhos financeiros personalizados."""
        if not self._ensure_chat():
            return self._get_fallback_response("conselho financeiro", topic='economia')

        prompt = (
            f"Com base no seguinte contexto do usuário, forneça conselhos financeiros:\n\n"
            f"{user_context}\n\n"
            f"Inclua: 1) Análise da situação atual 2) Sugestões de melhorias "
            f"3) Recomendações de investimentos 4) Dicas para economizar"
        )

        try:
            response = self.chat.send_message(prompt)
            return self._format_response_with_line_breaks(response.text)
        except Exception as e:
            self.logger.error(f"Erro ao obter conselho financeiro: {e}")
            return self._get_fallback_response("conselho financeiro", topic='economia')

    def get_investment_suggestions(self, user_profile):
        """Obtém sugestões de investimento baseadas no perfil do usuário."""
        if not self._ensure_chat():
            return self._get_fallback_response("investimentos", topic='investimentos')

        prompt = (
            f"Analise o seguinte perfil e sugira investimentos adequados:\n\n"
            f"{user_profile}\n\n"
            f"Considere: 1) Perfil de risco 2) Objetivos financeiros "
            f"3) Horizonte de tempo 4) Conhecimento em investimentos. "
            f"Forneça sugestões detalhadas e explique os riscos."
        )

        try:
            response = self.chat.send_message(prompt)
            return self._format_response_with_line_breaks(response.text)
        except Exception as e:
            self.logger.error(f"Erro ao obter sugestões de investimento: {e}")
            return self._get_fallback_response("investimentos", topic='investimentos')

    def get_budgeting_tips(self, spending_patterns):
        """Obtém dicas de orçamento baseadas nos padrões de gastos."""
        if not self._ensure_chat():
            return self._get_fallback_response("orcamento", topic='orcamento')

        prompt = (
            f"Analise os seguintes padrões de gastos e forneça dicas de orçamento:\n\n"
            f"{spending_patterns}\n\n"
            f"Sugira: 1) Áreas para redução de gastos 2) Estratégias de economia "
            f"3) Prioridades de gastos 4) Metas realistas de economia"
        )

        try:
            response = self.chat.send_message(prompt)
            return self._format_response_with_line_breaks(response.text)
        except Exception as e:
            self.logger.error(f"Erro ao obter dicas de orçamento: {e}")
            return self._get_fallback_response("orcamento", topic='orcamento')

    def get_debt_management_advice(self, debt_info):
        """Obtém conselhos para gerenciamento de dívidas."""
        if not self._ensure_chat():
            return self._get_fallback_response("dividas", topic='dividas')

        prompt = (
            f"Analise a seguinte situação de dívidas e forneça um plano de ação:\n\n"
            f"{debt_info}\n\n"
            f"Inclua: 1) Estratégia de pagamento 2) Priorização de dívidas "
            f"3) Dicas para negociação 4) Prevenção de novas dívidas"
        )

        try:
            response = self.chat.send_message(prompt)
            return self._format_response_with_line_breaks(response.text)
        except Exception as e:
            self.logger.error(f"Erro ao obter conselho de dívidas: {e}")
            return self._get_fallback_response("dividas", topic='dividas')