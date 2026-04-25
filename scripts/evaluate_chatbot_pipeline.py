import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.controllers.chatbot_controller import ChatbotController
from src.utils.chat_context import ChatContextEngine


DATASET_DIR = ROOT / "src" / "config" / "datasets"


def load_json(name: str):
    with open(DATASET_DIR / name, encoding="utf-8") as handle:
        return json.load(handle)


def evaluate_classifiers():
    engine = ChatContextEngine()
    metrics = engine.get_metrics()
    noisy = {}
    for task in ("intent", "profile", "situation", "product"):
        noisy[f"{task}_noisy"] = engine.classifiers[task].evaluate_from_json(
            DATASET_DIR / f"{task}_test_noisy.json"
        )
    metrics["noisy_test"] = noisy
    return metrics


def evaluate_retrieval(chatbot: ChatbotController, dataset_name: str = "retrieval_eval.json"):
    rows = load_json(dataset_name)
    hits = 0
    details = []

    for row in rows:
        docs = chatbot._retrieve_local_knowledge(row["query"], top_k=3)
        returned_ids = [doc["id"] for doc in docs]
        matched = any(doc_id in returned_ids for doc_id in row["expected_doc_ids"])
        hits += int(matched)
        details.append({
            "query": row["query"],
            "expected": row["expected_doc_ids"],
            "returned": returned_ids,
            "matched": matched,
        })

    return {
        "hit_rate_at_3": round(hits / len(rows), 4) if rows else 0.0,
        "samples": len(rows),
        "details": details,
    }


def evaluate_responses(chatbot: ChatbotController, dataset_name: str = "response_eval.json"):
    rows = load_json(dataset_name)
    hits = 0
    details = []

    for row in rows:
        response = chatbot._get_intelligent_fallback_response(row["query"])
        lowered = response.lower()
        matched_terms = [term for term in row["must_contain_any"] if term.lower() in lowered]
        matched = bool(matched_terms)
        hits += int(matched)
        details.append({
            "query": row["query"],
            "matched_terms": matched_terms,
            "matched": matched,
        })

    return {
        "response_hit_rate": round(hits / len(rows), 4) if rows else 0.0,
        "samples": len(rows),
        "details": details,
    }


def main():
    chatbot = ChatbotController()
    results = {
        "classification": evaluate_classifiers(),
        "retrieval": {
            "clean": evaluate_retrieval(chatbot, "retrieval_eval.json"),
            "noisy": evaluate_retrieval(chatbot, "retrieval_eval_noisy.json"),
        },
        "responses": {
            "clean": evaluate_responses(chatbot, "response_eval.json"),
            "noisy": evaluate_responses(chatbot, "response_eval_noisy.json"),
        },
    }
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
