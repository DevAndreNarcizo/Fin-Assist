#!/usr/bin/env python3
"""
Script de validação do projeto Fin-Assist PRO
"""

import os
import sys
from pathlib import Path

def check_essential_files():
    """Verifica arquivos essenciais"""
    required_files = [
        'main.py',
        'requirements.txt',
        '.env',
        'src/config/settings.py',
        'src/config/supabase_client.py'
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
    print("🔍 Validando projeto Fin-Assist PRO...")
    print("=" * 50)
    
    all_good = True
    
    # Verifica arquivos essenciais
    missing_files = check_essential_files()
    if missing_files:
        print("❌ Arquivos essenciais faltando:")
        for file in missing_files:
            print(f"   - {file}")
        all_good = False
    else:
        print("✅ Arquivos essenciais OK")
    
    # Verifica configuração
    env_issues = check_environment_config()
    if env_issues:
        print("⚠️ Problemas de configuração:")
        for issue in env_issues:
            print(f"   - {issue}")
    else:
        print("✅ Configuração de ambiente OK")
    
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
        print("🎉 Projeto validado com sucesso!")
        print("\n📋 Próximos passos:")
        print("1. Execute: python run_tests.py")
        print("2. Execute: python main.py")
    else:
        print("⚠️ Algumas validações falharam")
    
    return 0 if all_good else 1

if __name__ == "__main__":
    sys.exit(main())