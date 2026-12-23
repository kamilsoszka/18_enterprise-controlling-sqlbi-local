# Enterprise Financial Controlling & SQLBI Local-First Lab

A **100% offline, cloud-free** Enterprise BI & Data Engineering lab built to master **SQLBI Data Modeling & DAX** patterns alongside **Executive Financial Controlling** requirements—without requiring an active Microsoft Fabric / Power BI Service tenant.

## Architecture Overview

```text
[DuckDB In-Memory Engine] ──> [Parquet Gold Layer] ──> [Power BI PBIP (TMDL + PBIR)]
         │                                                        │
   Pytest Contracts                                   Tabular Editor 2 CLI (BPA)
   (GitHub Actions)                                        (GitHub Actions)
```

### Key SQLBI & Controlling Patterns Implemented
1. **Mixed-Granularity Star Schema (`ADR-001`):** Daily multi-currency ledger actuals (`fact_actuals`, 50k entries) reconciled against monthly PLN budgets (`fact_budget`) via `TREATAS` virtual relationships—avoiding bidirectional `*:*` ambiguity.
2. **Dynamic Currency Conversion (`SUMX` + `LOOKUPVALUE`):** Transactional conversion (`EUR`, `USD`, `PLN`) evaluated at daily exchange rates (`fact_fx_rates`) inside the semantic layer.
3. **Sign-Aware P&L Hierarchy:** Unified Profit & Loss reporting (`Gross Revenue`, `COGS`, `OPEX`, `EBITDA`, `EBIT`, `Net Income`) driven by `dim_account[sign_multiplier]`.
4. **Zero-Cloud CI/CD Quality Gates:**
   - **Data Contracts (`ubuntu-latest`):** `ruff` linting + `pytest` & `DuckDB` validation of referential integrity, monthly budget grain (`YYYYMM01`), and base FX rate invariants.
   - **Semantic Model Governance (`windows-latest`):** Automated download of **Tabular Editor 2 Portable** validating the plain-text `TMDL` model on every push.

## Repository Structure
- `data_engine/generate_controlling_data.py` — Deterministic DuckDB generator producing 6 star-schema Parquet tables.
- `tests/test_data_contracts.py` — Automated schema, grain, and financial invariant tests.
- `semantic_model/` — Source-controlled Power BI Project (`Controlling.pbip`) with `TMDL` semantic model and `PBIR` report definitions.
- `docs/ADR_001_Mixed_Granularity_Budget.md` — Architecture Decision Record justifying the mixed-granularity modeling strategy.
