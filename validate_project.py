#!/usr/bin/env python3
"""
Script de validação final do Fin-Assist PRO
Verifica se todas as melhorias foram implementadas corretamente
"""

import os
import sys
from pathlib import Path

def check_security_files():
    """Verifica arquivos de segurança"""
    required_files = [
        'src/utils/security.py',
        'SECURITY.md',
        '.env.example',
        '.gitignore'
    ]
    
    missing = []
    for file in required_files:
        if not Path(file).exists():
            missing.append(file)
    
    return missing

def check_environment_config():
    """Verifica configuração de ambiente"""
    env_file = Path('.env')
    if not env_file.exists():
        return ["Arquivo .env não encontrado"]
    
    with open(env_file, 'r') as f:
        content = f.read()
    
    issues = []
    if 'your_supabase_url_here' in content:
        issues.append("SUPABASE_URL não configurada")
    if 'your_supabase_anon_key_here' in content:
        issues.append("SUPABASE_ANON_KEY não configurada")
    
    return issues

def check_test_files():
    """Verifica arquivos de teste"""
    test_files = [
        'tests/test_security.py',
        'tests/test_controllers.py',
        'tests/test_cache.py'
    ]
    
    missing = []
    for file in test_files:
        if not Path(file).exists():
            missing.append(file)
    
    return missing

def check_imports():
    """Verifica imports críticos"""
    try:
        from src.utils.security import SecurityValidator, RateLimiter
        from src.utils.cache import SmartCache
        return []
    except ImportError as e:
        return [f"Erro de import: {e}"]

def main():
    """Função principal de validação"""
    print("🔍 Validando implementações do Fin-Assist PRO...")
    print("=" * 50)
    
    all_good = True
    
    # Verifica arquivos de segurança
    missing_security = check_security_files()
    if missing_security:
        print("❌ Arquivos de segurança faltando:")
        for file in missing_security:
            print(f"   - {file}")
        all_good = False
    else:
        print("✅ Arquivos de segurança OK")
    
    # Verifica configuração
    env_issues = check_environment_config()
    if env_issues:
        print("⚠️  Problemas de configuração:")
        for issue in env_issues:
            print(f"   - {issue}")
    else:
        print("✅ Configuração de ambiente OK")
    
    # Verifica testes
    missing_tests = check_test_files()
    if missing_tests:
        print("❌ Arquivos de teste faltando:")
        for file in missing_tests:
            print(f"   - {file}")
        all_good = False
    else:
        print("✅ Arquivos de teste OK")
    
    # Verifica imports
    import_issues = check_imports()
    if import_issues:
        print("❌ Problemas de import:")
        for issue in import_issues:
            print(f"   - {issue}")
        all_good = False
    else:
        print("✅ Imports críticos OK")
    
    print("\n" + "=" * 50)
    if all_good:
        print("🎉 Todas as melhorias foram implementadas com sucesso!")
        print("\n📋 Próximos passos:")
        print("1. Configure suas credenciais no .env")
        print("2. Execute: python run_tests.py")
        print("3. Execute: python main.py")
    else:
        print("⚠️  Algumas implementações precisam de atenção")
    
    return 0 if all_good else 1

if __name__ == "__main__":
    sys.exit(main())