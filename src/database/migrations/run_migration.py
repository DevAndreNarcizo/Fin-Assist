import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from supabase import create_client


# Adiciona diretório raiz ao path
root_dir = Path(__file__).parent.parent.parent.parent
sys.path.append(str(root_dir))
load_dotenv()

# Configuração
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_ANON_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    print("❌ Erro: SUPABASE_URL e SUPABASE_ANON_KEY não configurados.")
    sys.exit(1)

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def run_migration():
    print("🔄 Conectando ao Supabase...")
    
    # Testa conexão básica
    try:
        supabase.table("profiles").select("count", count="exact").execute()
        print("✅ Conexão bem-sucedida!")
    except Exception as e:
        print(f"⚠️ Aviso: Tabela profiles pode não existir ainda. Erro: {e}")
        
    print("\n📂 Arquivo de migração: src/database/migrations/001_initial_schema.sql")
    print("\n⚠️ IMPORTANTE: O Supabase (free tier) não permite executar DDL (CREATE TABLE) via API client anonimo por padrão.")
    print("👉 Por favor, COPIE o conteúdo do arquivo SQL e cole no SQL Editor do Supabase Dashboard:")
    print("   https://supabase.com/dashboard/project/_/sql/new")
    
    # Imprime conteúdo para facilitar
    sql_path = Path(__file__).parent / "001_initial_schema.sql"
    if sql_path.exists():
        print("\n--- INÍCIO DO SQL ---")
        # print(sql_path.read_text(encoding='utf-8')) # Opcional: imprimir tudo
        print(f"(Conteúdo do arquivo {sql_path})")
        print("--- FIM DO SQL ---")
    else:
        print("❌ Arquivo SQL não encontrado!")

if __name__ == "__main__":
    run_migration()
