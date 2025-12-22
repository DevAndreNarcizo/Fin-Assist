from src.config.supabase_client import get_supabase_client
from src.ml.models.spending_predictor import SpendingPredictor
from src.ml.models.category_classifier import CategoryClassifier
from src.utils.cache import app_cache, cached_operation
from src.utils.logger import get_controller_logger
import joblib
import os
import json
from datetime import datetime

class MLController:
    """Controla as operações de Machine Learning"""
    
    def __init__(self, user_id):
        self.user_id = user_id
        self.supabase = get_supabase_client()
        self.logger = get_controller_logger()
        self.models_dir = os.path.join(os.path.dirname(__file__), '..', 'models')
        os.makedirs(self.models_dir, exist_ok=True)
        
        self.spending_predictor = SpendingPredictor()
        self.category_classifier = CategoryClassifier()
        
        # Carrega modelos existentes
        self._load_models()
        
    def _load_models(self):
        spending_path = os.path.join(self.models_dir, f'{self.user_id}_spending.pkl')
        category_path = os.path.join(self.models_dir, f'{self.user_id}_category.pkl')
        
        if os.path.exists(spending_path):
            self.spending_predictor.load_model(spending_path)
            
        if os.path.exists(category_path):
            self.category_classifier.load_model(category_path)
            
    def train_models(self):
        """Treina todos os modelos com dados do usuário (obtidos do Supabase)"""
        # Busca transações do usuário
        response = self.supabase.table('transactions').select('*').eq('user_id', self.user_id).execute()
        transactions = response.data
        
        results = {}
        
        # Treina Spending Predictor
        res_spending = self.spending_predictor.train(transactions)
        if 'error' not in res_spending:
            path = os.path.join(self.models_dir, f'{self.user_id}_spending.pkl')
            self.spending_predictor.save_model(path)
        results['spending'] = res_spending
        
        # Treina Category Classifier
        res_category = self.category_classifier.train(transactions)
        if 'error' not in res_category:
            path = os.path.join(self.models_dir, f'{self.user_id}_category.pkl')
            self.category_classifier.save_model(path)
        results['category'] = res_category
        
        # Salva log de treinamento no Supabase (se tabela existir)
        # self.supabase.table('ml_models').insert({...})
        
        return results
    
    @cached_operation("ml_prediction", ttl=1800)  # 30 minutos
    def predict_next_month_spending(self):
        """Prevê gastos com cache otimizado"""
        try:
            prediction = self.spending_predictor.predict_future(days=30)
            
            # Salva previsão no histórico se confiança alta
            if prediction.get('confidence', 0) > 0.7:
                try:
                    self.supabase.table('ml_predictions').insert({
                        'user_id': self.user_id,
                        'prediction_type': 'spending_next_month',
                        'prediction_date': datetime.now().isoformat(),
                        'predicted_value': prediction['predicted_total'],
                        'confidence': prediction['confidence'],
                        'metadata': json.dumps(prediction)
                    }).execute()
                except Exception as e:
                    self.logger.warning(f"Erro ao salvar previsão: {e}")
                    
            return prediction
            
        except Exception as e:
            self.logger.error(f"Erro na previsão ML: {e}")
            return {'predicted_total': 0.0, 'confidence': 0.0}

    def suggest_category(self, description):
        """Sugere categoria baseada na descrição"""
        return self.category_classifier.predict(description)
