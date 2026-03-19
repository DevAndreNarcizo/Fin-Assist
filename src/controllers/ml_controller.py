from src.config.supabase_client import get_supabase_client
from src.ml.models.spending_predictor import SpendingPredictor
from src.ml.models.category_classifier import CategoryClassifier
from src.ml.models.anomaly_detector import AnomalyDetector
from src.utils.cache import app_cache, cached_operation
from src.utils.logger import get_controller_logger
import os
import json
from datetime import datetime

# Mapeamento de severidade por faixa de anomaly_score (0 = mais anômalo)
_SEVERITY_THRESHOLDS = [
    (0.3, 'high'),    # score < 0.3 → alta severidade
    (0.6, 'medium'),  # score < 0.6 → média
]
_DEFAULT_SEVERITY = 'low'


def _score_to_severity(score: float) -> str:
    for threshold, severity in _SEVERITY_THRESHOLDS:
        if score < threshold:
            return severity
    return _DEFAULT_SEVERITY


class MLController:
    """Controla as operações de Machine Learning do usuário."""

    def __init__(self, user_id: str):
        self.user_id = user_id
        self.supabase = get_supabase_client()
        self.logger = get_controller_logger()
        self.models_dir = os.path.join(os.path.dirname(__file__), '..', 'models')
        os.makedirs(self.models_dir, exist_ok=True)

        self.spending_predictor = SpendingPredictor()
        self.category_classifier = CategoryClassifier()
        self.anomaly_detector = AnomalyDetector()

        self._load_models()

    # ------------------------------------------------------------------
    # Persistência de modelos
    # ------------------------------------------------------------------

    def _model_path(self, name: str) -> str:
        return os.path.join(self.models_dir, f'{self.user_id}_{name}.pkl')

    def _load_models(self) -> None:
        """Carrega modelos previamente treinados do disco."""
        spending_path = self._model_path('spending')
        category_path = self._model_path('category')
        anomaly_path = self._model_path('anomaly')

        if os.path.exists(spending_path):
            self.spending_predictor.load_model(spending_path)
            self.logger.info(f"SpendingPredictor carregado para usuário {self.user_id}")

        if os.path.exists(category_path):
            self.category_classifier.load_model(category_path)
            self.logger.info(f"CategoryClassifier carregado para usuário {self.user_id}")

        if os.path.exists(anomaly_path):
            self.anomaly_detector.load_model(anomaly_path)
            self.logger.info(f"AnomalyDetector carregado para usuário {self.user_id}")

    # ------------------------------------------------------------------
    # Treinamento
    # ------------------------------------------------------------------

    def train_models(self) -> dict:
        """Treina todos os modelos com dados reais do Supabase.

        Cada modelo recebe apenas as transações relevantes ao seu propósito:
        - SpendingPredictor: apenas 'expense' (previsão de gastos)
        - CategoryClassifier: todas as transações (categorização genérica)
        - AnomalyDetector: 'expense' e 'investment' (detecção de saídas anômalas)

        Returns:
            Dict com resultados de cada modelo e possíveis erros.
        """
        try:
            response = self.supabase.table('transactions') \
                .select('*') \
                .eq('user_id', self.user_id) \
                .execute()
            all_transactions = response.data or []
        except Exception as exc:
            self.logger.error(f"Erro ao buscar transações para treino: {exc}")
            return {"error": f"Não foi possível buscar os dados: {exc}"}

        # Filtra por tipo para cada modelo
        expense_transactions = [t for t in all_transactions if t.get('type') == 'expense']
        outflow_transactions = [t for t in all_transactions if t.get('type') in ('expense', 'investment')]

        results: dict = {}

        # --- Spending Predictor (apenas despesas) ---
        min_spending = getattr(SpendingPredictor, 'MIN_SAMPLES', 30)
        if len(expense_transactions) < min_spending:
            results['spending'] = {
                "error": f"Dados insuficientes para previsão de gastos "
                         f"(mínimo {min_spending} despesas, atual: {len(expense_transactions)})"
            }
        else:
            res_spending = self.spending_predictor.train(expense_transactions)
            if 'error' not in res_spending:
                try:
                    self.spending_predictor.save_model(self._model_path('spending'))
                except Exception as exc:
                    self.logger.error(f"Erro ao salvar SpendingPredictor: {exc}")
            results['spending'] = res_spending

        # --- Category Classifier (todas as transações — categorização genérica) ---
        min_category = getattr(CategoryClassifier, 'MIN_SAMPLES', 20)
        if len(all_transactions) < min_category:
            results['category'] = {
                "error": f"Dados insuficientes para categorização automática "
                         f"(mínimo {min_category}, atual: {len(all_transactions)})"
            }
        else:
            res_category = self.category_classifier.train(all_transactions)
            if 'error' not in res_category:
                try:
                    self.category_classifier.save_model(self._model_path('category'))
                except Exception as exc:
                    self.logger.error(f"Erro ao salvar CategoryClassifier: {exc}")
            results['category'] = res_category

        # --- Anomaly Detector (despesas + investimentos — saídas de caixa) ---
        if len(outflow_transactions) < AnomalyDetector.MIN_SAMPLES:
            results['anomaly'] = {
                "error": f"Dados insuficientes para detecção de anomalias "
                         f"(mínimo {AnomalyDetector.MIN_SAMPLES}, atual: {len(outflow_transactions)})"
            }
        else:
            res_anomaly = self.anomaly_detector.train(outflow_transactions)
            if 'error' not in res_anomaly:
                try:
                    self.anomaly_detector.save_model(self._model_path('anomaly'))
                except Exception as exc:
                    self.logger.error(f"Erro ao salvar AnomalyDetector: {exc}")
            results['anomaly'] = res_anomaly

        self.logger.info(f"Treino concluído para {self.user_id}: {list(results.keys())}")
        return results

    # ------------------------------------------------------------------
    # Predições
    # ------------------------------------------------------------------

    @cached_operation("ml_prediction", ttl=1800)  # 30 minutos
    def predict_next_month_spending(self) -> dict:
        """Prevê gastos do próximo mês com cache de 30 min."""
        try:
            prediction = self.spending_predictor.predict_future(days=30)

            # Salva previsão no Supabase se a confiança for aceitável
            if prediction.get('confidence', 0) > 0.5:
                try:
                    self.supabase.table('ml_predictions').insert({
                        'user_id': self.user_id,
                        'prediction_type': 'spending_next_month',
                        'prediction_date': datetime.now().isoformat(),
                        'predicted_value': prediction['predicted_total'],
                        'confidence': prediction['confidence'],
                        'metadata': json.dumps(prediction)
                    }).execute()
                except Exception as exc:
                    self.logger.warning(f"Erro ao salvar previsão no Supabase: {exc}")

            return prediction

        except Exception as exc:
            self.logger.error(f"Erro na previsão ML: {exc}")
            return {'predicted_total': 0.0, 'confidence': 0.0}

    def suggest_category(self, description: str) -> dict:
        """Sugere categoria para uma transação pela descrição."""
        return self.category_classifier.predict(description)

    def detect_anomalies(self, transactions: list | None = None) -> list:
        """Detecta transações anômalas e persiste alertas no banco.

        Se `transactions` não for fornecido, busca do Supabase.
        Retorna lista de transações anômalas com score.
        """
        if transactions is None:
            try:
                response = self.supabase.table('transactions') \
                    .select('*') \
                    .eq('user_id', self.user_id) \
                    .execute()
                transactions = response.data or []
            except Exception as exc:
                self.logger.error(f"Erro ao buscar transações para anomalia: {exc}")
                return []

        anomalies = self.anomaly_detector.detect(transactions)

        # Persiste alertas na tabela anomaly_alerts
        self._persist_anomaly_alerts(anomalies)

        return anomalies

    def _persist_anomaly_alerts(self, anomalies: list) -> None:
        """Salva anomalias detectadas na tabela anomaly_alerts (sem duplicar)."""
        if not anomalies:
            return
        try:
            # Busca IDs de transações já alertadas para este usuário
            existing = self.supabase.table('anomaly_alerts') \
                .select('transaction_id') \
                .eq('user_id', self.user_id) \
                .execute()
            existing_ids = {r['transaction_id'] for r in (existing.data or [])}

            new_alerts = []
            for anomaly in anomalies:
                trans_id = anomaly.get('id')
                if not trans_id or trans_id in existing_ids:
                    continue
                score = anomaly.get('anomaly_score', 0.5)
                new_alerts.append({
                    'user_id': self.user_id,
                    'transaction_id': trans_id,
                    'anomaly_score': score,
                    'severity': _score_to_severity(score),
                    'description': f"Transação anômala: {anomaly.get('category', '')} "
                                   f"R$ {anomaly.get('amount', 0):.2f} em {anomaly.get('date', '')}",
                })

            if new_alerts:
                self.supabase.table('anomaly_alerts').insert(new_alerts).execute()
                self.logger.info(f"{len(new_alerts)} novos alertas de anomalia salvos")
        except Exception as exc:
            self.logger.warning(f"Erro ao persistir alertas de anomalia: {exc}")

    def check_single_transaction_anomaly(self, transaction: dict) -> dict:
        """Verifica se uma transação recém-adicionada é anômala.

        Se for anômala, persiste o alerta automaticamente.
        """
        result = self.anomaly_detector.detect_single(transaction)

        if result.get('is_anomaly') and transaction.get('id'):
            self._persist_anomaly_alerts([{
                'id': transaction['id'],
                'anomaly_score': result['anomaly_score'],
                'category': transaction.get('category', ''),
                'amount': transaction.get('amount', 0),
                'date': transaction.get('date', ''),
            }])

        return result
