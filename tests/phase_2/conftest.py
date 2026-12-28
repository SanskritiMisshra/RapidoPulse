"""Session fixture ensuring the local PostgreSQL 17 cluster is running cleanly during Phase 2 tests."""

from __future__ import annotations

import subprocess

import pytest

from rapidopulse.db.config import load_db_settings
from rapidopulse.db.provision import ensure_postgres_running


@pytest.fixture(scope="session", autouse=True)
def postgres_cluster_session() -> None:
    cfg = load_db_settings()
    info = ensure_postgres_running(cfg)
    yield
    if info["cluster_status"] != "already_running":
        pg_ctl = cfg.pg_bin_dir / "pg_ctl.exe"
        subprocess.run(
            [str(pg_ctl), "-D", str(cfg.pg_data_dir), "-m", "fast", "stop"],
            check=False,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
