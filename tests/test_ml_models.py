"""
Testes unitários para os modelos de Machine Learning do Fin-Assist.

Cobre:
- SpendingPredictor: treinamento, predição, confiança real, min de dados
- CategoryClassifier: treinamento, predição, limpeza de texto, min de dados
- AnomalyDetector: treinamento, detecção, single-check, min de dados
- Persistência: save/load de modelos
"""
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta

# Adiciona raiz do projeto ao path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.ml.models.spending_predictor import SpendingPredictor
from src.ml.models.category_classifier import CategoryClassifier
from src.ml.models.anomaly_detector import AnomalyDetector


# ---------------------------------------------------------------------------
# Helpers de geração de dados
# ---------------------------------------------------------------------------

def _make_transactions(n: int, include_descriptions: bool = True) -> list:
    """Gera n transações sintéticas."""
    categories = ['Alimentação', 'Transporte', 'Moradia', 'Saúde', 'Lazer']
    transactions = []
    for i in range(n):
        date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
        cat = categories[i % len(categories)]
        t = {
            'id': f'trans-{i}',
            'type': 'expense' if i % 3 != 0 else 'income',
            'category': cat,
            'amount': float(50 + (i % 10) * 20),
            'date': date,
        }
        if include_descriptions:
            t['description'] = f'Compra em {cat.lower()} número {i}'
        else:
            t['description'] = ''
        transactions.append(t)
    return transactions


def _make_anomalous_transaction(amount: float = 50000.0) -> dict:
    """Gera uma transação claramente anômala (valor muito alto)."""
    return {
        'id': 'anomaly-1',
        'type': 'expense',
        'category': 'Outros',
        'amount': amount,
        'date': datetime.now().strftime('%Y-%m-%d'),
        'description': 'Transação suspeita',
    }


# ===========================================================================
# SpendingPredictor
# ===========================================================================

class TestSpendingPredictor(unittest.TestCase):

    def setUp(self):
        self.predictor = SpendingPredictor()
        self.transactions = _make_transactions(50)

    def test_train_returns_accuracy(self):
        result = self.predictor.train(self.transactions)
        self.assertNotIn('error', result, f"Treino falhou: {result}")
        self.assertIn('accuracy', result)
        self.assertIn('train_samples', result)

    def test_insufficient_data_returns_error(self):
        result = self.predictor.train(_make_transactions(10))
        self.assertIn('error', result)

    def test_predict_before_training(self):
        pred = self.predictor.predict_future(days=30)
        self.assertEqual(pred['predicted_total'], 0.0)
        self.assertEqual(pred['confidence'], 0.0)

    def test_predict_after_training(self):
        self.predictor.train(self.transactions)
        pred = self.predictor.predict_future(days=30)
        self.assertGreaterEqual(pred['predicted_total'], 0.0)
        self.assertGreaterEqual(pred['confidence'], 0.0)
        self.assertLessEqual(pred['confidence'], 1.0)

    def test_confidence_is_real_not_mocked(self):
        """Garante que a confiança não é mais o valor mockado 0.85."""
        self.predictor.train(self.transactions)
        pred = self.predictor.predict_future(days=30)
        # O valor mockado era exatamente 0.85; o real raramente será exatamente esse valor
        self.assertIsInstance(pred['confidence'], float)
        self.assertNotEqual(pred['confidence'], 0.85,
                            "Confiança ainda parece ser o valor mockado!")

    def test_save_and_load(self):
        self.predictor.train(self.transactions)
        with tempfile.NamedTemporaryFile(suffix='.pkl', delete=False) as f:
            path = f.name
        try:
            self.predictor.save_model(path)
            new_predictor = SpendingPredictor()
            new_predictor.load_model(path)
            self.assertTrue(new_predictor.is_trained)
            pred = new_predictor.predict_future(days=30)
            self.assertGreaterEqual(pred['predicted_total'], 0.0)
        finally:
            os.unlink(path)


# ===========================================================================
# CategoryClassifier
# ===========================================================================

class TestCategoryClassifier(unittest.TestCase):

    def setUp(self):
        self.classifier = CategoryClassifier()
        self.transactions = _make_transactions(60)

    def test_train_returns_accuracy(self):
        result = self.classifier.train(self.transactions)
        self.assertNotIn('error', result, f"Treino falhou: {result}")
        self.assertIn('accuracy', result)
        self.assertIn('samples', result)

    def test_insufficient_data_returns_error(self):
        result = self.classifier.train(_make_transactions(5))
        self.assertIn('error', result)

    def test_predict_before_training(self):
        result = self.classifier.predict("compra mercado")
        self.assertEqual(result['category'], 'Outros')
        self.assertEqual(result['confidence'], 0.0)

    def test_predict_after_training(self):
        self.classifier.train(self.transactions)
        result = self.classifier.predict("Almoço no restaurante")
        self.assertIn('category', result)
        self.assertIn('confidence', result)
        self.assertGreaterEqual(result['confidence'], 0.0)
        self.assertLessEqual(result['confidence'], 1.0)

    def test_clean_text_preserves_numbers(self):
        """Garante que números não são removidos da limpeza de texto."""
        cleaned = self.classifier._clean_text("Compra 500 reais no mercado 123")
        self.assertIn('500', cleaned, "Números devem ser preservados na limpeza de texto")
        self.assertIn('123', cleaned)

    def test_clean_text_removes_special_chars(self):
        cleaned = self.classifier._clean_text("Compra! @mercado# (supermercado)")
        self.assertNotIn('!', cleaned)
        self.assertNotIn('@', cleaned)
        self.assertNotIn('#', cleaned)

    def test_cv_scores_bug_with_small_valid_data(self):
        """Garante que não há NameError em cv_scores com poucos dados."""
        # 20 transações com descrições válidas – deve treinar sem exceção
        transactions = _make_transactions(20)
        result = self.classifier.train(transactions)
        # Pode retornar error se dados insuficientes, mas não deve lançar exceção
        self.assertIsInstance(result, dict)

    def test_save_and_load(self):
        self.classifier.train(self.transactions)
        with tempfile.NamedTemporaryFile(suffix='.pkl', delete=False) as f:
            path = f.name
        try:
            self.classifier.save_model(path)
            new_clf = CategoryClassifier()
            new_clf.load_model(path)
            self.assertTrue(new_clf.is_trained)
            result = new_clf.predict("conta de luz")
            self.assertIn('category', result)
        finally:
            os.unlink(path)


# ===========================================================================
# AnomalyDetector
# ===========================================================================

class TestAnomalyDetector(unittest.TestCase):

    def setUp(self):
        self.detector = AnomalyDetector(contamination=0.1)
        self.transactions = _make_transactions(50)

    def test_train_returns_success(self):
        result = self.detector.train(self.transactions)
        self.assertNotIn('error', result, f"Treino falhou: {result}")
        self.assertIn('success', result)
        self.assertTrue(self.detector.is_trained)

    def test_insufficient_data_returns_error(self):
        result = self.detector.train(_make_transactions(5))
        self.assertIn('error', result)

    def test_detect_before_training(self):
        result = self.detector.detect(self.transactions)
        self.assertEqual(result, [])

    def test_detect_after_training_returns_list(self):
        self.detector.train(self.transactions)
        result = self.detector.detect(self.transactions)
        self.assertIsInstance(result, list)

    def test_detect_anomalous_transaction(self):
        """Uma transação com valor extremamente alto deve ser detectada."""
        # Dados de treino com variância real (sem variância zero, StandardScaler funciona)
        import random
        rng = random.Random(42)
        normal_data = [
            {'id': f'n-{i}', 'type': 'expense', 'category': 'Alimentação',
             'amount': float(rng.randint(80, 200)),
             'date': (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d'),
             'description': 'Compra normal'}
            for i in range(80)
        ]
        detector = AnomalyDetector(contamination=0.1)
        detector.train(normal_data)

        # Outlier com valor 1000x acima do máximo normal (200)
        outlier = _make_anomalous_transaction(amount=200000.0)
        data = normal_data + [outlier]
        anomalies = detector.detect(data)
        anomaly_ids = {a['id'] for a in anomalies}
        self.assertIn('anomaly-1', anomaly_ids,
                      "Transação R$ 200.000 num histórico de R$ 80-200 deveria ser anômala")

    def test_detect_single_normal_transaction(self):
        self.detector.train(self.transactions)
        normal = self.transactions[0]
        result = self.detector.detect_single(normal)
        self.assertIn('is_anomaly', result)
        self.assertIn('anomaly_score', result)

    def test_detect_single_before_training(self):
        result = self.detector.detect_single(self.transactions[0])
        self.assertFalse(result['is_anomaly'])
        self.assertEqual(result['anomaly_score'], 1.0)

    def test_anomaly_score_range(self):
        self.detector.train(self.transactions)
        anomalies = self.detector.detect(self.transactions)
        for a in anomalies:
            self.assertGreaterEqual(a['anomaly_score'], 0.0)
            self.assertLessEqual(a['anomaly_score'], 1.0)

    def test_save_and_load(self):
        self.detector.train(self.transactions)
        with tempfile.NamedTemporaryFile(suffix='.pkl', delete=False) as f:
            path = f.name
        try:
            self.detector.save_model(path)
            new_detector = AnomalyDetector()
            new_detector.load_model(path)
            self.assertTrue(new_detector.is_trained)
            result = new_detector.detect(self.transactions)
            self.assertIsInstance(result, list)
        finally:
            os.unlink(path)


if __name__ == '__main__':
    unittest.main(verbosity=2)
