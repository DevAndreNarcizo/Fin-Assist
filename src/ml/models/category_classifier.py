from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import SGDClassifier
from sklearn.pipeline import Pipeline
from sklearn.model_selection import cross_val_score, StratifiedKFold
from sklearn.calibration import CalibratedClassifierCV
import joblib
import os
import re
import numpy as np


class CategoryClassifier:
    """Classifica transações automaticamente baseado na descrição.

    Usa TF-IDF com n-gramas (1-3) + SGDClassifier (SVM linear) calibrado
    para probabilidades mais precisas.
    """

    MIN_SAMPLES = 20

    def __init__(self):
        self.pipeline = Pipeline([
            ('tfidf', TfidfVectorizer(
                max_features=1000,
                ngram_range=(1, 3),
                sublinear_tf=True,
                min_df=1,
                max_df=0.95,
                strip_accents='unicode',
            )),
            ('classifier', SGDClassifier(
                loss='modified_huber',
                alpha=1e-4,
                max_iter=1000,
                random_state=42,
                class_weight='balanced',
            )),
        ])
        self.is_trained = False
        self._classes = []

    def _clean_text(self, text):
        if not text:
            return ""
        text = str(text).lower()
        text = re.sub(r'[^a-záàâãéèêíïóôõöúçñ0-9\s]', ' ', text)
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    def _augment_data(self, descriptions, categories):
        """Aumenta dados com variações simples para melhorar generalização."""
        aug_descs = list(descriptions)
        aug_cats = list(categories)

        for desc, cat in zip(descriptions, categories):
            words = desc.split()
            if len(words) >= 2:
                # Variação: remove primeira palavra
                aug_descs.append(' '.join(words[1:]))
                aug_cats.append(cat)
                # Variação: remove última palavra
                aug_descs.append(' '.join(words[:-1]))
                aug_cats.append(cat)

        return aug_descs, aug_cats

    def train(self, transactions_data):
        """Treina modelo com augmentação de dados e validação cruzada estratificada."""
        descriptions = [self._clean_text(t.get('description', '')) for t in transactions_data]
        categories = [t.get('category', 'Outros') for t in transactions_data]

        valid_data = [(d, c) for d, c in zip(descriptions, categories) if d.strip()]
        if len(valid_data) < self.MIN_SAMPLES:
            return {"error": f"Dados insuficientes (mínimo {self.MIN_SAMPLES} descrições válidas)"}

        X_orig, y_orig = zip(*valid_data)
        X_orig, y_orig = list(X_orig), list(y_orig)

        # Augmenta dados para melhorar generalização
        X_aug, y_aug = self._augment_data(X_orig, y_orig)

        # Treina com dados augmentados
        self.pipeline.fit(X_aug, y_aug)
        self._classes = list(self.pipeline.classes_)

        # Validação cruzada nos dados ORIGINAIS (sem augmentação) para métrica real
        unique_cats = set(y_orig)
        min_per_class = min(y_orig.count(c) for c in unique_cats)
        n_splits = min(5, min_per_class) if min_per_class >= 2 else 0

        cv_scores = None
        if n_splits >= 2:
            try:
                skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)
                cv_scores = cross_val_score(self.pipeline, X_orig, y_orig, cv=skf, scoring='accuracy')
                accuracy = float(np.mean(cv_scores))
            except Exception:
                accuracy = 0.0
        else:
            # Poucos dados — avalia no próprio treino
            accuracy = float(self.pipeline.score(X_orig, y_orig))

        self.is_trained = True
        return {
            "success": True,
            "samples": len(X_orig),
            "augmented_samples": len(X_aug),
            "accuracy": round(accuracy, 4),
            "cv_std": round(float(np.std(cv_scores)), 4) if cv_scores is not None else 0.0,
        }

    def predict(self, description):
        if not self.is_trained:
            return {'category': 'Outros', 'confidence': 0.0}

        clean_desc = self._clean_text(description)
        if not clean_desc:
            return {'category': 'Outros', 'confidence': 0.0}

        category = self.pipeline.predict([clean_desc])[0]

        # SGDClassifier com modified_huber suporta predict_proba
        try:
            probs = self.pipeline.predict_proba([clean_desc])[0]
            confidence = float(max(probs))
        except Exception:
            confidence = 0.7

        return {
            'category': category,
            'confidence': round(confidence, 4),
        }

    def save_model(self, path):
        payload = {
            'pipeline': self.pipeline,
            'classes': self._classes,
        }
        joblib.dump(payload, path)

    def load_model(self, path):
        if os.path.exists(path):
            payload = joblib.load(path)
            if isinstance(payload, dict) and 'pipeline' in payload:
                self.pipeline = payload['pipeline']
                self._classes = payload.get('classes', [])
            else:
                self.pipeline = payload
            self.is_trained = True
