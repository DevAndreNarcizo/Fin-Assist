#!/usr/bin/env python3
"""
Script de instalação rápida para Python 3.13+
Instala apenas dependências essenciais
"""

import subprocess
import sys
import os

def install_essential_deps():
    """Instala apenas dependências essenciais"""
    essential = [
        "customtkinter==5.2.1",
        "python-dotenv==1.0.1", 
        "supabase",
        "Pillow>=10.0.0",
        "bcrypt==4.1.2"
    ]
    
    print("📦 Instalando dependências essenciais...")
    
    for dep in essential:
        try:
            subprocess.run([sys.executable, "-m", "pip", "install", dep], check=True)
            print(f"✅ {dep}")
        except subprocess.CalledProcessError:
            print(f"⚠️ Erro: {dep}")
    
    # Dependências opcionais (ML/IA)
    optional = [
        "pandas",
        "scikit-learn", 
        "numpy",
        "google-generativeai"
    ]
    
    print("\n📊 Instalando dependências opcionais...")
    for dep in optional:
        try:
            subprocess.run([sys.executable, "-m", "pip", "install", dep], check=False)
            print(f"✅ {dep}")
        except:
            print(f"⚠️ Pulando: {dep}")

if __name__ == "__main__":
    print("🚀 Instalação rápida Fin-Assist PRO")
    print("=" * 40)
    install_essential_deps()
    print("\n✅ Instalação concluída!")
    print("Execute: python main.py")