import unittest
import sys
import os
from unittest.mock import Mock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.controllers.transaction_controller import TransactionController
from src.controllers.auth_controller import AuthController

class TestControllers(unittest.TestCase):
    
    def setUp(self):
        self.mock_user = Mock()
        self.mock_user.id = "test-user-123"
        self.mock_user.email = "test@example.com"
    
    @patch('src.controllers.transaction_controller.get_supabase_client')
    def test_transaction_validation(self, mock_supabase):
        """Testa validação de transações"""
        controller = TransactionController(self.mock_user)
        
        # Teste com dados inválidos
        result = controller.add_transaction("invalid_type", "Food", 100, "Test")
        self.assertFalse(result)
        
        # Teste com valor negativo
        result = controller.add_transaction("expense", "Food", -100, "Test")
        self.assertFalse(result)
    
    @patch('src.controllers.auth_controller.get_supabase_client')
    def test_auth_validation(self, mock_supabase):
        """Testa validação de autenticação"""
        controller = AuthController()
        
        # Email inválido
        result = controller.sign_in("invalid-email", "password123")
        self.assertFalse(result["success"])
        
        # Senha muito curta
        result = controller.sign_in("test@example.com", "123")
        self.assertFalse(result["success"])

if __name__ == '__main__':
    unittest.main()