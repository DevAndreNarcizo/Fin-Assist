import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from datetime import datetime, timedelta
import joblib
import os

class SpendingPredictor:
    """Prevê gastos futuros baseado em histórico usando Random Forest"""
    
    def __init__(self):
        self.model = RandomForestRegressor(
            n_estimators=100,
            max_depth=10,
            random_state=42
        )
        self.is_trained = False
    
    def prepare_features(self, transactions_df):
        """Cria features para o modelo a partir do DataFrame de transações"""
        if transactions_df.empty:
            return pd.DataFrame()
            
        df = transactions_df.copy()
        
        # Garante converter datas, tratando string ou datetime
        if not pd.api.types.is_datetime64_any_dtype(df['date']):
            df['date'] = pd.to_datetime(df['date'])
            
        df['year_month'] = df['date'].dt.to_period('M')
        
        # Features temporais básicas
        df['day_of_week'] = df['date'].dt.dayofweek
        df['day_of_month'] = df['date'].dt.day
        df['month'] = df['date'].dt.month
        
        # Agrupa dados diários para criar histórico
        daily_stats = df.groupby(['date', 'category']).agg({
            'amount': 'sum'
        }).reset_index()
        
        # Adiciona lags (gastos anteriores) - simplificado para demo
        # Em produção, usar janelas deslizantes mais complexas
        daily_stats['month'] = daily_stats['date'].dt.month
        daily_stats['day_of_week'] = daily_stats['date'].dt.dayofweek
        
        return daily_stats
    
    def train(self, transactions_data):
        """Treina o modelo com lista de dicionários ou DataFrame"""
        if isinstance(transactions_data, list):
            df = pd.DataFrame(transactions_data)
        else:
            df = transactions_data
            
        if len(df) < 30:
            return {"error": "Dados insuficientes (mínimo 30 transações)"}
        
        # Prepara dados (simplificado: prevê valor baseado em dia e mes)
        # Target: amount
        features_df = self.prepare_features(df)
        
        X = features_df[['month', 'day_of_week']]
        y = features_df['amount']
        
        # Split treino/teste
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        self.model.fit(X_train, y_train)
        
        score = self.model.score(X_test, y_test)
        self.is_trained = True
        
        return {
            'accuracy': score,
            'train_samples': len(X_train)
        }
    
    def predict_future(self, category=None, days=30):
        """Prevê gastos para os próximos N dias"""
        if not self.is_trained:
             # Retorna previsão dummy se não treinado para não quebrar UI
            return {'predicted_total': 0.0, 'confidence': 0.0}
            
        # Cria datas futuras
        start_date = datetime.now()
        future_dates = [start_date + timedelta(days=i) for i in range(days)]
        
        future_df = pd.DataFrame({
            'date': future_dates
        })
        future_df['month'] = future_df['date'].dt.month
        future_df['day_of_week'] = future_df['date'].dt.dayofweek
        
        X_future = future_df[['month', 'day_of_week']]
        
        # Previsão
        predictions = self.model.predict(X_future)
        total_predicted = float(np.sum(predictions))

        # Confiança real baseada na variância das árvores do Random Forest
        # Cada árvore faz uma predição independente; baixa variância = alta confiança
        # Usa .values para evitar warning de feature names no sklearn
        X_future_arr = X_future.values if hasattr(X_future, 'values') else X_future
        tree_predictions = np.array([tree.predict(X_future_arr) for tree in self.model.estimators_])
        tree_totals = tree_predictions.sum(axis=1)  # total previsto por cada árvore
        std_dev = float(np.std(tree_totals))
        mean_total = float(np.mean(tree_totals))

        # Coeficiente de variação normalizado -> confiança entre 0 e 1
        if mean_total > 0:
            cv = std_dev / mean_total  # coeficiente de variação
            confidence = float(max(0.0, min(1.0, 1.0 - cv)))
        else:
            confidence = 0.0

        return {
            'predicted_total': round(total_predicted, 2),
            'confidence': round(confidence, 4)
        }

    def save_model(self, path):
        joblib.dump(self.model, path)
        
    def load_model(self, path):
        if os.path.exists(path):
            self.model = joblib.load(path)
            self.is_trained = True
