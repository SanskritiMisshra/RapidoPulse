"""File-level audit utilities: hashing, encoding, delimiters, row/column counts, duplicates."""

from __future__ import annotations

import csv
import hashlib
from collections import defaultdict
from pathlib import Path
from typing import Any

import openpyxl
import pandas as pd


def compute_sha256(path: Path, chunk_size: int = 65536) -> str:
    """Compute SHA-256 hex digest of a file without modifying it."""
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(chunk_size):
            hasher.update(chunk)
    return hasher.hexdigest()


def detect_text_encoding_and_delimiter(path: Path, sample_bytes: int = 65536) -> dict[str, Any]:
    """Inspect encoding, BOM, line endings, and CSV delimiter for a text file."""
    raw = path.read_bytes()[:sample_bytes]
    bom = None
    encoding = "utf-8"
    if raw.startswith(b"\xef\xbb\xbf"):
        bom = "UTF-8-BOM"
        encoding = "utf-8-sig"
    elif raw.startswith(b"\xff\xfe"):
        bom = "UTF-16-LE"
        encoding = "utf-16"
    elif raw.startswith(b"\xfe\xff"):
        bom = "UTF-16-BE"
        encoding = "utf-16"
    else:
        try:
            raw.decode("utf-8")
            encoding = "utf-8"
        except UnicodeDecodeError:
            encoding = "latin-1"

    text = raw.decode(encoding, errors="replace")
    crlf_count = text.count("\r\n")
    lf_count = text.count("\n") - crlf_count
    if crlf_count > 0 and lf_count == 0:
        line_ending = "CRLF"
    elif lf_count > 0 and crlf_count == 0:
        line_ending = "LF"
    elif crlf_count > 0 and lf_count > 0:
        line_ending = "MIXED"
    else:
        line_ending = "NONE"

    delimiter = None
    has_header = None
    try:
        dialect = csv.Sniffer().sniff(text, delimiters=",;\t|")
        delimiter = dialect.delimiter
        has_header = bool(csv.Sniffer().has_header(text))
    except csv.Error:
        first_line = text.splitlines()[0] if text.splitlines() else ""
        counts = {sep: first_line.count(sep) for sep in (",", ";", "\t", "|")}
        best_sep, best_cnt = max(counts.items(), key=lambda kv: kv[1])
        if best_cnt > 0:
            delimiter = best_sep

    return {
        "encoding": encoding,
        "bom": bom,
        "line_ending": line_ending,
        "delimiter": delimiter,
        "sniffer_has_header": has_header,
    }


def audit_file(path: Path, base_dir: Path | None = None) -> dict[str, Any]:
    """Perform a non-destructive file-level audit on a single file."""
    rel_path = str(path.relative_to(base_dir)).replace("\\", "/") if base_dir else path.name
    stat = path.stat()
    ext = path.suffix.lower()
    record: dict[str, Any] = {
        "file_name": path.name,
        "relative_path": rel_path,
        "format": ext.lstrip(".") or "unknown",
        "size_bytes": stat.st_size,
        "size_mb": round(stat.st_size / (1024 * 1024), 4),
        "sha256": compute_sha256(path),
        "encoding": None,
        "bom": None,
        "line_ending": None,
        "delimiter": None,
        "sheet_names": None,
        "sheet_profiles": None,
        "row_count": None,
        "column_count": None,
        "columns": None,
        "read_errors": [],
    }

    if ext in {".csv", ".tsv", ".txt"}:
        meta = detect_text_encoding_and_delimiter(path)
        record.update(
            {
                "encoding": meta["encoding"],
                "bom": meta["bom"],
                "line_ending": meta["line_ending"],
                "delimiter": meta["delimiter"],
            }
        )
        if ext in {".csv", ".tsv"}:
            try:
                sep = meta["delimiter"] or ("," if ext == ".csv" else "\t")
                df = pd.read_csv(
                    path,
                    sep=sep,
                    encoding=meta["encoding"],
                    dtype=str,
                    keep_default_na=False,
                )
                record["row_count"] = int(len(df))
                record["column_count"] = int(len(df.columns))
                record["columns"] = [str(c) for c in df.columns]
            except Exception as exc:  # noqa: BLE001
                record["read_errors"].append(f"{type(exc).__name__}: {exc}")
    elif ext in {".xlsx", ".xlsm"}:
        try:
            wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
            sheet_names = list(wb.sheetnames)
            sheet_profiles: list[dict[str, Any]] = []
            total_rows = 0
            first_cols: list[str] | None = None
            for sname in sheet_names:
                ws = wb[sname]
                rows_iter = ws.iter_rows(values_only=True)
                header = next(rows_iter, None)
                cols = [str(c) if c is not None else "" for c in (header or ())]
                row_count = sum(1 for _ in rows_iter)
                if first_cols is None:
                    first_cols = cols
                total_rows += row_count
                sheet_profiles.append(
                    {
                        "sheet_name": sname,
                        "row_count": int(row_count),
                        "column_count": int(len(cols)),
                        "columns": cols,
                    }
                )
            wb.close()
            record["sheet_names"] = sheet_names
            record["sheet_profiles"] = sheet_profiles
            record["row_count"] = int(total_rows)
            record["column_count"] = int(len(first_cols or []))
            record["columns"] = first_cols
        except Exception as exc:  # noqa: BLE001
            record["read_errors"].append(f"{type(exc).__name__}: {exc}")
    elif ext in {".md", ".json"}:
        meta = detect_text_encoding_and_delimiter(path)
        record["encoding"] = meta["encoding"]
        record["bom"] = meta["bom"]
        record["line_ending"] = meta["line_ending"]

    return record


def audit_directory(directory: Path, dataset_role: str = "primary") -> dict[str, Any]:
    """Audit all files in a directory and detect duplicate files by SHA-256."""
    files = sorted(
        (p for p in directory.rglob("*") if p.is_file()),
        key=lambda p: str(p.relative_to(directory)).replace("\\", "/"),
    )
    records = [audit_file(p, base_dir=directory) for p in files]

    by_hash: dict[str, list[str]] = defaultdict(list)
    for rec in records:
        by_hash[rec["sha256"]].append(rec["relative_path"])

    duplicate_groups = [
        {"sha256": digest, "files": sorted(paths)}
        for digest, paths in sorted(by_hash.items())
        if len(paths) > 1
    ]

    return {
        "dataset_role": dataset_role,
        "directory": str(directory).replace("\\", "/"),
        "file_count": len(records),
        "total_size_bytes": int(sum(r["size_bytes"] for r in records)),
        "duplicate_file_groups": duplicate_groups,
        "has_read_errors": any(bool(r["read_errors"]) for r in records),
        "files": records,
    }
