import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from supabase import create_client, Client
from api.config import SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_SERVICE_KEY

_supabase: Client | None = None
_admin_supabase: Client | None = None


def get_supabase() -> Client:
    global _supabase
    if _supabase is None:
        if not SUPABASE_URL or not SUPABASE_ANON_KEY:
            raise RuntimeError("SUPABASE_URL and SUPABASE_ANON_KEY must be set")
        _supabase = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
    return _supabase


def get_admin_supabase() -> Client:
    global _admin_supabase
    if _admin_supabase is None:
        key = SUPABASE_SERVICE_KEY or SUPABASE_ANON_KEY
        _admin_supabase = create_client(SUPABASE_URL, key)
    return _admin_supabase
