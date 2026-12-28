"""Idempotent local PostgreSQL 17 cluster bootstrap, database, roles, schemas, and DDL provisioning."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path
from typing import Any

from psycopg import sql

from rapidopulse.db.config import (
    DDL_DIR,
    ROLES_DIR,
    DatabaseSettings,
    connect_as,
    load_db_settings,
)


def _is_pg_ready(cfg: DatabaseSettings) -> bool:
    pg_isready = cfg.pg_bin_dir / "pg_isready.exe"
    res = subprocess.run(
        [str(pg_isready), "-h", cfg.host, "-p", str(cfg.port)],
        capture_output=True,
        text=True,
        check=False,
    )
    return res.returncode == 0


def ensure_postgres_running(cfg: DatabaseSettings) -> dict[str, Any]:
    """Ensure local PostgreSQL 17 cluster is initialized and accepting connections."""
    if _is_pg_ready(cfg):
        return {"cluster_status": "already_running", "pg_data_dir": str(cfg.pg_data_dir)}

    initdb = cfg.pg_bin_dir / "initdb.exe"
    pg_ctl = cfg.pg_bin_dir / "pg_ctl.exe"
    if not initdb.exists() or not pg_ctl.exists():
        raise FileNotFoundError(f"PostgreSQL binaries not found under {cfg.pg_bin_dir}")

    initialized_now = False
    if not (cfg.pg_data_dir / "PG_VERSION").exists():
        cfg.pg_data_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", delete=False, encoding="utf-8") as pwf:
            pwf.write(cfg.superuser_password)
            pwfile = Path(pwf.name)
        try:
            subprocess.run(
                [
                    str(initdb),
                    "-D",
                    str(cfg.pg_data_dir),
                    "-U",
                    cfg.superuser,
                    "-E",
                    "UTF8",
                    "--locale=C",
                    "--auth-host=scram-sha-256",
                    "--auth-local=scram-sha-256",
                    f"--pwfile={pwfile}",
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            initialized_now = True
        finally:
            pwfile.unlink(missing_ok=True)

        # Tune local dev cluster minimally for deterministic local ETL/querying
        conf_path = cfg.pg_data_dir / "postgresql.conf"
        with conf_path.open("a", encoding="utf-8") as cf:
            cf.write(
                f"\n# RapidoPulse local Phase 2 settings\n"
                f"listen_addresses = '{cfg.host}'\n"
                f"port = {cfg.port}\n"
                f"shared_buffers = 256MB\n"
                f"work_mem = 16MB\n"
                f"log_timezone = 'UTC'\n"
                f"timezone = 'UTC'\n"
            )

    log_file = cfg.pg_data_dir.parent / "postgres_local.log"
    creationflags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(
        subprocess, "CREATE_NEW_PROCESS_GROUP", 0
    )
    subprocess.run(
        [
            str(pg_ctl),
            "-D",
            str(cfg.pg_data_dir),
            "-l",
            str(log_file),
            "-w",
            "start",
        ],
        check=True,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=creationflags,
    )
    if not _is_pg_ready(cfg):
        raise RuntimeError(f"PostgreSQL failed to respond on {cfg.host}:{cfg.port}")

    return {
        "cluster_status": "initialized_and_started" if initialized_now else "started",
        "pg_data_dir": str(cfg.pg_data_dir),
    }


def provision_database(
    settings: DatabaseSettings | None = None,
    apply_indexes: bool = True,
) -> dict[str, Any]:
    """Provision rapidopulse database, roles, schemas, tables, and least-privilege grants."""
    cfg = settings or load_db_settings()
    cluster_info = ensure_postgres_running(cfg)

    # 1. Create roles + set runtime passwords + create database as superuser
    with connect_as("superuser", cfg, dbname="postgres", autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute((ROLES_DIR / "01_create_roles.sql").read_text(encoding="utf-8"))
            for role_name, role_pw in [
                (cfg.admin_user, cfg.admin_password),
                (cfg.etl_user, cfg.etl_password),
                (cfg.bi_ro_user, cfg.bi_ro_password),
            ]:
                cur.execute(
                    sql.SQL("ALTER ROLE {} WITH PASSWORD {}").format(
                        sql.Identifier(role_name), sql.Literal(role_pw)
                    )
                )

            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (cfg.database,))
            if cur.fetchone() is None:
                cur.execute(
                    sql.SQL("CREATE DATABASE {} OWNER {} ENCODING 'UTF8'").format(
                        sql.Identifier(cfg.database), sql.Identifier(cfg.admin_user)
                    )
                )

    # 2. Create 4 schemas as superuser (owned by rapidopulse_admin)
    with connect_as("superuser", cfg, dbname=cfg.database, autocommit=False) as conn:
        with conn.cursor() as cur:
            cur.execute((DDL_DIR / "01_create_schemas.sql").read_text(encoding="utf-8"))
            cur.execute("SELECT version()")
            pg_version = cur.fetchone()[0]
        conn.commit()

    # 3. Create audit, raw, and staging tables as rapidopulse_admin (owner)
    ddl_files = [
        "02_create_audit_tables.sql",
        "03_create_raw_tables.sql",
        "04_create_staging_tables.sql",
    ]
    if apply_indexes:
        ddl_files.append("05_create_indexes.sql")

    with connect_as("admin", cfg, dbname=cfg.database, autocommit=False) as conn:
        with conn.cursor() as cur:
            for fname in ddl_files:
                cur.execute((DDL_DIR / fname).read_text(encoding="utf-8"))
        conn.commit()

    # 4. Apply least-privilege grants as superuser (handles PUBLIC revocations cleanly)
    with connect_as("superuser", cfg, dbname=cfg.database, autocommit=False) as conn:
        with conn.cursor() as cur:
            cur.execute((ROLES_DIR / "02_grant_permissions.sql").read_text(encoding="utf-8"))
        conn.commit()

    return {
        **cluster_info,
        "database": cfg.database,
        "pg_version": pg_version,
        "ddl_applied": ddl_files,
        "roles_configured": [cfg.admin_user, cfg.etl_user, cfg.bi_ro_user],
    }
