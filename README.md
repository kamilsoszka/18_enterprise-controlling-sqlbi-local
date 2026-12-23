# Enterprise Financial Controlling & SQLBI Local-First Lab

[![DuckDB](https://img.shields.io/badge/Engine-DuckDB_%26_Parquet-FFF000?logo=duckdb&logoColor=black)](https://duckdb.org/)
[![Power BI](https://img.shields.io/badge/Power_BI-PBIP_(TMDL_%2B_PBIR)-F2C811?logo=powerbi&logoColor=black)](https://powerbi.microsoft.com/)
[![Tabular Editor](https://img.shields.io/badge/CI-Tabular_Editor_2_BPA-0078D4)](https://tabulareditor.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

A **100% offline, cloud-free** Enterprise BI and Financial Controlling lab built to implement **SQLBI Data Modeling & DAX** patterns—without requiring an active Microsoft Fabric or Power BI Service tenant.

## TL;DR

- **Problem:** practicing enterprise controlling patterns (mixed-granularity actuals vs. budget, multi-currency FX conversion, sign-aware P&L, calculation groups) and automated TMDL/BPA governance typically requires paid cloud capacity and manual Desktop checks.
- **Solution:** deterministic DuckDB generator -> 6 Gold Parquet star-schema tables -> source-controlled Power BI Project (`Controlling.pbip`: plain-text `TMDL` + `PBIR`) -> dual-OS GitHub Actions CI (`ubuntu-latest` for `ruff` + `pytest`/DuckDB contracts and Gold Parquet generation; `windows-latest` for **Tabular Editor 2 Portable** BPA validation).
- **Result:** 50,000 multi-currency daily ledger entries (`fact_actuals`) reconciled against monthly PLN budgets (`fact_budget`) via `TREATAS` with no bidirectional `*:*` relationships, validated automatically on every push.
- **What is unique:** zero-cloud CI/CD combining Python financial invariants, automated Gold Parquet artifact steps, and Windows-based Tabular Editor 2 CLI governance over plain-text TMDL.

---

## Architecture Overview

```mermaid
flowchart LR
    Gen["data_engine/generate_controlling_data.py<br/>DuckDB In-Memory Generator"] --> Gold[("Gold Parquet Layer<br/>6 Star-Schema Tables")]
    Gold --> Tests["tests/test_data_contracts.py<br/>pytest + DuckDB + ruff<br/>(ubuntu-latest)"]
    Gold --> PBIP["semantic_model/Controlling.pbip<br/>TMDL + PBIR (Local VertiPaq)"]
    PBIP --> TE2["Tabular Editor 2 Portable CLI<br/>BPA Validation<br/>(windows-latest)"]
```

---

## Key SQLBI & Financial Controlling Patterns

1. **Mixed-Granularity Star Schema ([`ADR-001`](docs/ADR_001_Mixed_Granularity_Budget.md)):**
   Daily multi-currency ledger actuals (`fact_actuals`, **50k entries**) reconciled against monthly PLN budgets (`fact_budget`, keyed at `YYYYMM01`) using **`TREATAS`** virtual relationships—avoiding ambiguous bidirectional `*:*` filtering.
2. **Dynamic Multi-Currency Conversion (`SUMX` + `LOOKUPVALUE`):**
   Transactional conversion (`EUR`, `USD`, `PLN`) evaluated against daily exchange rates (`fact_fx_rates`) inside the semantic layer; generator-side FX logic (`pln_exchange_rate`) resides in `data_engine/generate_controlling_data.py`.
3. **Sign-Aware P&L Hierarchy:**
   Unified Profit & Loss reporting (`Gross Revenue`, `COGS`, `OPEX`, `EBITDA`, `EBIT`, `Net Income`) driven by `dim_account[sign_multiplier]`, avoiding hardcoded account branching in measures.
4. **DAX Calculation Groups:**
   Included in the `Controlling.pbip` TMDL semantic model to standardize reusable reporting calculations without duplicating base measures.

---

## CI/CD & Quality Gates (Zero-Cloud)

Dual-OS GitHub Actions pipeline running on every push:

| Job | Runner | What it verifies | What it does NOT verify |
|---|---|---|---|
| **Data & Contracts** | `ubuntu-latest` | `ruff` linting, Gold Parquet generation, `pytest` + DuckDB checks on referential integrity, monthly budget grain (`YYYYMM01`), and base FX rate invariants | Live Power BI Desktop refresh or VertiPaq compression/memory footprint |
| **Semantic Governance** | `windows-latest` | Downloads **Tabular Editor 2 Portable** CLI and runs BPA rules against plain-text `TMDL` | Runtime DAX evaluation results inside VertiPaq or visual PBIR rendering |

---

## Repository Structure

```text
18_enterprise-controlling-sqlbi-local/
|-- .github/
|   +-- workflows/                          # Dual-OS CI (Gold Parquet, pytest, ruff, TE2 Portable BPA)
|-- data_engine/
|   +-- generate_controlling_data.py        # Deterministic DuckDB generator (6 star-schema Parquet tables)
|-- docs/
|   +-- ADR_001_Mixed_Granularity_Budget.md # ADR justifying mixed-granularity budget modeling
|-- semantic_model/                         # Controlling.pbip (TMDL semantic model + PBIR definitions)
|-- tests/
|   +-- test_data_contracts.py              # Schema, grain, and financial invariant tests
|-- LICENSE                                 # MIT License
|-- README.md
+-- requirements.txt
```

---

## How to Reproduce Locally

```bash
git clone https://github.com/kamilsoszka/18_enterprise-controlling-sqlbi-local.git
cd 18_enterprise-controlling-sqlbi-local
pip install -r requirements.txt

# 1. Generate Gold Parquet tables
python data_engine/generate_controlling_data.py

# 2. Run data contracts & linting
pytest tests/ -v
ruff check .
```

To inspect the semantic model and report, open `semantic_model/Controlling.pbip` in **Power BI Desktop** (with PBIP TMDL & PBIR features enabled) and refresh against the generated Parquet output.

---

## Known Limitations

Ordered by analytical and engineering weight:

- **Row-by-row FX conversion cost at scale:** `SUMX` + `LOOKUPVALUE` over `fact_actuals` is clear and accurate at lab scale (50k entries), but does not implement high-scale SQLBI currency-conversion optimization (iterating over distinct `(currency, date)` combinations or pre-computing converted amounts upstream).
- **No daily budget allocation:** `fact_budget` sits at monthly grain (`YYYYMM01`); filtering to individual mid-month dates via `TREATAS` requires explicit policy handling to avoid misleading Actual vs. Budget comparisons.
- **No runtime DAX regression tests in CI:** Tabular Editor 2 CLI validates TMDL structure and BPA rules, not evaluated measure values inside a live VertiPaq engine.
- **Synthetic dataset:** generated deterministically via DuckDB; real ERP edge cases (late-arriving postings, restatements, irregular FX calendars) are bounded by the generator logic.
- **Local-only deployment:** no Microsoft Fabric workspace, Direct Lake, or Power BI Service publishing (intentional design choice for zero-cloud execution).

---

## License

MIT License — see [LICENSE](LICENSE).
