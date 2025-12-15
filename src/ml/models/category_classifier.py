from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
import joblib
import os
import re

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
        text = re.sub(r'[^a-z\s]', '', text) # Mantém apenas letras
        return text
    
    def train(self, transactions_data):
        descriptions = [self._clean_text(t.get('description', '')) for t in transactions_data]
        categories = [t.get('category', 'Outros') for t in transactions_data]
        
        # Filtra vazios
        valid_data = [(d, c) for d, c in zip(descriptions, categories) if d.strip()]
        if len(valid_data) < 10:
            return {"error": "Dados insuficientes para categorização (mínimo 10 descrições válidas)"}
            
        X, y = zip(*valid_data)
        
        self.pipeline.fit(X, y)
        self.is_trained = True
        return {"success": True, "samples": len(X)}
        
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
