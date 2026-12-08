"""Apply SQL schema migration to Supabase PostgreSQL."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import quote_plus

import psycopg


def load_pg_dsn(backend_dir: Path) -> str:
    env_file = backend_dir / ".env"
    if not env_file.exists():
        env_file = backend_dir / ".env.txt"
    db_url = ""
    for raw in env_file.read_text(encoding="utf-8").splitlines():
        s = raw.strip()
        if s and not s.startswith("#") and s.startswith("DATABASE_URL="):
            db_url = s.split("=", 1)[1].strip().strip('"').strip("'")
            break
    if not db_url:
        raise RuntimeError("DATABASE_URL not found in .env or .env.txt")

    raw_dsn = db_url.replace("postgresql+psycopg://", "postgresql://")
    creds, host_db = raw_dsn.split("://", 1)[1].rsplit("@", 1)
    user, pwd = creds.split(":", 1)
    return f"postgresql://{user}:{quote_plus(pwd)}@{host_db}"


def apply_migration() -> None:
    backend_dir = Path(__file__).resolve().parents[1]
    sql_path = Path(__file__).resolve().parent / "001_supabase_production_schema.sql"
    dsn = load_pg_dsn(backend_dir)
    sql = sql_path.read_text(encoding="utf-8")

    with psycopg.connect(dsn, connect_timeout=15, prepare_threshold=None, autocommit=True) as conn:
        conn.execute(sql)
        tbls = conn.execute(
            "SELECT tablename, rowsecurity FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename"
        ).fetchall()
        views = conn.execute(
            "SELECT viewname FROM pg_views WHERE schemaname = 'public' ORDER BY viewname"
        ).fetchall()
        idxs = conn.execute(
            "SELECT count(*) FROM pg_indexes WHERE schemaname = 'public'"
        ).fetchone()[0]
        print(f"Tables ({len(tbls)}):")
        for name, rls in tbls:
            print(f"  - {name} (RLS={rls})")
        print(f"Views ({len(views)}): {[v[0] for v in views]}")
        print(f"Public indexes: {idxs}")


if __name__ == "__main__":
    apply_migration()
