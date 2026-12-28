# Dataset Inventory — RapidoPulse Phase 0

## 1. Purpose

This inventory documents every raw source file acquired for Phase 0 discovery, profiling, and comparative evaluation. Raw files are kept strictly immutable under `data/raw/` (excluded from Git via `.gitignore`) and segregated by role (`primary/` vs `secondary/`). The primary and secondary datasets are **never combined**.

## 2. File-Level Inventory

Machine-readable export: [`artifacts/file_inventory.csv`](artifacts/file_inventory.csv)  
Integrity manifest: [`artifacts/raw_integrity_manifest.json`](artifacts/raw_integrity_manifest.json)

| Dataset Role | File Name | Relative Path (`data/raw/`) | Format | Size (Bytes) | Size (MB) | Verified Data Rows | Columns | Encoding / Delimiter / Line Ending | Sheets | Read Errors | SHA-256 Checksum |
|---|---|---|---|---:|---:|---:|---:|---|---|---|---|
| **Primary** | `rides_data.csv` | `primary/rides_data.csv` | CSV | 6,998,303 | 6.6741 | 50,000 | 13 | UTF-8 (no BOM) / `,` / CRLF | N/A | None | `3e544687a007a46d0ed9f1d2b2916ecadca99e65088c8c6f4d895e1302e4a777` |
| **Secondary Reference** | `Sheet_1 (Bookings Data).xlsx` | `secondary/Sheet_1 (Bookings Data).xlsx` | XLSX | 12,302,785 | 11.7329 | 71,201 non-empty (103,024 XML allocated in `July`) | 20 populated (+1 blank trailing col in XML) | OpenXML Binary | `July`, `Sheet1`, `Sheet2` | None | `e9df490fa8d90d83c327babef7010133ad52af8c23444c001d3666ccdea87530` |
| **Secondary Docs** | `README.md` | `secondary/README.md` | Markdown | 4,213 | 0.0040 | N/A | N/A | UTF-8 (no BOM) / N/A / LF | N/A | None | `17f030386001f1385723d7ebea81b439dace9d1badff311f26c59ee09f8e3e83` |

## 3. Primary Dataset Verification vs Published Claims

| Attribute | Published Kaggle Description | Empirically Verified Result | Status |
|---|---|---|---|
| File count | Single tabular dataset | 1 file (`rides_data.csv`) | Verified |
| File size | 6,998,303 bytes (API `totalBytes`) | 6,998,303 bytes | Exact match |
| Row count | Approximately 50,000 rows | **50,000** data rows (50,001 lines incl. header) | Exact match |
| Column count | 13 columns | **13** columns | Exact match |
| Reporting window | "60 days prior to the current date, covering approximately two months" | **61 distinct calendar dates** (`2024-06-17` to `2024-08-16`) | Minor discrepancy (+1 boundary day) |
| Time format | `HH:MM:SS` | `HH:MM:SS.ffffff` (all 50,000 rows carry fractional microseconds) | Discrepancy |
| Readability / Corruption | N/A | 0 read errors, 0 duplicate files, valid UTF-8 CSV | Verified |

## 4. Secondary Workbook Sheet-Level Breakdown (Isolated Inspection)

| Sheet Name | Role | XML Row Range (excl. header) | Non-Empty Data Rows | Trailing Blank XML Rows | Column Count | Notes |
|---|---|---:|---:|---:|---:|---|
| `July` | Main bookings table | 103,024 | **71,201** | **31,823** | 20 populated (+1 trailing blank col) | Rows 2–71,202 populated; rows 71,203–103,025 completely blank |
| `Sheet1` | Helper calculation sheet | 999 | Helper table | — | 9 | Contains `AVERAGEIF`/`COUNTIF` summary confirming 71,201 rows |
| `Sheet2` | Icon lookup sheet | 999 | 7 icon mappings | — | 2 | Maps 7 vehicle types to Flaticon PNG URLs |

## 5. Duplicate Files & Raw Integrity Check

- **Duplicate files in `data/raw/primary/`**: `0` duplicate groups.
- **Duplicate files in `data/raw/secondary/`**: `0` duplicate groups.
- **Immutability verification**: Verified pre- and post-audit via `rapidopulse.validation.integrity.verify_raw_immutability` (`is_intact = true`, 3/3 raw files unmodified).
- **Redistribution policy**: `data/` is gitignored; raw datasets are not committed to version control.
