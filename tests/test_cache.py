import unittest
import time
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.utils.cache import SmartCache, cached_operation

class TestCache(unittest.TestCase):
    
    def setUp(self):
        self.cache = SmartCache(default_ttl=1)
    
    def test_cache_basic_operations(self):
        """Testa operações básicas do cache"""
        self.cache.set("test_key", "test_value")
        self.assertEqual(self.cache.get("test_key"), "test_value")
        self.assertIsNone(self.cache.get("nonexistent"))
    
    def test_cache_expiration(self):
        """Testa expiração do cache"""
        self.cache.set("expire_key", "value", ttl=1)
        self.assertEqual(self.cache.get("expire_key"), "value")
        time.sleep(1.1)
        self.assertIsNone(self.cache.get("expire_key"))
    
    def test_cache_invalidation(self):
        """Testa invalidação do cache"""
        self.cache.set("key1", "value1")
        self.cache.set("key2", "value2")
        self.cache.invalidate("key1")
        self.assertIsNone(self.cache.get("key1"))
        self.assertEqual(self.cache.get("key2"), "value2")

if __name__ == '__main__':
    unittest.main()