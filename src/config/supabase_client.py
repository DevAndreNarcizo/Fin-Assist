import os
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

# Configuração do cliente Supabase
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_ANON_KEY")

# Cliente global Supabase
_supabase: Client = None

def get_supabase_client() -> Client:
    """Retorna o cliente Supabase configurado"""
    global _supabase
    
    if _supabase is None:
        if not SUPABASE_URL or not SUPABASE_KEY:
            raise ValueError("SUPABASE_URL e SUPABASE_ANON_KEY devem estar configurados no .env")
        
        if 'your_supabase' in SUPABASE_URL or 'your_supabase' in SUPABASE_KEY:
            raise ValueError("Configure suas credenciais reais do Supabase no arquivo .env")
            
        _supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        
    return _supabase
