#!/usr/bin/env python3
"""
Script de setup automatizado para Fin-Assist PRO
Configura ambiente, dependências e validações de segurança
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def check_python_version():
    """Verifica versão do Python"""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8+ é necessário")
        sys.exit(1)
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detectado")

def create_virtual_environment():
    """Cria ambiente virtual se não existir"""
    venv_path = Path("venv")
    if not venv_path.exists():
        print("📦 Criando ambiente virtual...")
        subprocess.run([sys.executable, "-m", "venv", "venv"], check=True)
        print("✅ Ambiente virtual criado")
    else:
        print("✅ Ambiente virtual já existe")

def install_dependencies():
    """Instala dependências com fallback para versões compatíveis"""
    print("📦 Instalando dependências...")
    
    # Determina executável do pip no venv
    if os.name == 'nt':  # Windows
        pip_path = Path("venv/Scripts/pip.exe")
    else:  # Unix/Linux/Mac
        pip_path = Path("venv/bin/pip")
    
    if not pip_path.exists():
        print("❌ Ambiente virtual não encontrado")
        return False
    
    try:
        # Atualiza pip primeiro
        subprocess.run([str(pip_path), "install", "--upgrade", "pip"], check=True)
        
        # Instala dependências críticas primeiro
        critical_deps = [
            "numpy>=1.24.0",
            "pandas", 
            "scikit-learn",
            "customtkinter==5.2.1",
            "python-dotenv==1.0.1",
            "supabase"
        ]
        
        for dep in critical_deps:
            try:
                subprocess.run([str(pip_path), "install", dep], check=True)
                print(f"✅ {dep} instalado")
            except subprocess.CalledProcessError:
                print(f"⚠️  Erro ao instalar {dep}, continuando...")
        
        # Tenta instalar o resto
        subprocess.run([str(pip_path), "install", "-r", "requirements.txt"], check=False)
        
        print("✅ Dependências principais instaladas")
        return True
        
    except subprocess.CalledProcessError:
        print("❌ Erro ao instalar dependências")
        return False

def setup_environment_file():
    """Configura arquivo .env"""
    env_path = Path(".env")
    env_example_path = Path(".env.example")
    
    if not env_path.exists():
        if env_example_path.exists():
            shutil.copy(env_example_path, env_path)
            print("✅ Arquivo .env criado a partir do .env.example")
            print("⚠️  IMPORTANTE: Configure suas credenciais no arquivo .env")
        else:
            print("❌ Arquivo .env.example não encontrado")
            return False
    else:
        print("✅ Arquivo .env já existe")
    
    return True

def create_directories():
    """Cria diretórios necessários"""
    directories = [
        "logs",
        "exports", 
        "backups",
        "src/models"
    ]
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
    
    print("✅ Diretórios criados")

def validate_environment():
    """Valida configuração do ambiente"""
    try:
        from dotenv import load_dotenv
        load_dotenv()
        
        required_vars = ['SUPABASE_URL', 'SUPABASE_ANON_KEY']
        missing_vars = []
        
        for var in required_vars:
            value = os.getenv(var)
            if not value or 'your_' in value.lower():
                missing_vars.append(var)
        
        if missing_vars:
            print(f"⚠️  Variáveis não configuradas: {', '.join(missing_vars)}")
            print("   Configure-as no arquivo .env antes de executar a aplicação")
            return False
        
        print("✅ Variáveis de ambiente configuradas")
        return True
        
    except ImportError:
        print("❌ Dependências não instaladas corretamente")
        return False

def main():
    """Função principal do setup"""
    print("🚀 Configurando Fin-Assist PRO...")
    print("=" * 50)
    
    # Verificações
    check_python_version()
    
    # Setup
    create_virtual_environment()
    
    if not install_dependencies():
        print("❌ Setup falhou na instalação de dependências")
        sys.exit(1)
    
    if not setup_environment_file():
        print("❌ Setup falhou na configuração do ambiente")
        sys.exit(1)
    
    create_directories()
    
    # Validação final
    print("\n🔍 Validando configuração...")
    if validate_environment():
        print("\n✅ Setup concluído com sucesso!")
        print("\n📋 Próximos passos:")
        print("1. Configure suas credenciais no arquivo .env")
        print("2. Execute: python main.py")
    else:
        print("\n⚠️  Setup concluído com avisos")
        print("   Configure o arquivo .env antes de executar")

if __name__ == "__main__":
    main()