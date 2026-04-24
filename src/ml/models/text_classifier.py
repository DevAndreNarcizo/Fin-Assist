import json
import os
import re
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import SGDClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline


class TextClassifier:
    """Classificador textual genérico para tarefas supervisionadas locais."""

    MIN_SAMPLES = 20

    def __init__(self, task_name: str = "text"):
        self.task_name = task_name
        self.pipeline = Pipeline([
            ("tfidf", TfidfVectorizer(
                max_features=2000,
                ngram_range=(1, 3),
                sublinear_tf=True,
                min_df=1,
                max_df=0.95,
                strip_accents="unicode",
            )),
            ("classifier", SGDClassifier(
                loss="modified_huber",
                alpha=1e-4,
                max_iter=1500,
                random_state=42,
                class_weight="balanced",
            )),
        ])
        self.is_trained = False
        self._classes = []

    def _clean_text(self, text: str) -> str:
        if not text:
            return ""
        text = str(text).lower()
        text = re.sub(r"[^a-záàâãéèêíïóôõöúçñ0-9\\s]", " ", text)
        text = re.sub(r"\\s+", " ", text)
        return text.strip()

    def _augment_data(self, texts: list[str], labels: list[str]) -> tuple[list[str], list[str]]:
        augmented_texts = list(texts)
        augmented_labels = list(labels)

        for text, label in zip(texts, labels):
            words = text.split()
            if len(words) >= 3:
                augmented_texts.append(" ".join(words[:-1]))
                augmented_labels.append(label)
                augmented_texts.append(" ".join(words[1:]))
                augmented_labels.append(label)

        return augmented_texts, augmented_labels

    def train_samples(self, samples: list[dict]) -> dict:
        texts = [self._clean_text(item.get("text", "")) for item in samples]
        labels = [item.get("label", "") for item in samples]

        valid = [(text, label) for text, label in zip(texts, labels) if text and label]
        if len(valid) < self.MIN_SAMPLES:
            return {"error": f"Dados insuficientes para {self.task_name} (mínimo {self.MIN_SAMPLES})"}

        x_orig, y_orig = zip(*valid)
        x_orig, y_orig = list(x_orig), list(y_orig)
        x_aug, y_aug = self._augment_data(x_orig, y_orig)

        self.pipeline.fit(x_aug, y_aug)
        self._classes = list(self.pipeline.classes_)
        self.is_trained = True

        unique_labels = set(y_orig)
        min_per_class = min(y_orig.count(label) for label in unique_labels)
        n_splits = min(5, min_per_class) if min_per_class >= 2 else 0

        cv_scores = None
        if n_splits >= 2:
            try:
                skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)
                cv_scores = cross_val_score(self.pipeline, x_orig, y_orig, cv=skf, scoring="accuracy")
                accuracy = float(np.mean(cv_scores))
            except Exception:
                accuracy = float(self.pipeline.score(x_orig, y_orig))
        else:
            accuracy = float(self.pipeline.score(x_orig, y_orig))

        return {
            "success": True,
            "samples": len(x_orig),
            "augmented_samples": len(x_aug),
            "accuracy": round(accuracy, 4),
            "cv_std": round(float(np.std(cv_scores)), 4) if cv_scores is not None else 0.0,
            "classes": len(unique_labels),
        }

    def train_from_json(self, path: str | Path) -> dict:
        with open(path, encoding="utf-8") as handle:
            samples = json.load(handle)
        return self.train_samples(samples)

    def predict(self, text: str) -> dict:
        if not self.is_trained:
            return {"label": None, "confidence": 0.0}

        clean = self._clean_text(text)
        if not clean:
            return {"label": None, "confidence": 0.0}

        label = self.pipeline.predict([clean])[0]
        try:
            probs = self.pipeline.predict_proba([clean])[0]
            confidence = float(max(probs))
        except Exception:
            confidence = 0.65

        return {"label": label, "confidence": round(confidence, 4)}

    def evaluate_samples(self, samples: list[dict]) -> dict:
        valid = [item for item in samples if item.get("text") and item.get("label")]
        if not valid:
            return {"accuracy": 0.0, "samples": 0}

        correct = 0
        predictions = []
        for item in valid:
            pred = self.predict(item["text"])
            predictions.append(pred)
            if pred["label"] == item["label"]:
                correct += 1

        accuracy = correct / len(valid)
        avg_confidence = float(np.mean([p["confidence"] for p in predictions])) if predictions else 0.0
        return {
            "accuracy": round(accuracy, 4),
            "avg_confidence": round(avg_confidence, 4),
            "samples": len(valid),
        }

    def evaluate_from_json(self, path: str | Path) -> dict:
        with open(path, encoding="utf-8") as handle:
            samples = json.load(handle)
        return self.evaluate_samples(samples)

    def save_model(self, path: str | Path) -> None:
        payload = {
            "pipeline": self.pipeline,
            "classes": self._classes,
            "task_name": self.task_name,
        }
        joblib.dump(payload, path)

    def load_model(self, path: str | Path) -> None:
        if os.path.exists(path):
            payload = joblib.load(path)
            self.pipeline = payload["pipeline"] if isinstance(payload, dict) else payload
            self._classes = payload.get("classes", []) if isinstance(payload, dict) else []
            self.task_name = payload.get("task_name", self.task_name) if isinstance(payload, dict) else self.task_name
            self.is_trained = True
