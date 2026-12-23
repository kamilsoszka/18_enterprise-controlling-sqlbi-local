# ADR-001: Modeling Mixed-Granularity Financial Facts (Daily Actuals vs. Monthly Budget)

**Status:** Accepted  
**Date:** 2026-12-23  
**Author:** Kamil Soszka, PhD  
**Domain:** Enterprise Financial Controlling & SQLBI Semantic Modeling  

## 1. Context & Problem Statement
In enterprise financial controlling, general ledger actuals (`fact_actuals`) are recorded at a **daily transaction grain** in multiple transactional currencies (`PLN`, `EUR`, `USD`), whereas approved budgets (`fact_budget`) are planned at a **monthly Cost Center & Account grain** in the reporting currency (`PLN`).

Connecting `fact_budget` directly to `dim_date` via a standard `1:*` relationship is invalid because `month_start_date_key` is not unique in `dim_date`.

## 2. Considered Options
1. **Budget Allocation to Daily Grain in ETL:** Dividing monthly budget values by calendar/working days in DuckDB/PySpark to create synthetic daily rows.
   - *Rejected:* Distorts daily variance tracking when actual expenses occur in lump sums (e.g., monthly payroll or cloud invoices) and inflates fact table size 30x unnecessarily.
2. **Bidirectional Many-to-Many Relationship (`*:*`) on `year_month`:** Linking `dim_date` and `fact_budget` directly on the month column.
   - *Rejected:* Introduces ambiguous filter propagation paths in VertiPaq and violates SQLBI star-schema best practices.
3. **Disconnected Date Grain with Virtual Relationship (`TREATAS`) [Selected]:** Keeping `fact_budget` linked via `1:*` to shared dimensions (`dim_account`, `dim_cost_center`) while propagating date filters from `dim_date[month_start_date]` using `TREATAS` in DAX.

## 3. Decision & DAX Implementation
We decouple `fact_budget` from `dim_date` and propagate monthly filter context dynamically:

```dax
Budget PLN Unsigned = 
VAR SelectedMonthKeys =
    SELECTCOLUMNS (
        VALUES ( dim_date[month_start_date] ),
        "MonthKey", YEAR ( dim_date[month_start_date] ) * 10000 + MONTH ( dim_date[month_start_date] ) * 100 + 1
    )
RETURN
    CALCULATE (
        SUM ( fact_budget[budget_amount_pln] ),
        TREATAS ( SelectedMonthKeys, fact_budget[month_start_date_key] )
    )
```

## 4. Consequences
- **Positive:** Preserves exact financial auditability at the monthly planning grain without synthetic daily proration; keeps the VertiPaq model strictly unidirectional (`1:*`).
- **Trade-off:** Filtering at the individual day level (`full_date`) displays the full monthly budget for that day's month—documented explicitly in report tooltips and executive P&L views.
