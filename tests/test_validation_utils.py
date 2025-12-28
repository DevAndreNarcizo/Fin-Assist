import unittest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.utils.message_utils import ValidationUtils

class TestValidationUtils(unittest.TestCase):
    
    def test_validate_email_valid(self):
        """Testa validação de emails válidos"""
        valid_emails = ["test@example.com", "user.name@domain.co.uk", "test123@test.org"]
        
        for email in valid_emails:
            with self.subTest(email=email):
                self.assertTrue(ValidationUtils.validate_email(email))
    
    def test_validate_email_invalid(self):
        """Testa validação de emails inválidos"""
        invalid_emails = ["invalid-email", "@domain.com", "user@", "user@domain", ""]
        
        for email in invalid_emails:
            with self.subTest(email=email):
                self.assertFalse(ValidationUtils.validate_email(email))
    
    def test_validate_password_valid(self):
        """Testa validação de senhas válidas"""
        valid_passwords = ["Password123", "MySecure1", "Test1234"]
        
        for password in valid_passwords:
            with self.subTest(password=password):
                is_valid, message = ValidationUtils.validate_password(password)
                self.assertTrue(is_valid)
                self.assertEqual(message, "Senha válida")
    
    def test_validate_positive_number_valid(self):
        """Testa validação de números positivos válidos"""
        valid_numbers = ["1", "100.50", "0.01", "999.99"]
        
        for number_str in valid_numbers:
            with self.subTest(number=number_str):
                is_valid, message = ValidationUtils.validate_positive_number(number_str)
                self.assertTrue(is_valid)
                self.assertEqual(message, "Valor válido")

if __name__ == '__main__':
    unittest.main()