"""
Utilitário para aplicar migrations SQL no Supabase.

Uso:
    python -m src.database.migration_runner

Cada arquivo em migrations/ é executado em ordem numérica.
O controle de versão é mantido na tabela schema_migrations.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

# Adiciona raiz do projeto ao path quando executado diretamente
_ROOT = Path(__file__).parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.config.supabase_client import get_supabase_client
from src.utils.logger import get_database_logger

MIGRATIONS_DIR = Path(__file__).parent / "migrations"
logger = get_database_logger()


def _ensure_migrations_table(supabase) -> None:
    """Cria a tabela de controle se não existir."""
    sql = """
    CREATE TABLE IF NOT EXISTS public.schema_migrations (
        version     TEXT PRIMARY KEY,
        applied_at  TIMESTAMPTZ DEFAULT NOW()
    );
    """
    try:
        supabase.rpc("exec_sql", {"sql": sql}).execute()
    except Exception:
        # Supabase pode não ter a função exec_sql; instrui o usuário
        logger.warning(
            "Não foi possível criar a tabela schema_migrations automaticamente. "
            "Crie-a manualmente no Supabase SQL Editor:\n"
            "  CREATE TABLE IF NOT EXISTS public.schema_migrations "
            "(version TEXT PRIMARY KEY, applied_at TIMESTAMPTZ DEFAULT NOW());"
        )


def _get_applied_versions(supabase) -> set[str]:
    try:
        response = supabase.table("schema_migrations").select("version").execute()
        return {row["version"] for row in (response.data or [])}
    except Exception:
        return set()


def run_migrations() -> None:
    supabase = get_supabase_client()
    _ensure_migrations_table(supabase)
    applied = _get_applied_versions(supabase)

    migration_files = sorted(MIGRATIONS_DIR.glob("*.sql"))
    if not migration_files:
        logger.info("Nenhuma migration encontrada.")
        return

    for path in migration_files:
        version = path.stem  # ex: "001_initial_schema"
        if version in applied:
            logger.info(f"[SKIP] {version} (já aplicada)")
            continue

        logger.info(f"[APPLY] {version} ...")
        sql = path.read_text(encoding="utf-8")

        # Supabase não expõe execução direta de SQL via cliente Python;
        # as migrations devem ser aplicadas pelo SQL Editor ou via psycopg2.
        # Aqui registramos o que precisa ser aplicado.
        print(f"\n{'='*60}")
        print(f"Migration: {version}")
        print(f"{'='*60}")
        print(sql)
        print(f"\nAplique o SQL acima no Supabase SQL Editor e pressione Enter para continuar...")
        input()

        try:
            supabase.table("schema_migrations").insert({"version": version}).execute()
            logger.info(f"[OK] {version} registrada como aplicada.")
        except Exception as exc:
            logger.error(f"Erro ao registrar migration {version}: {exc}")


if __name__ == "__main__":
    run_migrations()
