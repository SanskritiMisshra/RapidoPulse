"""Tests for file readability, SHA-256 hashing, duplicate file detection, and raw immutability."""

from __future__ import annotations

import json
from pathlib import Path

from rapidopulse.config import ARTIFACTS_PHASE0_DIR, RAW_DIR, RAW_PRIMARY_DIR
from rapidopulse.profiling.file_audit import audit_directory, audit_file, compute_sha256
from rapidopulse.validation.integrity import create_raw_manifest, verify_raw_immutability


def test_primary_file_is_readable_without_errors(primary_csv_path: Path) -> None:
    record = audit_file(primary_csv_path, base_dir=RAW_PRIMARY_DIR)
    assert record["read_errors"] == []
    assert record["format"] == "csv"
    assert record["delimiter"] == ","
    assert record["row_count"] == 50000
    assert record["column_count"] == 13
    assert len(record["sha256"]) == 64


def test_primary_directory_has_no_duplicate_files() -> None:
    result = audit_directory(RAW_PRIMARY_DIR, dataset_role="primary")
    assert result["file_count"] >= 1
    assert result["has_read_errors"] is False
    assert result["duplicate_file_groups"] == []


def test_duplicate_file_detection_flags_identical_copies(tmp_path: Path) -> None:
    (tmp_path / "a.csv").write_text("col1,col2\n1,2\n", encoding="utf-8")
    (tmp_path / "b.csv").write_text("col1,col2\n1,2\n", encoding="utf-8")
    (tmp_path / "c.csv").write_text("col1,col2\n1,3\n", encoding="utf-8")
    result = audit_directory(tmp_path, dataset_role="test")
    assert len(result["duplicate_file_groups"]) == 1
    assert result["duplicate_file_groups"][0]["files"] == ["a.csv", "b.csv"]


def test_sha256_hash_is_deterministic(primary_csv_path: Path) -> None:
    h1 = compute_sha256(primary_csv_path)
    h2 = compute_sha256(primary_csv_path)
    assert h1 == h2


def test_raw_source_immutability_against_saved_manifest() -> None:
    manifest_path = ARTIFACTS_PHASE0_DIR / "raw_integrity_manifest.json"
    assert manifest_path.exists(), "raw_integrity_manifest.json must be generated before verification"
    expected_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    check = verify_raw_immutability(RAW_DIR, expected_manifest)
    assert check["is_intact"] is True
    assert check["missing_files"] == []
    assert check["unexpected_files"] == []
    assert check["modified_files"] == []


def test_immutability_detector_catches_tampering(tmp_path: Path) -> None:
    target = tmp_path / "sample.csv"
    target.write_text("a,b\n1,2\n", encoding="utf-8")
    manifest = create_raw_manifest(tmp_path)
    assert verify_raw_immutability(tmp_path, manifest)["is_intact"] is True

    # Simulate tampering
    target.write_text("a,b\n1,999\n", encoding="utf-8")
    check = verify_raw_immutability(tmp_path, manifest)
    assert check["is_intact"] is False
    assert len(check["modified_files"]) == 1
    assert check["modified_files"][0]["file"] == "sample.csv"
