from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.model_selection import cross_val_score
import joblib
import os
import re
import numpy as np

class CategoryClassifier:
    """Classifica transações automaticamente baseado na descrição"""
    
    def __init__(self):
        self.pipeline = Pipeline([
            ('tfidf', TfidfVectorizer(max_features=500, ngram_range=(1, 2))),
            ('classifier', MultinomialNB())
        ])
        self.is_trained = False
    
    def _clean_text(self, text):
        if not text: return ""
        text = str(text).lower()
        # Mantém letras, espaços e números (números são informativos para classificação)
        text = re.sub(r'[^a-z0-9\s]', ' ', text)
        # Normaliza espaços múltiplos
        text = re.sub(r'\s+', ' ', text)
        return text.strip()
    
    def train(self, transactions_data):
        """Treina modelo com validação cruzada"""
        descriptions = [self._clean_text(t.get('description', '')) for t in transactions_data]
        categories = [t.get('category', 'Outros') for t in transactions_data]
        
        # Filtra vazios
        valid_data = [(d, c) for d, c in zip(descriptions, categories) if d.strip()]
        if len(valid_data) < 20:
            return {"error": "Dados insuficientes para categorização (mínimo 20 descrições válidas)"}
            
        X, y = zip(*valid_data)
        
        # Treina modelo
        self.pipeline.fit(X, y)
        
        # Validação cruzada
        cv_scores = None
        try:
            n_splits = min(5, len(X) // 4)
            if n_splits >= 2:
                cv_scores = cross_val_score(self.pipeline, X, y, cv=n_splits)
                accuracy = float(np.mean(cv_scores))
            else:
                accuracy = 0.0
        except Exception:
            accuracy = 0.0

        self.is_trained = True
        return {
            "success": True,
            "samples": len(X),
            "accuracy": round(accuracy, 3),
            "cv_std": round(float(np.std(cv_scores)), 3) if cv_scores is not None else 0.0
        }
        
    def predict(self, description):
        if not self.is_trained:
            return {'category': 'Outros', 'confidence': 0.0}
            
        clean_desc = self._clean_text(description)
        category = self.pipeline.predict([clean_desc])[0]
        probs = self.pipeline.predict_proba([clean_desc])[0]
        confidence = float(max(probs))
        
        return {
            'category': category,
            'confidence': confidence
        }

    def save_model(self, path):
        joblib.dump(self.pipeline, path)
        
    def load_model(self, path):
        if os.path.exists(path):
            self.pipeline = joblib.load(path)
            self.is_trained = True
