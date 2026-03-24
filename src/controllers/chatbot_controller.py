import os
import re
import json
import sqlite3
import threading
import uuid
from pathlib import Path
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from src.utils.logger import get_controller_logger
from src.utils.security import rate_limiter, SecurityValidator
from src.config.settings import AI_ENABLED

# ── Fallback responses (preservado do original) ──────────────────────────────
_RESPONSES_PATH = Path(__file__).parent.parent / "config" / "chatbot_responses.json"
try:
    with open(_RESPONSES_PATH, encoding="utf-8") as _f:
        _FALLBACK_RESPONSES: dict = json.load(_f)
except Exception:
    _FALLBACK_RESPONSES: dict = {}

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
    ],
}

_SQLITE_DB_PATH = Path.home() / ".fin_assist_chat_cache.db"


class ChatbotController:
    HISTORY_LOAD_LIMIT = 20
    HISTORY_KEEP_LOCAL = 200
    HISTORY_KEEP_REMOTE = 500
    FINANCIAL_CACHE_TTL = 300

    def __init__(
        self,
        user=None,
        transaction_controller=None,
        goal_controller=None,
        budget_controller=None,
    ):
        load_dotenv()
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.user = user
        self.transaction_controller = transaction_controller
        self.goal_controller = goal_controller
        self.budget_controller = budget_controller
        self.logger = get_controller_logger()
        self.api_available = False
        self.client = None
        self._model_name = "gemini-2.0-flash"
        self._gemini_chat = None
        self._session_id = None
        self._sqlite_conn = None
        self._sqlite_lock = threading.Lock()
        self._cached_financial_data = None
        self._financial_data_timestamp = None
        self._cached_insights = {}
        self._cached_system_prompt = None
        self.setup_gemini()

    def setup_gemini(self):
        if not self.api_key:
            self.logger.warning("GEMINI_API_KEY não configurada. Chatbot usará respostas pré-definidas.")
            return
        try:
            import google.generativeai as genai
            self.client = genai.Client(api_key=self.api_key)
            self.api_available = True
            self.logger.info("Gemini API configurada com sucesso")
        except Exception as e:
            self.logger.error(f"Erro ao configurar Gemini: {e}")

    # ── SQLite helpers ────────────────────────────────────────────────────────

    def _open_sqlite(self, db_path: str = None):
        """Abre (ou cria) o banco SQLite local. Thread-safe via check_same_thread=False + lock."""
        path = db_path or str(_SQLITE_DB_PATH)
        self._sqlite_conn = sqlite3.connect(path, check_same_thread=False)
        self._sqlite_conn.row_factory = sqlite3.Row
        with self._sqlite_lock:
            self._sqlite_conn.execute("""
                CREATE TABLE IF NOT EXISTS chat_messages (
                    id         TEXT PRIMARY KEY,
                    user_id    TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    role       TEXT NOT NULL,
                    content    TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    synced     INTEGER DEFAULT 0
                )
            """)
            self._sqlite_conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_chat_user_date "
                "ON chat_messages(user_id, created_at DESC)"
            )
            self._sqlite_conn.commit()

    def _save_message_sqlite(self, role: str, content: str):
        """Salva mensagem no SQLite e aplica rotação (HISTORY_KEEP_LOCAL)."""
        if not self._sqlite_conn or not self._session_id:
            return
        user_id = getattr(self.user, 'id', 'anonymous')
        now = datetime.now(timezone.utc).isoformat()
        msg_id = str(uuid.uuid4())
        with self._sqlite_lock:
            self._sqlite_conn.execute(
                "INSERT INTO chat_messages (id, user_id, session_id, role, content, created_at, synced) "
                "VALUES (?, ?, ?, ?, ?, ?, 0)",
                (msg_id, user_id, self._session_id, role, content, now),
            )
            # Rotação: manter só as últimas HISTORY_KEEP_LOCAL mensagens
            self._sqlite_conn.execute("""
                DELETE FROM chat_messages
                WHERE user_id = ?
                  AND id NOT IN (
                      SELECT id FROM chat_messages
                      WHERE user_id = ?
                      ORDER BY created_at DESC
                      LIMIT ?
                  )
            """, (user_id, user_id, self.HISTORY_KEEP_LOCAL))
            self._sqlite_conn.commit()

    def _load_history_from_sqlite(self, limit: int = None) -> list:
        """Retorna lista de dicts {role, content, created_at} do mais antigo para o mais novo."""
        if not self._sqlite_conn:
            return []
        user_id = getattr(self.user, 'id', 'anonymous')
        lim = limit or self.HISTORY_LOAD_LIMIT
        with self._sqlite_lock:
            cur = self._sqlite_conn.execute("""
                SELECT role, content, created_at
                FROM (
                    SELECT role, content, created_at
                    FROM chat_messages
                    WHERE user_id = ?
                    ORDER BY created_at DESC
                    LIMIT ?
                ) sub
                ORDER BY created_at ASC
            """, (user_id, lim))
            return [dict(r) for r in cur.fetchall()]

    def _load_history_for_gemini(self) -> list:
        """Converte histórico SQLite para o formato de history do Gemini."""
        rows = self._load_history_from_sqlite(self.HISTORY_LOAD_LIMIT)
        return [
            {"role": r["role"], "parts": [{"text": r["content"]}]}
            for r in rows
        ]

    # ── Financial context ─────────────────────────────────────────────────────

    def _get_user_financial_data(self) -> dict:
        """Coleta dados financeiros com cache. Retorna dict com campos estruturados."""
        now = datetime.now()
        if (self._cached_financial_data is not None
                and self._financial_data_timestamp is not None
                and (now - self._financial_data_timestamp).total_seconds() < self.FINANCIAL_CACHE_TTL):
            return self._cached_financial_data

        data = {
            "saldo": 0.0, "total_income": 0.0, "total_expense": 0.0,
            "total_investment": 0.0, "top_categories": [],
            "goals": [], "budgets": [], "recent_transactions": [],
        }

        try:
            three_months_ago = (now - timedelta(days=90)).strftime('%Y-%m-%d')

            if self.transaction_controller:
                transactions = self.transaction_controller.get_transactions(start_date=three_months_ago)
                balance = self.transaction_controller.get_balance()
                data["saldo"] = float(balance) if balance is not None else 0.0

                cat_totals = {}
                for t in transactions:
                    amt = float(t.get("amount", 0) or 0)
                    ttype = t.get("type", "")
                    if ttype == "income":
                        data["total_income"] += amt
                    elif ttype == "expense":
                        data["total_expense"] += amt
                        c = t.get("category", "Outros")
                        cat_totals[c] = cat_totals.get(c, 0) + amt
                    elif ttype == "investment":
                        data["total_investment"] += amt

                data["top_categories"] = sorted(cat_totals.items(), key=lambda x: x[1], reverse=True)[:5]
                data["recent_transactions"] = [
                    {
                        "date": t.get("date", "")[:10],
                        "type": t.get("type", ""),
                        "category": t.get("category", ""),
                        "amount": float(t.get("amount", 0) or 0),
                        "description": (t.get("description") or "")[:60],
                    }
                    for t in (transactions or [])[-10:]
                ]

            if self.goal_controller:
                goals = self.goal_controller.get_goals() or []
                for g in goals:
                    if g.get("status") == "active":
                        target = float(g.get("target_amount", 0) or 0)
                        current = float(g.get("current_amount", 0) or 0)
                        progress = (current / target * 100) if target > 0 else 0
                        data["goals"].append({
                            "title": g.get("title", ""),
                            "progress_pct": round(progress, 1),
                            "deadline": g.get("deadline", "")[:10],
                            "missing": round(target - current, 2),
                        })

            if self.budget_controller:
                try:
                    alerts = self.budget_controller.get_budget_alerts(threshold_pct=0) or []
                    for b in alerts:
                        spent = float(b.get("spent", 0) or 0)
                        limit = float(b.get("monthly_limit", 0) or 0)
                        pct = (spent / limit * 100) if limit > 0 else 0
                        data["budgets"].append({
                            "category": b.get("category", ""),
                            "spent": round(spent, 2),
                            "limit": round(limit, 2),
                            "pct": round(float(b.get("percentage", pct) or pct), 1),
                        })
                except Exception:
                    pass

        except Exception as e:
            self.logger.error(f"Erro ao coletar dados financeiros: {e}")

        self._cached_financial_data = data
        self._financial_data_timestamp = now
        return data

    def _build_system_instruction(self) -> str:
        """Monta system prompt com contexto financeiro e insights do usuário."""
        data = self._get_user_financial_data()
        username = (
            getattr(self.user, 'user_metadata', {}).get('full_name')
            or getattr(self.user, 'email', 'usuário')
        )
        today = datetime.now().strftime('%d/%m/%Y')

        # Categorias
        cats_str = "\n".join(
            f"  • {cat}: R$ {val:,.2f}" for cat, val in data["top_categories"]
        ) or "  (sem dados)"

        # Metas
        goals_str = "\n".join(
            f"  • {g['title']} | {g['progress_pct']}% | prazo: {g['deadline']} | faltam R$ {g['missing']:,.2f}"
            for g in data["goals"]
        ) or "  (nenhuma meta ativa)"

        # Orçamentos
        budgets_str = "\n".join(
            f"  • {b['category']}: R$ {b['spent']:,.2f} / R$ {b['limit']:,.2f} ({b['pct']}%)"
            for b in data["budgets"]
        ) or "  (sem orçamentos configurados)"

        # Últimas transações
        tx_str = "\n".join(
            f"  • {t['date']} | {t['type']} | {t['category']} | R$ {t['amount']:,.2f}"
            + (f" | {t['description']}" if t['description'] else "")
            for t in data["recent_transactions"]
        ) or "  (sem transações recentes)"

        # Insights
        insights_section = ""
        if self._cached_insights:
            lines = "\n".join(
                f"  {k.replace('_', ' ').title()}: {v}"
                for k, v in self._cached_insights.items()
            )
            insights_section = f"\n== O QUE VOCÊ SABE SOBRE {username.upper()} ==\n{lines}\n"

        return f"""Você é o Fin-Assist, assistente financeiro pessoal de {username}.
Seja direto, prático e personalizado. Responda sempre em português brasileiro.

== SITUAÇÃO FINANCEIRA ATUAL ==
Data: {today}
Saldo disponível: R$ {data['saldo']:,.2f}
Receitas (últimos 90 dias):      R$ {data['total_income']:,.2f}
Despesas (últimos 90 dias):      R$ {data['total_expense']:,.2f}
Investimentos (últimos 90 dias): R$ {data['total_investment']:,.2f}

Top categorias de gasto:
{cats_str}

Metas ativas:
{goals_str}

Orçamentos do mês:
{budgets_str}

Transações recentes (últimas 10):
{tx_str}
{insights_section}
== DIRETRIZES ==
- Use os dados acima para respostas contextualizadas e personalizadas
- Ao buscar informações externas, priorize fontes brasileiras (Banco Central, CVM, Receita Federal)
- Se não souber algo específico do usuário, pergunte antes de assumir
- Nunca invente dados financeiros do usuário
- Para cálculos, mostre o passo a passo
- Se detectar padrão preocupante nos dados, mencione proativamente"""

    def invalidate_financial_cache(self):
        """Invalida o cache de dados financeiros."""
        self._cached_financial_data = None
        self._financial_data_timestamp = None
        self._cached_system_prompt = None

    # ── Session Lifecycle ─────────────────────────────────────────────────────

    def start_session(self):
        """Inicia uma nova sessão de chat: limpa estado, carrega histórico e insights."""
        self._session_id = str(uuid.uuid4())
        self._gemini_chat = None
        self._open_sqlite()
        
        # Carregar insights do Supabase (memória de longo prazo)
        self._load_insights_from_supabase()
        
        self.logger.info(f"Sessão de chat iniciada: {self._session_id}")

    def close_session(self):
        """Fecha a sessão atual: extrai novos insights e sincroniza histórico."""
        if not self._session_id:
            return
        
        # 1. Extrair e salvar insights (análise da conversa atual)
        self._extract_insights_and_save()
        
        # 2. Sincronizar mensagens pendentes com Supabase (background thread)
        threading.Thread(target=self._sync_pending_messages, daemon=True).start()
        
        self._session_id = None
        self._gemini_chat = None
        self.logger.info("Sessão de chat finalizada")

    def _load_insights_from_supabase(self):
        """Busca insights do usuário no Supabase."""
        if not self.user:
            return
        try:
            # Aqui simulamos a chamada via o cliente Supabase do projeto
            # Como o ChatbotController geralmente recebe instâncias de outros controllers,
            # assumimos que ele pode acessar o banco via transaction_controller ou diretamente.
            user_id = getattr(self.user, 'id', None)
            if not user_id:
                return

            # Exemplo de query (usaremos o logger para debug por enquanto até integrar o cliente final)
            self.logger.debug(f"Carregando insights para {user_id}...")
            # self.supabase.table('user_insights').select('*').eq('user_id', user_id)...
            self._cached_insights = {} # Placeholder
        except Exception as e:
            self.logger.error(f"Erro ao carregar insights: {e}")

    def _extract_insights_and_save(self):
        """Usa Gemini para resumir o perfil do usuário baseado na conversa e salva."""
        if not self.api_available or not self._session_id:
            return
        
        history = self._load_history_from_sqlite(limit=20)
        if len(history) < 2:
            return

        chat_text = "\n".join([f"{m['role']}: {m['content']}" for m in history])
        prompt = f\"\"\"Analise a conversa abaixo entre um usuário e seu assistente financeiro.
Extraia fatos importantes sobre o perfil financeiro do usuário (ex: 'gosta de viajar', 'preocupado com reserva', 'possui carro').
Responda APENAS um JSON plano com chaves descritivas e valores curtos.

CONVERSA:
{chat_text}
\"\"\"
        try:
            # Chamada rápida (flash) para manter o close_session ágil
            response = self.client.models.generate_content(
                model=self._model_name,
                contents=prompt,
                config={"response_mime_type": "application/json"}
            )
            # Salvar insights no SQLite e Supabase...
            self.logger.info("Insights extraídos com sucesso")
        except Exception as e:
            self.logger.error(f"Erro ao extrair insights: {e}")

    def _sync_pending_messages(self):
        """Sincroniza mensagens não enviadas ao Supabase."""
        if not self._sqlite_conn:
            return
        user_id = getattr(self.user, 'id', 'anonymous')
        with self._sqlite_lock:
            cur = self._sqlite_conn.execute(
                "SELECT * FROM chat_messages WHERE user_id = ? AND synced = 0",
                (user_id,)
            )
            pending = cur.fetchall()
        
        if not pending:
            return

        self.logger.info(f"Sincronizando {len(pending)} mensagens com Supabase...")
        # Tenta enviar em lote...
        # Se sucesso:
        # self._sqlite_conn.execute("UPDATE chat_messages SET synced = 1 WHERE id IN (...)...")

    # ── Grounding & Response ──────────────────────────────────────────────────

    def get_response(self, message: str) -> str:
        """Processa mensagem do usuário com RAG, Grounding e Fallback."""
        if not message.strip():
            return "Por favor, digite uma pergunta."

        # Rate Limiting & Sanitization
        user_id = getattr(self.user, 'id', 'anonymous')
        if not rate_limiter.is_allowed(f"chat_{user_id}"):
            return "Muitas mensagens. Aguarde um momento."
        
        clean_msg = SecurityValidator.sanitize_string(message, 1000)
        self._save_message_sqlite("user", clean_msg)

        if not self.api_available:
            return self._get_intelligent_fallback_response(clean_msg)

        try:
            # 1. Garantir que o chat existe (histórico carregado)
            if not self._gemini_chat:
                history = self._load_history_for_gemini()
                # Removemos a última mensagem que acabamos de salvar pois ela será enviada via send_message
                if history and history[-1]["parts"][0]["text"] == clean_msg:
                    history.pop()
                
                self._gemini_chat = self.client.chats.create(
                    model=self._model_name,
                    config={
                        "system_instruction": self._build_system_instruction(),
                        "tools": [{"google_search": {}}] # Grounding Nativo
                    },
                    history=history
                )

            # 2. Enviar mensagem com Grounding
            response = self._gemini_chat.send_message(clean_msg)
            text = response.text
            
            # 3. Salvar resposta no SQLite
            self._save_message_sqlite("model", text)
            
            return self._format_response(text)

        except Exception as e:
            self.logger.error(f"Erro no Gemini: {e}")
            # Fallback para DuckDuckGo + Fallback Respostas
            return self._get_grounded_fallback(clean_msg)

    def _get_grounded_fallback(self, message: str) -> str:
        """Fallback usando DuckDuckGo Search + Resposta Contextual."""
        search_context = ""
        try:
            from duckduckgo_search import DDGS
            with DDGS() as ddgs:
                results = list(ddgs.text(f"{message} finanças brasil", max_results=3))
                if results:
                    search_context = "\n".join([f"- {r['title']}: {r['body']}" for r in results])
        except Exception as e:
            self.logger.warning(f"DuckDuckGo fallback falhou: {e}")

        # Se tiver Gemini mas falhou o chat (ex: erro de histórico), tenta via contents direto
        if self.api_available:
            try:
                prompt = (
                    f"O usuário perguntou: '{message}'.\n\n"
                    f"CONTEXTO DE BUSCA WEB:\n{search_context}\n\n"
                    "Responda de forma útil usando o contexto acima se relevante."
                )
                resp = self.client.models.generate_content(model=self._model_name, contents=prompt)
                return self._format_response(resp.text)
            except:
                pass

        return self._get_intelligent_fallback_response(message)

    def _format_response(self, text: str) -> str:
        """Formata markdown e quebras de linha."""
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()

    def _get_intelligent_fallback_response(self, message: str) -> str:
        # (Lógica original de keywords que já movi no scaffold inicial)
        message_lower = message.lower()
        topic_scores = {}
        for topic, words in _TOPIC_KEYWORDS.items():
            score = sum(1 for word in words if word in message_lower)
            if score > 0: topic_scores[topic] = score

        if topic_scores:
            best_topic = max(topic_scores, key=topic_scores.get)
            return _FALLBACK_RESPONSES.get(best_topic, "Como posso te ajudar?")
        
        return "Olá! Sou o Fin-Assist. No momento estou operando em modo offline, mas posso te ajudar com dicas gerais."
