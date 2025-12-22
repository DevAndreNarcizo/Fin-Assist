import re
import time
import os
from typing import Any, Dict, List, Optional, Tuple
from decimal import Decimal, InvalidOperation
from datetime import datetime
import threading

class SecurityValidator:
    """Validação robusta de dados de entrada"""
    
    @staticmethod
    def validate_email(email: str) -> Tuple[bool, str]:
        if not email or len(email) > 254:
            return False, "Email inválido"
        
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, email):
            return False, "Formato de email inválido"
        return True, ""
    
    @staticmethod
    def validate_password(password: str) -> Tuple[bool, str]:
        if not password or len(password) < 8:
            return False, "Senha deve ter pelo menos 8 caracteres"
        
        if not re.search(r'[A-Z]', password):
            return False, "Senha deve conter pelo menos uma letra maiúscula"
        
        if not re.search(r'[a-z]', password):
            return False, "Senha deve conter pelo menos uma letra minúscula"
        
        if not re.search(r'\d', password):
            return False, "Senha deve conter pelo menos um número"
        
        return True, ""
    
    @staticmethod
    def validate_amount(amount: Any) -> Tuple[bool, str]:
        try:
            value = Decimal(str(amount))
            if value <= 0:
                return False, "Valor deve ser positivo"
            if value > Decimal('999999999.99'):
                return False, "Valor muito alto"
            return True, ""
        except (InvalidOperation, ValueError):
            return False, "Valor numérico inválido"
    
    @staticmethod
    def sanitize_string(text: str, max_length: int = 255) -> str:
        if not text:
            return ""
        
        # Remove caracteres perigosos
        sanitized = re.sub(r'[<>"\';\\]', '', str(text))
        return sanitized[:max_length].strip()
    
    @staticmethod
    def validate_date(date_str: str) -> Tuple[bool, str]:
        try:
            datetime.strptime(date_str, '%Y-%m-%d')
            return True, ""
        except ValueError:
            try:
                datetime.strptime(date_str, '%d-%m-%Y')
                return True, ""
            except ValueError:
                return False, "Formato de data inválido"

class RateLimiter:
    """Sistema de rate limiting para prevenir abuso"""
    
    def __init__(self):
        self._requests = {}
        self._lock = threading.Lock()
        self.max_requests = int(os.getenv('RATE_LIMIT_REQUESTS', 100))
        self.window_seconds = int(os.getenv('RATE_LIMIT_WINDOW', 60))
    
    def is_allowed(self, identifier: str) -> bool:
        with self._lock:
            now = time.time()
            
            if identifier not in self._requests:
                self._requests[identifier] = []
            
            # Remove requests antigas
            self._requests[identifier] = [
                req_time for req_time in self._requests[identifier]
                if now - req_time < self.window_seconds
            ]
            
            # Verifica limite
            if len(self._requests[identifier]) >= self.max_requests:
                return False
            
            # Adiciona nova request
            self._requests[identifier].append(now)
            return True

class InputSanitizer:
    """Sanitização de entradas para prevenir ataques"""
    
    @staticmethod
    def sanitize_sql_input(value: str) -> str:
        if not value:
            return ""
        
        # Remove caracteres SQL perigosos
        dangerous_chars = ["'", '"', ';', '--', '/*', '*/', 'xp_', 'sp_']
        sanitized = str(value)
        
        for char in dangerous_chars:
            sanitized = sanitized.replace(char, '')
        
        return sanitized.strip()
    
    @staticmethod
    def validate_transaction_type(trans_type: str) -> bool:
        allowed_types = ['income', 'expense', 'investment']
        return trans_type in allowed_types
    
    @staticmethod
    def validate_category_name(category: str) -> Tuple[bool, str]:
        if not category or len(category.strip()) == 0:
            return False, "Categoria não pode estar vazia"
        
        if len(category) > 50:
            return False, "Nome da categoria muito longo"
        
        # Permite apenas letras, números, espaços e alguns caracteres especiais
        if not re.match(r'^[a-zA-ZÀ-ÿ0-9\s\-_&]+$', category):
            return False, "Categoria contém caracteres inválidos"
        
        return True, ""

# Rate limiter global
rate_limiter = RateLimiter()