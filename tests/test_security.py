import unittest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.utils.security import SecurityValidator, InputSanitizer, RateLimiter

class TestSecurity(unittest.TestCase):
    
    def setUp(self):
        self.rate_limiter = RateLimiter()
    
    def test_email_validation(self):
        """Testa validação de email"""
        valid_emails = ["test@example.com", "user.name@domain.co.uk"]
        for email in valid_emails:
            is_valid, _ = SecurityValidator.validate_email(email)
            self.assertTrue(is_valid)
        
        invalid_emails = ["", "invalid", "@domain.com", "user@"]
        for email in invalid_emails:
            is_valid, _ = SecurityValidator.validate_email(email)
            self.assertFalse(is_valid)
    
    def test_password_validation(self):
        """Testa validação de senha"""
        valid = ["MinhaSenh@123", "Password1!", "Abc123def"]
        for pwd in valid:
            is_valid, _ = SecurityValidator.validate_password(pwd)
            self.assertTrue(is_valid)
        
        invalid = ["123456", "password", "PASSWORD123"]
        for pwd in invalid:
            is_valid, _ = SecurityValidator.validate_password(pwd)
            self.assertFalse(is_valid)
    
    def test_amount_validation(self):
        """Testa validação de valores"""
        valid = [100, 50.5, "25.99", 1000]
        for amount in valid:
            is_valid, _ = SecurityValidator.validate_amount(amount)
            self.assertTrue(is_valid)
        
        invalid = [0, -10, "abc", 1000000000]
        for amount in invalid:
            is_valid, _ = SecurityValidator.validate_amount(amount)
            self.assertFalse(is_valid)
    
    def test_sanitization(self):
        """Testa sanitização"""
        dangerous = "<script>alert('xss')</script>"
        sanitized = SecurityValidator.sanitize_string(dangerous)
        self.assertNotIn("<script>", sanitized)

if __name__ == '__main__':
    unittest.main()