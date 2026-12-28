# RapidoPulse — Phase 0 Audit Methodology

## Core Audit Principles

1. **Zero Raw Data Mutation**: All source datasets under `data/raw/` are treated as read-only immutable inputs and verified via SHA-256 checksums before and after profiling.
2. **Strict Source Isolation**: The primary Kaggle dataset (`data/raw/primary/`) and the secondary GitHub reference workbook (`data/raw/secondary/`) are audited in separate pipelines and never joined, merged, or appended.
3. **Dual-View Parsing**: Tabular files are loaded twice—once as raw untouched strings (`dtype=str, keep_default_na=False`) to expose literal null tokens (`"nan"`, `"null"`, `"NA"`, empty strings) and IEEE 754 serialization artifacts, and once with type inference for numeric/statistical profiling.
4. **Evidence-First Governance**: Anomalies are documented with exact row counts, statistical tests, and proposed staging treatments rather than silently deleted.
5. **Deterministic Outputs**: All JSON and CSV artifacts are exported with sorted keys, normalized paths, and LF line endings so repeated runs produce byte-identical outputs.
