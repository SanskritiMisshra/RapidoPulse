"""Database configuration and secure credential loading (never hardcodes secrets)."""

from __future__ import annotations

import os
import secrets
from dataclasses import dataclass
from pathlib import Path

import psycopg
from dotenv import load_dotenv

from rapidopulse.config import ARTIFACTS_PHASE0_DIR, PROJECT_ROOT, RAW_DIR, RAW_PRIMARY_DIR

DATABASE_DIR = PROJECT_ROOT / "database"
DDL_DIR = DATABASE_DIR / "ddl"
ROLES_DIR = DATABASE_DIR / "roles"
ETL_SQL_DIR = DATABASE_DIR / "etl"
VALIDATION_SQL_DIR = DATABASE_DIR / "validation"

REPORTS_PHASE2_DIR = PROJECT_ROOT / "reports" / "phase_2"
ARTIFACTS_PHASE2_DIR = REPORTS_PHASE2_DIR / "artifacts"
ENV_FILE_PATH = PROJECT_ROOT / ".env"
PRIMARY_CSV_PATH = RAW_PRIMARY_DIR / "rides_data.csv"
RAW_MANIFEST_PATH = ARTIFACTS_PHASE0_DIR / "raw_integrity_manifest.json"


@dataclass(frozen=True)
class DatabaseSettings:
    host: str
    port: int
    database: str
    pg_bin_dir: Path
    pg_data_dir: Path
    superuser: str
    superuser_password: str
    admin_user: str
    admin_password: str
    etl_user: str
    etl_password: str
    bi_ro_user: str
    bi_ro_password: str


def ensure_local_env_file(env_path: Path = ENV_FILE_PATH) -> Path:
    """Create a gitignored local .env with random passwords if one does not yet exist."""
    if env_path.exists():
        return env_path
    content = (
        "# Auto-generated local PostgreSQL credentials for RapidoPulse (gitignored; NEVER commit)\n"
        "PGHOST=127.0.0.1\n"
        "PGPORT=5432\n"
        "PGDATABASE=rapidopulse\n"
        "PG_BIN_DIR=D:\\PostgreSQL\\17\\pgsql\\bin\n"
        "PG_DATA_DIR=D:\\RapidoPulse\\.pgdata\n"
        "PG_SUPERUSER=postgres\n"
        f"PG_SUPERUSER_PASSWORD={secrets.token_urlsafe(24)}\n"
        "RAPIDOPULSE_ADMIN_USER=rapidopulse_admin\n"
        f"RAPIDOPULSE_ADMIN_PASSWORD={secrets.token_urlsafe(24)}\n"
        "RAPIDOPULSE_ETL_USER=rapidopulse_etl\n"
        f"RAPIDOPULSE_ETL_PASSWORD={secrets.token_urlsafe(24)}\n"
        "RAPIDOPULSE_BI_RO_USER=rapidopulse_bi_ro\n"
        f"RAPIDOPULSE_BI_RO_PASSWORD={secrets.token_urlsafe(24)}\n"
    )
    env_path.write_text(content, encoding="utf-8", newline="\n")
    return env_path


def load_db_settings(env_path: Path = ENV_FILE_PATH) -> DatabaseSettings:
    """Load database settings from .env and process environment."""
    ensure_local_env_file(env_path)
    load_dotenv(dotenv_path=env_path, override=False)

    return DatabaseSettings(
        host=os.environ.get("PGHOST", "127.0.0.1"),
        port=int(os.environ.get("PGPORT", "5432")),
        database=os.environ.get("PGDATABASE", "rapidopulse"),
        pg_bin_dir=Path(os.environ.get("PG_BIN_DIR", r"D:\PostgreSQL\17\pgsql\bin")),
        pg_data_dir=Path(os.environ.get("PG_DATA_DIR", r"D:\RapidoPulse\.pgdata")),
        superuser=os.environ.get("PG_SUPERUSER", "postgres"),
        superuser_password=os.environ["PG_SUPERUSER_PASSWORD"],
        admin_user=os.environ.get("RAPIDOPULSE_ADMIN_USER", "rapidopulse_admin"),
        admin_password=os.environ["RAPIDOPULSE_ADMIN_PASSWORD"],
        etl_user=os.environ.get("RAPIDOPULSE_ETL_USER", "rapidopulse_etl"),
        etl_password=os.environ["RAPIDOPULSE_ETL_PASSWORD"],
        bi_ro_user=os.environ.get("RAPIDOPULSE_BI_RO_USER", "rapidopulse_bi_ro"),
        bi_ro_password=os.environ["RAPIDOPULSE_BI_RO_PASSWORD"],
    )


def connect_as(
    role: str,
    settings: DatabaseSettings | None = None,
    dbname: str | None = None,
    autocommit: bool = False,
) -> psycopg.Connection:
    """Open a psycopg3 connection as one of: superuser, admin, etl, bi_ro."""
    cfg = settings or load_db_settings()
    role_map = {
        "superuser": (cfg.superuser, cfg.superuser_password),
        "admin": (cfg.admin_user, cfg.admin_password),
        "etl": (cfg.etl_user, cfg.etl_password),
        "bi_ro": (cfg.bi_ro_user, cfg.bi_ro_password),
    }
    if role not in role_map:
        raise ValueError(f"Unknown role '{role}'. Expected one of {sorted(role_map)}")
    user, password = role_map[role]
    return psycopg.connect(
        host=cfg.host,
        port=cfg.port,
        dbname=dbname or cfg.database,
        user=user,
        password=password,
        autocommit=autocommit,
    )
