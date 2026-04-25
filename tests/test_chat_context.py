import json
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.controllers.chatbot_controller import ChatbotController
from src.utils.chat_context import ChatContextEngine


DATASET_DIR = Path(__file__).resolve().parents[1] / "src" / "config" / "datasets"


class TestChatContextEngine(unittest.TestCase):
    def setUp(self):
        self.engine = ChatContextEngine()

    def test_metrics_exist_for_all_tasks(self):
        metrics = self.engine.get_metrics()
        for task in ("intent", "profile", "situation", "product"):
            self.assertIn(task, metrics["train"])
            self.assertIn(task, metrics["test"])
            self.assertIn("accuracy", metrics["test"][task])

    def test_can_classify_known_queries(self):
        result = self.engine.classify("sou estudante e preciso organizar meu dinheiro")
        self.assertIn("profile", result)
        self.assertIn("label", result["profile"])


class TestChatbotRetrieval(unittest.TestCase):
    def setUp(self):
        self.chatbot = ChatbotController()

    def test_retrieval_matches_expected_documents(self):
        with open(DATASET_DIR / "retrieval_eval.json", encoding="utf-8") as handle:
            rows = json.load(handle)

        hits = 0
        for row in rows:
            docs = self.chatbot._retrieve_local_knowledge(row["query"], top_k=3)
            returned = [doc["id"] for doc in docs]
            if any(doc_id in returned for doc_id in row["expected_doc_ids"]):
                hits += 1

        self.assertGreaterEqual(hits, int(len(rows) * 0.7))

    def test_response_contains_expected_terms(self):
        with open(DATASET_DIR / "response_eval.json", encoding="utf-8") as handle:
            rows = json.load(handle)

        for row in rows:
            response = self.chatbot._get_intelligent_fallback_response(row["query"]).lower()
            self.assertTrue(any(term.lower() in response for term in row["must_contain_any"]))
