#!/usr/bin/env python3
"""
Script para executar testes do Fin-Assist PRO
"""

import unittest
import sys
import os
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def run_all_tests():
    """Executa todos os testes"""
    print("🧪 Executando testes do Fin-Assist PRO...")
    print("=" * 50)
    
    loader = unittest.TestLoader()
    start_dir = project_root / 'tests'
    suite = loader.discover(start_dir, pattern='test_*.py')
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print("\n" + "=" * 50)
    if result.wasSuccessful():
        print("✅ Todos os testes passaram!")
        return True
    else:
        print(f"❌ {len(result.failures)} falhas, {len(result.errors)} erros")
        return False

def run_security_tests():
    """Executa apenas testes de segurança"""
    print("🔒 Executando testes de segurança...")
    
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromName('tests.test_security')
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()

if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Executa testes do Fin-Assist PRO')
    parser.add_argument('--security', action='store_true', help='Apenas testes de segurança')
    
    args = parser.parse_args()
    
    if args.security:
        success = run_security_tests()
    else:
        success = run_all_tests()
    
    sys.exit(0 if success else 1)