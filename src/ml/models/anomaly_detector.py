import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import joblib
import os
from datetime import datetime


class AnomalyDetector:
    """Detecta transações incomuns usando Isolation Forest.

    Uma transação é considerada anômala quando seu valor ou padrão
    temporal difere significativamente do histórico do usuário.
    """

    # Mínimo de transações para treinar
    MIN_SAMPLES = 20

    def __init__(self, contamination: float = 0.05):
        """
        Args:
            contamination: Proporção esperada de anomalias (0.0 a 0.5).
                           5% é um valor conservador para finanças pessoais.
        """
        self.contamination = contamination
        self.model = IsolationForest(
            n_estimators=100,
            contamination=contamination,
            random_state=42,
            n_jobs=-1,
        )
        self.scaler = StandardScaler()
        self.is_trained = False
        self._feature_columns = ['amount', 'month', 'day_of_week', 'day_of_month']

    # ------------------------------------------------------------------
    # Preparação de features
    # ------------------------------------------------------------------

    def _prepare_features(self, transactions_df: pd.DataFrame) -> pd.DataFrame:
        """Extrai features numéricas das transações."""
        df = transactions_df.copy()

        if not pd.api.types.is_datetime64_any_dtype(df['date']):
            df['date'] = pd.to_datetime(df['date'], errors='coerce')

        df['month'] = df['date'].dt.month
        df['day_of_week'] = df['date'].dt.dayofweek
        df['day_of_month'] = df['date'].dt.day
        df['amount'] = pd.to_numeric(df['amount'], errors='coerce').fillna(0)

        return df[self._feature_columns].fillna(0)

    # ------------------------------------------------------------------
    # Treinamento
    # ------------------------------------------------------------------

    def train(self, transactions_data: list | pd.DataFrame) -> dict:
        """Treina o detector de anomalias.

        Args:
            transactions_data: Lista de dicts ou DataFrame com colunas
                               'amount' e 'date'.

        Returns:
            Dict com resultado do treinamento ou chave 'error'.
        """
        df = pd.DataFrame(transactions_data) if isinstance(transactions_data, list) else transactions_data.copy()

        if len(df) < self.MIN_SAMPLES:
            return {"error": f"Dados insuficientes (mínimo {self.MIN_SAMPLES} transações)"}

        try:
            features = self._prepare_features(df)
            scaled = self.scaler.fit_transform(features)
            self.model.fit(scaled)
            self.is_trained = True

            return {
                "success": True,
                "samples": len(df),
                "contamination": self.contamination,
            }
        except Exception as exc:
            return {"error": f"Erro no treinamento: {exc}"}

    # ------------------------------------------------------------------
    # Detecção
    # ------------------------------------------------------------------

    def detect(self, transactions_data: list | pd.DataFrame) -> list[dict]:
        """Analisa transações e retorna as que são anômalas.

        Returns:
            Lista de dicts com as transações anômalas e seus scores.
            Retorna lista vazia se o modelo não estiver treinado.
        """
        if not self.is_trained:
            return []

        df = pd.DataFrame(transactions_data) if isinstance(transactions_data, list) else transactions_data.copy()

        if df.empty:
            return []

        try:
            features = self._prepare_features(df)
            scaled = self.scaler.transform(features)

            # predict retorna -1 para anomalias e 1 para normais
            labels = self.model.predict(scaled)
            # score_samples: quanto menor (mais negativo), mais anômalo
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
                        # Score normalizado para 0-1 (0 = mais anômalo)
                        "anomaly_score": round(float(1 + score), 4),
                    })

            # Ordena do mais anômalo para o menos
            anomalies.sort(key=lambda x: x["anomaly_score"])
            return anomalies

        except Exception:
            return []

    def detect_single(self, transaction: dict) -> dict:
        """Verifica se uma única transação é anômala.

        Returns:
            Dict com 'is_anomaly' (bool) e 'anomaly_score' (float 0-1).
        """
        if not self.is_trained:
            return {"is_anomaly": False, "anomaly_score": 1.0}

        result = self.detect([transaction])
        if result:
            return {"is_anomaly": True, "anomaly_score": result[0]["anomaly_score"]}
        return {"is_anomaly": False, "anomaly_score": 1.0}

    # ------------------------------------------------------------------
    # Persistência
    # ------------------------------------------------------------------

    def save_model(self, path: str) -> None:
        payload = {"model": self.model, "scaler": self.scaler}
        joblib.dump(payload, path)

    def load_model(self, path: str) -> None:
        if os.path.exists(path):
            payload = joblib.load(path)
            self.model = payload["model"]
            self.scaler = payload["scaler"]
            self.is_trained = True
