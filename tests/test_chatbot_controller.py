"""Testes unitários do ChatbotController — sem API real (mocks)."""
import sqlite3
import threading
import uuid
import os
import pytest
from pathlib import Path
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def make_user(uid="user-123"):
    u = MagicMock()
    u.id = uid
    u.email = "test@example.com"
    u.user_metadata = {"full_name": "Testador"}
    return u


def make_controller(uid="user-123", with_gemini=False):
    """Cria ChatbotController com dependências mockadas."""
    from src.controllers.chatbot_controller import ChatbotController

    user = make_user(uid)
    tx_ctrl = MagicMock()
    goal_ctrl = MagicMock()
    budget_ctrl = MagicMock()

    with patch.dict("os.environ", {"GEMINI_API_KEY": "fake" if with_gemini else ""}):
        with patch("src.controllers.chatbot_controller.AI_ENABLED", with_gemini):
            ctrl = ChatbotController(
                user=user,
                transaction_controller=tx_ctrl,
                goal_controller=goal_ctrl,
                budget_controller=budget_ctrl,
            )
            if with_gemini:
                ctrl.api_available = True
                ctrl.client = MagicMock()
                ctrl._model_name = "gemini-2.0-flash"
            else:
                ctrl.api_available = False
    return ctrl


# ---------------------------------------------------------------------------
# SQLite helpers
# ---------------------------------------------------------------------------

class TestSQLiteHelpers:
    def test_open_sqlite_creates_table(self, tmp_path):
        from src.controllers.chatbot_controller import ChatbotController
        ctrl = make_controller()
        db_path = str(tmp_path / "test_chat.db")
        ctrl._open_sqlite(db_path)
        assert ctrl._sqlite_conn is not None
        cur = ctrl._sqlite_conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='chat_messages'")
        assert cur.fetchone() is not None
        ctrl._sqlite_conn.close()

    def test_save_and_load_message(self, tmp_path):
        from src.controllers.chatbot_controller import ChatbotController
        ctrl = make_controller()
        db_path = str(tmp_path / "test_chat.db")
        ctrl._open_sqlite(db_path)
        ctrl._session_id = "sess-001"

        ctrl._save_message_sqlite("user", "quanto gastei?")
        ctrl._save_message_sqlite("model", "Você gastou R$ 500.")

        rows = ctrl._load_history_from_sqlite(limit=20)
        assert len(rows) == 2
        assert rows[0]["role"] == "user"
        assert rows[0]["content"] == "quanto gastei?"
        assert rows[1]["role"] == "model"
        assert rows[1]["content"] == "Você gastou R$ 500."
        ctrl._sqlite_conn.close()

    def test_save_message_rotates_at_limit(self, tmp_path):
        from src.controllers.chatbot_controller import ChatbotController
        ctrl = make_controller()
        db_path = str(tmp_path / "test_chat.db")
        ctrl._open_sqlite(db_path)
        ctrl._session_id = "sess-001"
        ctrl.HISTORY_KEEP_LOCAL = 5  # limite baixo para o teste

        for i in range(7):
            ctrl._save_message_sqlite("user", f"msg {i}")

        rows = ctrl._load_history_from_sqlite(limit=100)
        assert len(rows) <= 5
        # Deve ter mantido as mais recentes (msg 2 a 6)
        assert rows[-1]["content"] == "msg 6"
        ctrl._sqlite_conn.close()

    def test_load_history_for_gemini_format(self, tmp_path):
        from src.controllers.chatbot_controller import ChatbotController
        ctrl = make_controller()
        db_path = str(tmp_path / "test_chat.db")
        ctrl._open_sqlite(db_path)
        ctrl._session_id = "sess-001"
        ctrl._save_message_sqlite("user", "olá")
        ctrl._save_message_sqlite("model", "oi!")

        history = ctrl._load_history_for_gemini()
        assert len(history) == 2
        # Formato obrigatório para Gemini
        assert "parts" in history[0]
        assert history[0]["role"] in ("user", "model")
        assert history[0]["parts"][0]["text"] == "olá"
        ctrl._sqlite_conn.close()


# ---------------------------------------------------------------------------
# Financial context builder
# ---------------------------------------------------------------------------

class TestFinancialContextBuilder:
    def test_build_system_instruction_contains_username(self):
        ctrl = make_controller()
        prompt = ctrl._build_system_instruction()
        assert "Testador" in prompt or "test@example.com" in prompt

    def test_build_system_instruction_with_transaction_data(self):
        ctrl = make_controller()
        # Mock transaction_controller.get_transactions
        ctrl.transaction_controller.get_transactions.return_value = [
            {"type": "income",     "amount": "3000", "category": "Salário",    "date": "2026-03-01", "description": ""},
            {"type": "expense",    "amount": "500",  "category": "Alimentação","date": "2026-03-05", "description": ""},
            {"type": "investment", "amount": "200",  "category": "CDB",        "date": "2026-03-10", "description": ""},
        ]
        ctrl.transaction_controller.get_balance.return_value = 2300.0
        ctrl.goal_controller.get_goals.return_value = [
            {"title": "Carro", "target_amount": 50000, "current_amount": 10000,
             "deadline": "2027-01-01", "status": "active"}
        ]
        prompt = ctrl._build_system_instruction()
        assert "R$" in prompt
        assert "Alimentação" in prompt or "Salário" in prompt

    def test_financial_cache_respects_ttl(self):
        ctrl = make_controller()
        ctrl.transaction_controller.get_transactions.return_value = []
        ctrl.transaction_controller.get_balance.return_value = 0.0
        ctrl.goal_controller.get_goals.return_value = []

        ctrl._get_user_financial_data()
        ctrl._get_user_financial_data()
        # Segunda chamada deve usar cache (get_transactions chamado apenas 1x)
        assert ctrl.transaction_controller.get_transactions.call_count == 1

    def test_invalidate_financial_cache(self):
        ctrl = make_controller()
        ctrl.transaction_controller.get_transactions.return_value = []
        ctrl.transaction_controller.get_balance.return_value = 0.0
        ctrl.goal_controller.get_goals.return_value = []

        ctrl._get_user_financial_data()
        ctrl.invalidate_financial_cache()
        ctrl._get_user_financial_data()
        assert ctrl.transaction_controller.get_transactions.call_count == 2


# ---------------------------------------------------------------------------
# Session lifecycle
# ---------------------------------------------------------------------------

class TestSessionLifecycle:
    def test_start_session_initializes_state(self, tmp_path):
        ctrl = make_controller()
        db_path = str(tmp_path / "session.db")
        # Injetar db_path para o teste
        with patch("src.controllers.chatbot_controller._SQLITE_DB_PATH", db_path):
            ctrl.start_session()
            assert ctrl._session_id is not None
            assert ctrl._sqlite_conn is not None
            assert ctrl._gemini_chat is None

    def test_close_session_cleans_up(self, tmp_path):
        ctrl = make_controller()
        db_path = str(tmp_path / "session.db")
        with patch("src.controllers.chatbot_controller._SQLITE_DB_PATH", db_path):
            ctrl.start_session()
            sid = ctrl._session_id
            ctrl.close_session()
            assert ctrl._session_id is None
            assert ctrl._gemini_chat is None



# ---------------------------------------------------------------------------
# Grounding and responses
# ---------------------------------------------------------------------------

class TestGrounding:
    def test_get_response_offline_fallback(self):
        ctrl = make_controller(with_gemini=False)
        resp = ctrl.get_response("quero economizar")
        assert len(resp) > 10
        assert "investimento" not in resp or "economizar" in resp # Depende do JSON

    def test_get_response_gemini_calls_send_message(self):
        ctrl = make_controller(with_gemini=True)
        ctrl.client.chats.create.return_value = MagicMock()
        ctrl.client.chats.create.return_value.send_message.return_value.text = "Resposta do Gemini"
        
        # Simular session_id ativo
        ctrl._session_id = "test-sess"
        ctrl._open_sqlite(":memory:")
        
        resp = ctrl.get_response("olá")
        assert resp == "Resposta do Gemini"
        assert ctrl.client.chats.create.called
