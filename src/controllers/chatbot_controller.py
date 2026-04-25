import os
import re
import json
import sqlite3
import threading
import uuid
import warnings
from pathlib import Path
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from src.utils.logger import get_controller_logger
from src.utils.chat_context import ChatContextEngine
from src.utils.local_rag import LocalKnowledgeBase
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
_KNOWLEDGE_BASE_PATH = Path(__file__).parent.parent / "config" / "financial_knowledge_base.json"
_QUERY_SYNONYM_HINTS = {
    "facul": ["faculdade", "universitário", "estudante"],
    "faculdade": ["universitário", "estudante"],
    "universitario": ["universitário", "estudante"],
    "universitário": ["estudante"],
    "bolsa": ["estudante"],
    "estágio": ["estudante"],
    "estagio": ["estudante"],
    "ganho picado": ["renda variável", "autônomo", "caixa"],
    "renda picada": ["renda variável", "autônomo"],
    "renda irregular": ["renda variável", "autônomo"],
    "por conta": ["autônomo"],
    "por conta própria": ["autônomo"],
    "bebe": ["bebê", "filho", "nascimento"],
    "bebê": ["filho", "nascimento"],
    "neném": ["bebê", "filho", "nascimento"],
    "filho": ["bebê", "nascimento"],
    "vem bebê": ["nascimento-filho", "bebê", "família com filhos"],
    "chegada do bebê": ["nascimento-filho", "família com filhos"],
    "casa financeira": ["orçamento", "organização financeira"],
    "serasa": ["nome sujo", "negativado"],
    "golpe": ["pix suspeito", "fraude", "segurança"],
}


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
        self._quota_block_until = None
        self._quota_notice_shown = False
        self._last_api_error = None
        self._local_kb = None
        self._context_engine = None
        self._cached_user_memory = None
        self._init_local_knowledge_base()
        self._init_context_engine()
        self.setup_gemini()

    def _init_local_knowledge_base(self):
        try:
            self._local_kb = LocalKnowledgeBase(_KNOWLEDGE_BASE_PATH)
            self.logger.info(
                "Base local de conhecimento carregada com %s documentos",
                len(self._local_kb.documents),
            )
        except Exception as e:
            self._local_kb = None
            self.logger.error(f"Erro ao carregar base local de conhecimento: {e}")

    def _init_context_engine(self):
        try:
            self._context_engine = ChatContextEngine()
            metrics = self._context_engine.get_metrics()
            self.logger.info(
                "Classificadores locais carregados: intent=%.2f profile=%.2f situation=%.2f product=%.2f",
                metrics["test"]["intent"]["accuracy"],
                metrics["test"]["profile"]["accuracy"],
                metrics["test"]["situation"]["accuracy"],
                metrics["test"]["product"]["accuracy"],
            )
        except Exception as e:
            self._context_engine = None
            self.logger.error(f"Erro ao carregar classificadores locais: {e}")

    def setup_gemini(self):
        if not self.api_key:
            self.logger.warning("GEMINI_API_KEY não configurada. Chatbot usará RAG local e respostas offline.")
            return
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", FutureWarning)
                import google.generativeai as genai

            genai.configure(api_key=self.api_key)
            self.client = genai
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
        self._cached_user_memory = None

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
        self._cached_user_memory = None

    def _can_use_remote_ai(self) -> bool:
        """Retorna True quando a IA remota pode ser usada nesta janela."""
        if not self.api_available:
            return False
        if self._quota_block_until and datetime.now() < self._quota_block_until:
            return False
        return True

    def _set_quota_backoff(self, error_text: str):
        """Aplica backoff local ao detectar quota/rate limit no provedor."""
        retry_match = re.search(r"retry in\s+([0-9]+(?:\.[0-9]+)?)s", error_text, re.IGNORECASE)
        retry_seconds = float(retry_match.group(1)) if retry_match else 60.0
        if "PerDay" in error_text or "daily" in error_text.lower():
            retry_seconds = max(retry_seconds, 3600.0)

        self._quota_block_until = datetime.now() + timedelta(seconds=retry_seconds)
        self._quota_notice_shown = False
        self._gemini_chat = None
        self._last_api_error = error_text
        self.logger.warning(
            "Gemini indisponível por quota/rate limit; usando fallback local até %s",
            self._quota_block_until.strftime("%Y-%m-%d %H:%M:%S"),
        )

    def _build_offline_notice(self) -> str:
        if self._quota_notice_shown:
            return ""
        self._quota_notice_shown = True
        if self._quota_block_until:
            return (
                "Aviso: a IA online está temporariamente indisponível por limite de cota. "
                "Vou responder em modo offline com base nos seus dados locais.\n\n"
            )
        return ""

    def _is_greeting(self, text: str) -> bool:
        greetings = ("oi", "olá", "ola", "bom dia", "boa tarde", "boa noite", "e aí", "e ai")
        return any(text.startswith(g) or text == g for g in greetings)

    def _detect_topic(self, text: str) -> str | None:
        topic_scores = {}
        for topic, words in _TOPIC_KEYWORDS.items():
            score = sum(1 for word in words if word in text)
            if score > 0:
                topic_scores[topic] = score
        if not topic_scores:
            return None
        return max(topic_scores, key=topic_scores.get)

    def _build_financial_snapshot(self) -> str:
        data = self._get_user_financial_data()
        top_category = data["top_categories"][0] if data["top_categories"] else None
        lines = [
            f"Saldo atual: R$ {data['saldo']:.2f}",
            f"Receitas 90d: R$ {data['total_income']:.2f}",
            f"Despesas 90d: R$ {data['total_expense']:.2f}",
            f"Investimentos 90d: R$ {data['total_investment']:.2f}",
        ]
        if top_category:
            lines.append(f"Maior categoria de gasto: {top_category[0]} (R$ {top_category[1]:.2f})")
        if data["goals"]:
            goal = data["goals"][0]
            lines.append(f"Meta em destaque: {goal['title']} ({goal['progress_pct']}% concluída)")
        return "\n".join(lines)

    def _infer_user_memory(self) -> dict:
        if self._cached_user_memory is not None:
            return self._cached_user_memory

        data = self._get_user_financial_data()
        history = self._load_history_from_sqlite(limit=12)
        recent_user_msgs = [
            item["content"]
            for item in history
            if item.get("role") == "user"
        ]
        joined_recent = " ".join(recent_user_msgs).lower()

        memory = {
            "financial_status": "estável",
            "priority": "organização financeira",
            "behavior_flags": [],
            "profile_guess": None,
            "situation_guess": None,
            "product_interest": None,
        }

        if data["saldo"] < 0:
            memory["financial_status"] = "saldo negativo"
            memory["priority"] = "recuperar o caixa"
        elif data["total_expense"] > data["total_income"] and data["total_income"] > 0:
            memory["financial_status"] = "despesas acima das receitas"
            memory["priority"] = "ajustar orçamento"
        elif data["total_investment"] > 0:
            memory["financial_status"] = "já investe"
            memory["priority"] = "melhorar alocação"

        if "cartão" in joined_recent or "fatura" in joined_recent:
            memory["behavior_flags"].append("usa cartão com frequência")
        if "reserva" in joined_recent:
            memory["behavior_flags"].append("buscando reserva de emergência")
        if data["goals"]:
            memory["behavior_flags"].append("possui metas ativas")
        if data["budgets"]:
            memory["behavior_flags"].append("usa orçamentos mensais")

        if self._context_engine and recent_user_msgs:
            context = self._context_engine.classify(recent_user_msgs[-1])
            profile = context["profile"]
            situation = context["situation"]
            product = context["product"]
            last_query = recent_user_msgs[-1]
            if profile["confidence"] >= 0.45 and self._prediction_matches_query(last_query, profile["label"]):
                memory["profile_guess"] = profile["label"]
            if situation["confidence"] >= 0.45 and self._prediction_matches_query(last_query, situation["label"]):
                memory["situation_guess"] = situation["label"]
            if product["confidence"] >= 0.45 and self._prediction_matches_query(last_query, product["label"]):
                memory["product_interest"] = product["label"]

        self._cached_user_memory = memory
        return memory

    def _build_user_memory_summary(self) -> str:
        memory = self._infer_user_memory()
        lines = [
            f"Status percebido: {memory['financial_status']}",
            f"Prioridade provável: {memory['priority']}",
        ]
        if memory["profile_guess"]:
            lines.append(f"Perfil sugerido: {memory['profile_guess']}")
        if memory["situation_guess"]:
            lines.append(f"Situação sugerida: {memory['situation_guess']}")
        if memory["product_interest"]:
            lines.append(f"Interesse de produto: {memory['product_interest']}")
        if memory["behavior_flags"]:
            lines.append(f"Sinais observados: {', '.join(memory['behavior_flags'][:3])}")
        return "\n".join(lines)

    def _prediction_matches_query(self, query: str, label: str | None) -> bool:
        if not query or not label:
            return False
        query_lower = self._expand_query_with_hints(query).lower()
        tokens = [
            token for token in re.split(r"[-_\s]+", label.lower())
            if len(token) >= 4 and token not in {"help", "query", "menu", "amplo"}
        ]
        return any(token in query_lower for token in tokens)

    def _expand_query_with_hints(self, message: str) -> str:
        text = message.lower()
        hints = []
        for pattern, expansions in _QUERY_SYNONYM_HINTS.items():
            if pattern in text:
                hints.extend(expansions)
        if not hints:
            return message
        return f"{message} " + " ".join(hints)

    def _build_budget_analysis(self) -> str:
        data = self._get_user_financial_data()
        lines = ["Resumo financeiro atual:", self._build_financial_snapshot()]
        if data["budgets"]:
            critical = [b for b in data["budgets"] if b["pct"] >= 100]
            warning = [b for b in data["budgets"] if 80 <= b["pct"] < 100]
            if critical:
                lines.append("")
                lines.append("Orçamentos estourados:")
                lines.extend([f"- {b['category']}: {b['pct']}% do limite" for b in critical[:3]])
            elif warning:
                lines.append("")
                lines.append("Categorias em atenção:")
                lines.extend([f"- {b['category']}: {b['pct']}% do limite" for b in warning[:3]])
        elif data["top_categories"]:
            lines.append("")
            lines.append("Top gastos recentes:")
            lines.extend([f"- {cat}: R$ {value:.2f}" for cat, value in data["top_categories"][:3]])

        lines.append("")
        lines.append("Se quiser, eu posso te orientar em economia, orçamento, dívidas ou investimentos.")
        return "\n".join(lines)

    def _build_topic_response(self, topic: str, message: str, search_context: str = "") -> str:
        base = _FALLBACK_RESPONSES.get(topic) or _FALLBACK_RESPONSES.get("contextual") or _FALLBACK_RESPONSES.get("default", "")
        data = self._get_user_financial_data()
        extras = []

        if topic == "economia" and data["top_categories"]:
            extras.append("Seus maiores gastos recentes foram:")
            extras.extend([f"- {cat}: R$ {value:.2f}" for cat, value in data["top_categories"][:3]])
        elif topic == "metas" and data["goals"]:
            extras.append("Metas ativas:")
            extras.extend([
                f"- {g['title']}: {g['progress_pct']}% concluída, faltam R$ {g['missing']:.2f}"
                for g in data["goals"][:3]
            ])
        elif topic == "orcamento" and data["budgets"]:
            extras.append("Situação dos seus orçamentos:")
            extras.extend([
                f"- {b['category']}: R$ {b['spent']:.2f} de R$ {b['limit']:.2f} ({b['pct']}%)"
                for b in data["budgets"][:3]
            ])
        elif topic == "dividas" and data["saldo"] < 0:
            extras.append(f"Seu saldo atual está negativo em R$ {abs(data['saldo']):.2f}. Priorize estabilizar o caixa.")
        elif topic == "investimentos":
            extras.append(f"Nos últimos 90 dias você registrou R$ {data['total_investment']:.2f} em investimentos.")

        if search_context:
            extras.append("Referências encontradas na web:")
            extras.extend([f"- {line}" for line in search_context.splitlines()[:3]])

        if extras:
            return f"{base}\n\n" + "\n".join(extras)
        return base

    def _retrieve_local_knowledge(self, message: str, top_k: int = 3) -> list[dict]:
        if not self._local_kb:
            return []
        try:
            hinted_message = self._expand_query_with_hints(message)
            topic = self._detect_topic(hinted_message.lower())
            context = self._context_engine.classify(hinted_message) if self._context_engine else {}
            expanded_terms = [hinted_message]
            if topic:
                expanded_terms.append(topic)
            for key in ("profile", "situation", "product", "intent"):
                prediction = context.get(key) or {}
                if (
                    prediction.get("label")
                    and prediction.get("confidence", 0) >= 0.35
                    and (key == "intent" or self._prediction_matches_query(message, prediction["label"]))
                ):
                    expanded_terms.append(prediction["label"].replace("-", " "))
            expanded_query = " ".join(expanded_terms)
            results = self._local_kb.search(expanded_query, top_k=top_k + 4, min_score=0.08)
            if not results:
                return []

            for doc in results:
                rank_score = doc["score"]
                doc_text = " ".join([
                    doc.get("id", ""),
                    doc.get("title", ""),
                    doc.get("category", ""),
                    " ".join(doc.get("keywords", [])),
                ]).lower()

                if topic:
                    if doc["category"] == topic:
                        rank_score += 0.35
                    elif topic in doc.get("keywords", []):
                        rank_score += 0.15

                if context:
                    profile = context.get("profile") or {}
                    situation = context.get("situation") or {}
                    product = context.get("product") or {}
                    intent = context.get("intent") or {}

                    if (
                        profile.get("label")
                        and profile.get("confidence", 0) >= 0.45
                        and self._prediction_matches_query(message, profile["label"])
                        and profile["label"] in doc_text
                    ):
                        rank_score += 0.45
                    if (
                        situation.get("label")
                        and situation.get("confidence", 0) >= 0.45
                        and self._prediction_matches_query(message, situation["label"])
                        and situation["label"] in doc_text
                    ):
                        rank_score += 0.45
                    if (
                        product.get("label")
                        and product.get("confidence", 0) >= 0.45
                        and self._prediction_matches_query(message, product["label"])
                        and product["label"] in doc_text
                    ):
                        rank_score += 0.45
                    if intent.get("label") == "investment_help" and doc["category"] == "investimentos":
                        rank_score += 0.15
                    if intent.get("label") == "debt_help" and doc["category"] == "dividas":
                        rank_score += 0.15
                    if intent.get("label") == "goal_help" and doc["category"] == "metas":
                        rank_score += 0.15
                    if intent.get("label") == "budget_query" and doc["category"] == "orcamento":
                        rank_score += 0.15

                doc["_rank_score"] = rank_score

            results.sort(key=lambda item: item.get("_rank_score", item["score"]), reverse=True)

            return results[:top_k]
        except Exception as e:
            self.logger.warning(f"Erro na busca local de conhecimento: {e}")
            return []

    def _build_personalized_knowledge_note(self, category: str) -> str:
        data = self._get_user_financial_data()

        if category == "orcamento":
            if data["top_categories"]:
                cat, value = data["top_categories"][0]
                return f"No seu histórico, a maior categoria de gasto recente é {cat} com R$ {value:.2f}."
            if data["total_expense"] > 0:
                return f"Nos últimos 90 dias você registrou R$ {data['total_expense']:.2f} em despesas."

        if category == "dividas" and data["saldo"] < 0:
            return f"Seu saldo atual está negativo em R$ {abs(data['saldo']):.2f}, então preservar caixa deve vir antes de aumentar risco."

        if category == "investimentos":
            if data["total_expense"] > 0:
                reserve_target = data["total_expense"] / 3
                return (
                    f"Pelos seus últimos 90 dias, uma reserva inicial de 1 mês de despesas seria perto de "
                    f"R$ {reserve_target:.2f}."
                )
            return f"Até agora você registrou R$ {data['total_investment']:.2f} em investimentos nos últimos 90 dias."

        if category == "metas" and data["goals"]:
            goal = data["goals"][0]
            return f"Sua meta mais avançada hoje é {goal['title']}, com {goal['progress_pct']}% concluída."

        if category == "reserva" and data["total_expense"] > 0:
            reserve_floor = data["total_expense"] / 3
            reserve_ideal = (data["total_expense"] / 3) * 2
            return (
                f"Com base nas suas despesas dos últimos 90 dias, uma faixa inicial de reserva ficaria entre "
                f"R$ {reserve_floor:.2f} e R$ {reserve_ideal:.2f}."
            )

        return ""

    def _compose_local_rag_response(self, message: str, retrieved_docs: list[dict], search_context: str = "") -> str:
        top_doc = retrieved_docs[0]
        context = self._context_engine.classify(message) if self._context_engine else {}
        sections = [
            f"Base local encontrada: {top_doc['title']}.",
            "",
            top_doc["content"],
        ]

        if context:
            context_lines = []
            for key, label_name in (
                ("intent", "Intenção"),
                ("profile", "Perfil"),
                ("situation", "Situação"),
                ("product", "Produto"),
            ):
                prediction = context.get(key) or {}
                if (
                    prediction.get("label")
                    and prediction.get("confidence", 0) >= 0.45
                    and (key == "intent" or self._prediction_matches_query(message, prediction["label"]))
                ):
                    context_lines.append(f"- {label_name}: {prediction['label']} ({prediction['confidence']:.2f})")
            if context_lines:
                sections.append("")
                sections.append("Leitura contextual da pergunta:")
                sections.extend(context_lines)

        if top_doc.get("steps"):
            sections.append("")
            sections.append("Passos práticos:")
            sections.extend([f"- {step}" for step in top_doc["steps"][:4]])

        if top_doc.get("warnings"):
            sections.append("")
            sections.append("Cuidados:")
            sections.extend([f"- {warning}" for warning in top_doc["warnings"][:2]])

        personalized = self._build_personalized_knowledge_note(top_doc["category"])
        if personalized:
            sections.append("")
            sections.append(f"Aplicando ao seu caso: {personalized}")

        sections.append("")
        sections.append("Memória financeira resumida:")
        sections.append(self._build_user_memory_summary())

        related = [doc["title"] for doc in retrieved_docs[1:]]
        if related:
            sections.append("")
            sections.append("Assuntos relacionados na base local:")
            sections.extend([f"- {title}" for title in related[:2]])

        if search_context:
            sections.append("")
            sections.append("Complemento encontrado fora da base local:")
            sections.extend([f"- {line}" for line in search_context.splitlines()[:2]])

        follow_up = top_doc.get("follow_up")
        if follow_up:
            sections.append("")
            sections.append(follow_up)

        return "\n".join(sections)

    # ── Session Lifecycle ─────────────────────────────────────────────────────

    def start_session(self):
        """Inicia uma nova sessão de chat: limpa estado, carrega histórico e insights."""
        self._session_id = str(uuid.uuid4())
        self._gemini_chat = None
        self._quota_notice_shown = False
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
        if not self._can_use_remote_ai() or not self._session_id:
            return
        
        history = self._load_history_from_sqlite(limit=20)
        if len(history) < 2:
            return

        chat_text = "\n".join([f"{m['role']}: {m['content']}" for m in history])
        prompt = f"""Analise a conversa abaixo entre um usuário e seu assistente financeiro.
Extraia fatos importantes sobre o perfil financeiro do usuário (ex: 'gosta de viajar', 'preocupado com reserva', 'possui carro').
Responda APENAS um JSON plano com chaves descritivas e valores curtos.

CONVERSA:
{chat_text}
"""
        try:
            # Chamada rápida (flash) para manter o close_session ágil
            model = self.client.GenerativeModel(
                self._model_name,
                system_instruction=self._build_system_instruction(),
            )
            response = model.generate_content(prompt)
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

        if not self._can_use_remote_ai():
            response = self._get_intelligent_fallback_response(clean_msg)
            self._save_message_sqlite("model", response)
            return response

        try:
            # 1. Garantir que o chat existe (histórico carregado)
            if not self._gemini_chat:
                history = self._load_history_for_gemini()
                # Removemos a última mensagem que acabamos de salvar pois ela será enviada via send_message
                if history and history[-1]["parts"][0]["text"] == clean_msg:
                    history.pop()

                model = self.client.GenerativeModel(
                    self._model_name,
                    system_instruction=self._build_system_instruction(),
                )
                self._gemini_chat = model.start_chat(history=history)

            # 2. Enviar mensagem com Grounding
            response = self._gemini_chat.send_message(clean_msg)
            text = response.text
            
            # 3. Salvar resposta no SQLite
            self._save_message_sqlite("model", text)
            
            return self._format_response(text)

        except Exception as e:
            error_text = str(e)
            self.logger.error(f"Erro no Gemini: {error_text}")
            if "429" in error_text or "quota" in error_text.lower() or "rate limit" in error_text.lower():
                self._set_quota_backoff(error_text)
            # Fallback para DuckDuckGo + Fallback Respostas
            response = self._get_grounded_fallback(clean_msg)
            self._save_message_sqlite("model", response)
            return response

    def _get_grounded_fallback(self, message: str) -> str:
        """Fallback usando DuckDuckGo Search + Resposta Contextual."""
        search_context = ""
        try:
            with warnings.catch_warnings():
                from duckduckgo_search import DDGS

            original_warn = warnings.warn
            try:
                warnings.warn = lambda *args, **kwargs: None
                with DDGS() as ddgs:
                    results = list(ddgs.text(f"{message} finanças brasil", max_results=3))
                    if results:
                        search_context = "\n".join([f"- {r['title']}: {r['body']}" for r in results])
            finally:
                warnings.warn = original_warn
        except Exception as e:
            self.logger.warning(f"DuckDuckGo fallback falhou: {e}")

        # Se tiver Gemini mas falhou o chat (ex: erro de histórico), tenta via contents direto
        if self._can_use_remote_ai():
            try:
                prompt = (
                    f"O usuário perguntou: '{message}'.\n\n"
                    f"CONTEXTO DE BUSCA WEB:\n{search_context}\n\n"
                    "Responda de forma útil usando o contexto acima se relevante."
                )
                model = self.client.GenerativeModel(
                    self._model_name,
                    system_instruction=self._build_system_instruction(),
                )
                resp = model.generate_content(prompt)
                return self._format_response(resp.text)
            except:
                pass

        return self._get_intelligent_fallback_response(message, search_context=search_context)

    def _format_response(self, text: str) -> str:
        """Formata markdown e quebras de linha."""
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()

    def _get_intelligent_fallback_response(self, message: str, search_context: str = "") -> str:
        """Resposta offline: contextual, orientada por intenção e usando os dados locais."""
        message_lower = message.lower()
        notice = self._build_offline_notice()
        context = self._context_engine.classify(message) if self._context_engine else {}

        if self._is_greeting(message_lower):
            return notice + (
                "Olá. Posso te ajudar com orçamento, gastos, investimentos, dívidas, metas e análise do seu histórico.\n\n"
                + self._build_financial_snapshot()
            )

        if any(term in message_lower for term in ("saldo", "resumo", "situação financeira", "situacao financeira", "como estou", "analisar gastos", "meus gastos")):
            return notice + self._build_budget_analysis()

        if any(term in message_lower for term in ("ajuda", "o que você faz", "o que voce faz", "comandos", "menu")):
            return notice + _FALLBACK_RESPONSES.get("default", "Posso te ajudar com finanças pessoais.")

        retrieved_docs = self._retrieve_local_knowledge(message)
        if retrieved_docs:
            return notice + self._compose_local_rag_response(message, retrieved_docs, search_context=search_context)

        intent = context.get("intent", {})
        if intent.get("label") == "budget_query":
            return notice + self._build_budget_analysis()

        topic = self._detect_topic(message_lower)
        if topic:
            return notice + self._build_topic_response(topic, message, search_context=search_context)

        data = self._get_user_financial_data()
        generic = [
            "Estou em modo offline, então não vou improvisar respostas genéricas fora do contexto financeiro.",
            "",
            "Posso responder bem quando você perguntar de forma objetiva, por exemplo:",
            "- \"Como estão meus gastos este mês?\"",
            "- \"Onde investir R$ 5.000?\"",
            "- \"Como sair do vermelho?\"",
            "- \"Monte um orçamento para mim\"",
        ]
        if data["recent_transactions"]:
            last_tx = data["recent_transactions"][-1]
            generic.extend([
                "",
                f"Última transação registrada: {last_tx['category']} em {last_tx['date']} no valor de R$ {last_tx['amount']:.2f}.",
            ])
        return notice + "\n".join(generic)
