"""Raw source file immutability manifest creation and verification."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from rapidopulse.profiling.file_audit import compute_sha256


def create_raw_manifest(raw_dir: Path) -> dict[str, Any]:
    """Build a deterministic SHA-256 + byte-size manifest of all files under raw_dir."""
    files = sorted(
        (p for p in raw_dir.rglob("*") if p.is_file()),
        key=lambda p: str(p.relative_to(raw_dir)).replace("\\", "/"),
    )
    entries = {}
    for path in files:
        rel = str(path.relative_to(raw_dir)).replace("\\", "/")
        entries[rel] = {
            "size_bytes": int(path.stat().st_size),
            "sha256": compute_sha256(path),
        }
    return {
        "root": str(raw_dir).replace("\\", "/"),
        "file_count": len(entries),
        "files": entries,
    }


def verify_raw_immutability(raw_dir: Path, expected_manifest: dict[str, Any]) -> dict[str, Any]:
    """Verify that raw_dir matches the expected immutable manifest exactly."""
    current = create_raw_manifest(raw_dir)
    expected_files: dict[str, dict[str, Any]] = expected_manifest.get("files", {})
    current_files: dict[str, dict[str, Any]] = current["files"]

    missing = sorted(set(expected_files) - set(current_files))
    unexpected = sorted(set(current_files) - set(expected_files))
    modified = []
    for rel in sorted(set(expected_files) & set(current_files)):
        if (
            expected_files[rel]["sha256"] != current_files[rel]["sha256"]
            or expected_files[rel]["size_bytes"] != current_files[rel]["size_bytes"]
        ):
            modified.append(
                {
                    "file": rel,
                    "expected_sha256": expected_files[rel]["sha256"],
                    "actual_sha256": current_files[rel]["sha256"],
                    "expected_size_bytes": expected_files[rel]["size_bytes"],
                    "actual_size_bytes": current_files[rel]["size_bytes"],
                }
            )

    is_intact = not (missing or unexpected or modified)
    return {
        "is_intact": is_intact,
        "missing_files": missing,
        "unexpected_files": unexpected,
        "modified_files": modified,
        "verified_file_count": len(current_files),
    }
