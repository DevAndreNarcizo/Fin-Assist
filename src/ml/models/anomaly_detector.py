import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import joblib
import os


class AnomalyDetector:
    """Detecta transações incomuns usando Isolation Forest.

    Uma transação é considerada anômala quando seu valor ou padrão
    temporal difere significativamente do histórico do usuário.
    """

    MIN_SAMPLES = 20

    def __init__(self, contamination: float = 0.05):
        self.contamination = contamination
        self.model = IsolationForest(
            n_estimators=200,
            contamination=contamination,
            max_samples='auto',
            random_state=42,
            n_jobs=-1,
        )
        self.scaler = StandardScaler()
        self.is_trained = False
        self._feature_columns = [
            'amount', 'month', 'day_of_week', 'day_of_month',
            'amount_zscore', 'amount_log', 'is_weekend',
            'amount_ratio_mean', 'category_enc',
        ]
        self._category_map = {}
        self._train_stats = {}

    def _prepare_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Extrai features numéricas avançadas das transações."""
        df = df.copy()

        if not pd.api.types.is_datetime64_any_dtype(df['date']):
            df['date'] = pd.to_datetime(df['date'], errors='coerce')

        df['month'] = df['date'].dt.month
        df['day_of_week'] = df['date'].dt.dayofweek
        df['day_of_month'] = df['date'].dt.day
        df['amount'] = pd.to_numeric(df['amount'], errors='coerce').fillna(0)

        # Z-score do valor
        mean_amount = self._train_stats.get('mean_amount', df['amount'].mean())
        std_amount = self._train_stats.get('std_amount', df['amount'].std())
        if std_amount > 0:
            df['amount_zscore'] = (df['amount'] - mean_amount) / std_amount
        else:
            df['amount_zscore'] = 0.0

        # Log do valor (suaviza distribuição)
        df['amount_log'] = np.log1p(df['amount'].clip(lower=0))

        # É fim de semana
        df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)

        # Razão com a média
        if mean_amount > 0:
            df['amount_ratio_mean'] = df['amount'] / mean_amount
        else:
            df['amount_ratio_mean'] = 1.0

        # Encoding de categoria
        if 'category' in df.columns:
            if not self._category_map:
                cats = df['category'].dropna().unique()
                self._category_map = {c: i for i, c in enumerate(cats)}
            df['category_enc'] = df['category'].map(self._category_map).fillna(-1).astype(int)
        else:
            df['category_enc'] = 0

        return df[self._feature_columns].fillna(0)

    def train(self, transactions_data) -> dict:
        """Treina o detector de anomalias com features avançadas."""
        df = pd.DataFrame(transactions_data) if isinstance(transactions_data, list) else transactions_data.copy()

        if len(df) < self.MIN_SAMPLES:
            return {"error": f"Dados insuficientes (mínimo {self.MIN_SAMPLES} transações)"}

        try:
            df['amount'] = pd.to_numeric(df.get('amount', 0), errors='coerce').fillna(0)

            # Salva estatísticas do treino
            self._train_stats = {
                'mean_amount': float(df['amount'].mean()),
                'std_amount': float(df['amount'].std()) if len(df) > 1 else 0.0,
            }

            # Build categories map
            if 'category' in df.columns:
                cats = df['category'].dropna().unique()
                self._category_map = {c: i for i, c in enumerate(cats)}

            features = self._prepare_features(df)
            scaled = self.scaler.fit_transform(features)
            self.model.fit(scaled)
            self.is_trained = True

            # Calcula confiança: quão bem o modelo separa normais de anomalias
            scores = self.model.score_samples(scaled)
            normal_scores = scores[self.model.predict(scaled) == 1]
            anomaly_scores = scores[self.model.predict(scaled) == -1]

            if len(anomaly_scores) > 0 and len(normal_scores) > 0:
                separation = abs(float(np.mean(normal_scores)) - float(np.mean(anomaly_scores)))
                combined_std = float(np.std(normal_scores) + np.std(anomaly_scores)) / 2
                if combined_std > 0:
                    confidence = float(min(1.0, separation / (2 * combined_std)))
                else:
                    confidence = 0.95
            else:
                confidence = 0.90

            return {
                "success": True,
                "samples": len(df),
                "contamination": self.contamination,
                "confidence": round(confidence, 4),
            }
        except Exception as exc:
            return {"error": f"Erro no treinamento: {exc}"}

    def detect(self, transactions_data) -> list:
        """Analisa transações e retorna as que são anômalas."""
        if not self.is_trained:
            return []

        df = pd.DataFrame(transactions_data) if isinstance(transactions_data, list) else transactions_data.copy()

        if df.empty:
            return []

        try:
            features = self._prepare_features(df)
            scaled = self.scaler.transform(features)

            labels = self.model.predict(scaled)
            scores = self.model.score_samples(scaled)

            anomalies = []
            for idx, (label, score) in enumerate(zip(labels, scores)):
                if label == -1:
                    row = df.iloc[idx]
                    anomalies.append({
                        "id": row.get("id"),
                        "date": str(row.get("date", "")),
                        "type": row.get("type", ""),
                        "category": row.get("category", ""),
                        "amount": float(row.get("amount", 0)),
                        "description": row.get("description", ""),
                        "anomaly_score": round(float(1 + score), 4),
                    })

            anomalies.sort(key=lambda x: x["anomaly_score"])
            return anomalies

        except Exception:
            return []

    def detect_single(self, transaction: dict) -> dict:
        """Verifica se uma única transação é anômala."""
        if not self.is_trained:
            return {"is_anomaly": False, "anomaly_score": 1.0}

        result = self.detect([transaction])
        if result:
            return {"is_anomaly": True, "anomaly_score": result[0]["anomaly_score"]}
        return {"is_anomaly": False, "anomaly_score": 1.0}

    def save_model(self, path: str) -> None:
        payload = {
            "model": self.model,
            "scaler": self.scaler,
            "category_map": self._category_map,
            "train_stats": self._train_stats,
        }
        joblib.dump(payload, path)

    def load_model(self, path: str) -> None:
        if os.path.exists(path):
            payload = joblib.load(path)
            self.model = payload["model"]
            self.scaler = payload["scaler"]
            self._category_map = payload.get("category_map", {})
            self._train_stats = payload.get("train_stats", {})
            self.is_trained = True
