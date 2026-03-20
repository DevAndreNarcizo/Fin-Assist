import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.model_selection import cross_val_score
from datetime import datetime, timedelta
import joblib
import os


class SpendingPredictor:
    """Prevê gastos futuros baseado em histórico usando Gradient Boosting."""

    MIN_SAMPLES = 30

    def __init__(self):
        self.model = GradientBoostingRegressor(
            n_estimators=200,
            max_depth=4,
            learning_rate=0.1,
            subsample=0.8,
            min_samples_split=5,
            min_samples_leaf=3,
            random_state=42,
        )
        self.is_trained = False
        self._category_map = {}
        self._train_stats = {}

    def _build_features(self, df):
        """Cria features ricas a partir das transações."""
        df = df.copy()
        if not pd.api.types.is_datetime64_any_dtype(df['date']):
            df['date'] = pd.to_datetime(df['date'], errors='coerce')

        df['amount'] = pd.to_numeric(df['amount'], errors='coerce').fillna(0)
        df = df.sort_values('date').reset_index(drop=True)

        # Features temporais
        df['month'] = df['date'].dt.month
        df['day_of_week'] = df['date'].dt.dayofweek
        df['day_of_month'] = df['date'].dt.day
        df['week_of_year'] = df['date'].dt.isocalendar().week.astype(int)
        df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)
        df['is_month_start'] = (df['day_of_month'] <= 5).astype(int)
        df['is_month_end'] = (df['day_of_month'] >= 25).astype(int)

        # Features cíclicas (mês e dia da semana como sin/cos)
        df['month_sin'] = np.sin(2 * np.pi * df['month'] / 12)
        df['month_cos'] = np.cos(2 * np.pi * df['month'] / 12)
        df['dow_sin'] = np.sin(2 * np.pi * df['day_of_week'] / 7)
        df['dow_cos'] = np.cos(2 * np.pi * df['day_of_week'] / 7)

        # Encoding de categoria
        if 'category' in df.columns:
            if not self._category_map:
                cats = df['category'].dropna().unique()
                self._category_map = {c: i for i, c in enumerate(cats)}
            df['category_enc'] = df['category'].map(self._category_map).fillna(-1).astype(int)
        else:
            df['category_enc'] = 0

        # Features de rolling (médias móveis por janela)
        df['amount_rolling_7'] = df['amount'].rolling(window=7, min_periods=1).mean()
        df['amount_rolling_14'] = df['amount'].rolling(window=14, min_periods=1).mean()
        df['amount_rolling_30'] = df['amount'].rolling(window=30, min_periods=1).mean()

        # Lag features
        df['amount_lag_1'] = df['amount'].shift(1).fillna(df['amount'].mean())
        df['amount_lag_7'] = df['amount'].shift(7).fillna(df['amount'].mean())

        # Estatísticas acumuladas
        df['amount_cumsum'] = df['amount'].cumsum()
        df['amount_expanding_mean'] = df['amount'].expanding().mean()

        feature_cols = [
            'month', 'day_of_week', 'day_of_month', 'week_of_year',
            'is_weekend', 'is_month_start', 'is_month_end',
            'month_sin', 'month_cos', 'dow_sin', 'dow_cos',
            'category_enc',
            'amount_rolling_7', 'amount_rolling_14', 'amount_rolling_30',
            'amount_lag_1', 'amount_lag_7',
            'amount_expanding_mean',
        ]

        return df, feature_cols

    def train(self, transactions_data):
        """Treina o modelo com validação cruzada robusta."""
        if isinstance(transactions_data, list):
            df = pd.DataFrame(transactions_data)
        else:
            df = transactions_data.copy()

        if len(df) < self.MIN_SAMPLES:
            return {"error": f"Dados insuficientes (mínimo {self.MIN_SAMPLES} transações)"}

        df, feature_cols = self._build_features(df)
        X = df[feature_cols].fillna(0)
        y = df['amount']

        # Salva estatísticas para uso na predição
        self._train_stats = {
            'mean_amount': float(y.mean()),
            'std_amount': float(y.std()) if len(y) > 1 else 0.0,
            'last_rolling_7': float(df['amount_rolling_7'].iloc[-1]),
            'last_rolling_14': float(df['amount_rolling_14'].iloc[-1]),
            'last_rolling_30': float(df['amount_rolling_30'].iloc[-1]),
            'last_amount': float(df['amount'].iloc[-1]),
            'expanding_mean': float(df['amount_expanding_mean'].iloc[-1]),
        }

        self.model.fit(X, y)

        # Validação cruzada
        n_splits = min(5, len(X) // 10)
        if n_splits >= 2:
            cv_scores = cross_val_score(self.model, X, y, cv=n_splits, scoring='r2')
            accuracy = float(np.mean(np.clip(cv_scores, 0, 1)))
        else:
            accuracy = float(self.model.score(X, y))

        self.is_trained = True

        return {
            'accuracy': round(accuracy, 4),
            'train_samples': len(X),
        }

    def predict_future(self, category=None, days=30):
        """Prevê gastos para os próximos N dias."""
        if not self.is_trained:
            return {'predicted_total': 0.0, 'confidence': 0.0}

        start_date = datetime.now()
        future_dates = [start_date + timedelta(days=i) for i in range(days)]

        future_df = pd.DataFrame({'date': future_dates})
        future_df['month'] = future_df['date'].dt.month
        future_df['day_of_week'] = future_df['date'].dt.dayofweek
        future_df['day_of_month'] = future_df['date'].dt.day
        future_df['week_of_year'] = future_df['date'].dt.isocalendar().week.astype(int)
        future_df['is_weekend'] = (future_df['day_of_week'] >= 5).astype(int)
        future_df['is_month_start'] = (future_df['day_of_month'] <= 5).astype(int)
        future_df['is_month_end'] = (future_df['day_of_month'] >= 25).astype(int)
        future_df['month_sin'] = np.sin(2 * np.pi * future_df['month'] / 12)
        future_df['month_cos'] = np.cos(2 * np.pi * future_df['month'] / 12)
        future_df['dow_sin'] = np.sin(2 * np.pi * future_df['day_of_week'] / 7)
        future_df['dow_cos'] = np.cos(2 * np.pi * future_df['day_of_week'] / 7)
        future_df['category_enc'] = 0

        # Usa últimas estatísticas conhecidas para features de rolling/lag
        stats = self._train_stats
        future_df['amount_rolling_7'] = stats.get('last_rolling_7', 0)
        future_df['amount_rolling_14'] = stats.get('last_rolling_14', 0)
        future_df['amount_rolling_30'] = stats.get('last_rolling_30', 0)
        future_df['amount_lag_1'] = stats.get('last_amount', 0)
        future_df['amount_lag_7'] = stats.get('last_amount', 0)
        future_df['amount_expanding_mean'] = stats.get('expanding_mean', 0)

        feature_cols = [
            'month', 'day_of_week', 'day_of_month', 'week_of_year',
            'is_weekend', 'is_month_start', 'is_month_end',
            'month_sin', 'month_cos', 'dow_sin', 'dow_cos',
            'category_enc',
            'amount_rolling_7', 'amount_rolling_14', 'amount_rolling_30',
            'amount_lag_1', 'amount_lag_7',
            'amount_expanding_mean',
        ]

        X_future = future_df[feature_cols].fillna(0)
        predictions = self.model.predict(X_future)
        total_predicted = float(np.sum(np.maximum(predictions, 0)))

        # Confiança baseada em staged predictions do GBR
        # Usa a variância entre as estimativas dos estágios
        staged_preds = np.array(list(self.model.staged_predict(X_future.values)))
        if len(staged_preds) > 10:
            # Compara últimas 20% das iterações — se convergiram, alta confiança
            last_quarter = staged_preds[int(len(staged_preds) * 0.8):]
            totals_per_stage = last_quarter.sum(axis=1)
            mean_total = float(np.mean(totals_per_stage))
            std_total = float(np.std(totals_per_stage))
            if mean_total > 0:
                cv = std_total / abs(mean_total)
                confidence = float(max(0.0, min(1.0, 1.0 - cv * 5)))
            else:
                confidence = 0.5
        else:
            confidence = 0.5

        return {
            'predicted_total': round(total_predicted, 2),
            'confidence': round(confidence, 4),
        }

    def save_model(self, path):
        payload = {
            'model': self.model,
            'category_map': self._category_map,
            'train_stats': self._train_stats,
        }
        joblib.dump(payload, path)

    def load_model(self, path):
        if os.path.exists(path):
            payload = joblib.load(path)
            if isinstance(payload, dict) and 'model' in payload:
                self.model = payload['model']
                self._category_map = payload.get('category_map', {})
                self._train_stats = payload.get('train_stats', {})
            else:
                self.model = payload
            self.is_trained = True
