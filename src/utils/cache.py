import time
import threading
from typing import Any, Dict, Optional
import json
import hashlib
import os

class SmartCache:
    """Sistema de cache inteligente com TTL e invalidação automática"""
    
    def __init__(self, default_ttl: int = None):
        self._cache = {}
        self._timestamps = {}
        self._lock = threading.RLock()
        self.default_ttl = default_ttl or int(os.getenv('CACHE_TTL', 300))  # 5 minutos
    
    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            if key not in self._cache:
                return None
            
            # Verifica se expirou
            if self._is_expired(key):
                self._remove(key)
                return None
            
            return self._cache[key]
    
    def set(self, key: str, value: Any, ttl: int = None) -> None:
        with self._lock:
            self._cache[key] = value
            self._timestamps[key] = time.time() + (ttl or self.default_ttl)
    
    def invalidate(self, pattern: str = None) -> None:
        with self._lock:
            if pattern:
                keys_to_remove = [k for k in self._cache.keys() if pattern in k]
                for key in keys_to_remove:
                    self._remove(key)
            else:
                self._cache.clear()
                self._timestamps.clear()
    
    def _is_expired(self, key: str) -> bool:
        return time.time() > self._timestamps.get(key, 0)
    
    def _remove(self, key: str) -> None:
        self._cache.pop(key, None)
        self._timestamps.pop(key, None)
    
    def cleanup_expired(self) -> None:
        """Remove entradas expiradas"""
        with self._lock:
            expired_keys = [k for k in self._cache.keys() if self._is_expired(k)]
            for key in expired_keys:
                self._remove(key)

class QueryOptimizer:
    """Otimizador de queries para Supabase"""
    
    @staticmethod
    def build_transaction_query(supabase, user_id: str, filters: Dict = None):
        """Constrói query otimizada para transações"""
        query = supabase.table("transactions").select("*").eq("user_id", user_id)
        
        if not filters:
            return query.order("date", desc=True).limit(100)
        
        # Aplica filtros de forma otimizada
        if filters.get('start_date'):
            query = query.gte("date", filters['start_date'])
        
        if filters.get('end_date'):
            query = query.lte("date", filters['end_date'])
        
        if filters.get('type'):
            query = query.eq("type", filters['type'])
        
        if filters.get('category'):
            query = query.eq("category", filters['category'])
        
        # Limita resultados para performance
        limit = min(filters.get('limit', 100), int(os.getenv('MAX_QUERY_RESULTS', 1000)))
        
        return query.order("date", desc=True).limit(limit)
    
    @staticmethod
    def generate_cache_key(user_id: str, operation: str, **kwargs) -> str:
        """Gera chave de cache única"""
        key_data = f"{user_id}:{operation}:{json.dumps(kwargs, sort_keys=True)}"
        return hashlib.md5(key_data.encode()).hexdigest()

# Cache global
app_cache = SmartCache()

def cached_operation(cache_key_prefix: str, ttl: int = None):
    """Decorator para cachear operações"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            # Inclui user_id na chave de cache quando disponível (args[0] == self)
            user_id = None
            try:
                if args and hasattr(args[0], 'user') and getattr(args[0].user, 'id', None):
                    user_id = getattr(args[0].user, 'id')
            except Exception:
                user_id = None

            # Gera chave de cache determinística (hashlib em vez de hash())
            key_payload = json.dumps({'args': str(args[1:]), 'kwargs': kwargs}, sort_keys=True)
            if user_id:
                cache_key = f"{cache_key_prefix}:{user_id}:{hashlib.md5(key_payload.encode()).hexdigest()}"
            else:
                cache_key = f"{cache_key_prefix}:{hashlib.md5(key_payload.encode()).hexdigest()}"

            # Tenta buscar no cache
            cached_result = app_cache.get(cache_key)
            if cached_result is not None:
                return cached_result

            # Executa função e cacheia resultado
            result = func(*args, **kwargs)
            app_cache.set(cache_key, result, ttl)

            return result
        return wrapper
    return decorator