#!/usr/bin/env python3
"""
Script para executar apenas testes funcionais (sem banco SQLite)
Foca em segurança, cache e validações
"""

import unittest
import sys
import os
from pathlib import Path

# Adiciona diretório raiz ao path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def run_functional_tests():
    """Executa apenas testes funcionais"""
    print("🧪 Executando testes funcionais...")
    print("=" * 50)
    
    # Testes que não dependem de SQLite
    test_modules = [
        'tests.test_security',
        'tests.test_cache', 
        'tests.test_controllers',
        'tests.test_validation_utils'
    ]
    
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    for module in test_modules:
        try:
            tests = loader.loadTestsFromName(module)
            suite.addTests(tests)
        except ImportError as e:
            print(f"⚠️ Pulando {module}: {e}")
    
    # Executa testes
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Relatório
    print("\n" + "=" * 50)
    if result.wasSuccessful():
        print("✅ Todos os testes funcionais passaram!")
        return True
    else:
        print(f"❌ {len(result.failures)} falhas, {len(result.errors)} erros")
        return False

if __name__ == '__main__':
    success = run_functional_tests()
    sys.exit(0 if success else 1)