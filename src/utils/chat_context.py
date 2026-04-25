import json
from pathlib import Path

from src.ml.models.text_classifier import TextClassifier


_DATASET_DIR = Path(__file__).parent.parent / "config" / "datasets"


class ChatContextEngine:
    """Treina e serve classificadores locais para enriquecer o RAG."""

    TASKS = {
        "intent": {
            "train": _DATASET_DIR / "intent_train.json",
            "test": _DATASET_DIR / "intent_test.json",
        },
        "profile": {
            "train": _DATASET_DIR / "profile_train.json",
            "test": _DATASET_DIR / "profile_test.json",
        },
        "situation": {
            "train": _DATASET_DIR / "situation_train.json",
            "test": _DATASET_DIR / "situation_test.json",
        },
        "product": {
            "train": _DATASET_DIR / "product_train.json",
            "test": _DATASET_DIR / "product_test.json",
        },
    }

    def __init__(self):
        self.classifiers = {
            task: TextClassifier(task_name=task)
            for task in self.TASKS
        }
        self.training_metrics = {}
        self.evaluation_metrics = {}
        self._train_all()

    def _train_all(self):
        for task, paths in self.TASKS.items():
            classifier = self.classifiers[task]
            self.training_metrics[task] = classifier.train_from_json(paths["train"])
            self.evaluation_metrics[task] = classifier.evaluate_from_json(paths["test"])

    def classify(self, text: str) -> dict:
        return {
            task: classifier.predict(text)
            for task, classifier in self.classifiers.items()
        }

    def get_metrics(self) -> dict:
        return {
            "train": self.training_metrics,
            "test": self.evaluation_metrics,
        }

    def load_json(self, name: str) -> list:
        with open(_DATASET_DIR / name, encoding="utf-8") as handle:
            return json.load(handle)
