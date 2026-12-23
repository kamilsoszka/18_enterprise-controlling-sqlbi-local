from pathlib import Path
import duckdb

OUTPUT_DIR = Path("data/gold")

def build_controlling_dataset(output_dir: Path = OUTPUT_DIR) -> None:
    """Generate a synthetic enterprise controlling star schema in Parquet format."""
    output_dir.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(database=":memory:")

    # 1. Dimension: Date (2024-01-01 to 2026-12-31)
    con.execute(f"""
        COPY (
            SELECT
                CAST(strftime(d, '%Y%m%d') AS INTEGER) AS date_key,
                CAST(d AS DATE) AS full_date,
                EXTRACT(YEAR FROM d) AS calendar_year,
                EXTRACT(QUARTER FROM d) AS calendar_quarter,
                EXTRACT(MONTH FROM d) AS month_number,
                strftime(d, '%Y-%m') AS year_month,
                CAST(date_trunc('month', d) AS DATE) AS month_start_date,
                strftime(d, '%b %Y') AS month_year_label
            FROM generate_series(DATE '2024-01-01', DATE '2026-12-31', INTERVAL 1 DAY) AS t(d)
        ) TO '{output_dir / "dim_date.parquet"}' (FORMAT PARQUET);
    """)

    # 2. Dimension: Chart of Accounts (P&L Hierarchy with Sign Convention)
    con.execute(f"""
        COPY (
            SELECT * FROM (VALUES
                ('4000', 'Product Revenue', 'Gross Revenue', 'EBITDA', 1, 1),
                ('4100', 'Consulting & Advisory Revenue', 'Gross Revenue', 'EBITDA', 1, 2),
                ('5000', 'Direct Cloud & Infrastructure Costs', 'COGS', 'EBITDA', -1, 3),
                ('5100', 'Subcontractor Delivery Costs', 'COGS', 'EBITDA', -1, 4),
                ('6000', 'R&D and Data Engineering Payroll', 'OPEX', 'EBITDA', -1, 5),
                ('6100', 'Sales & Marketing Expenses', 'OPEX', 'EBITDA', -1, 6),
                ('6200', 'General & Administrative (G&A)', 'OPEX', 'EBITDA', -1, 7),
                ('7000', 'Depreciation & Amortization', 'D&A', 'EBIT', -1, 8),
                ('8000', 'Corporate Income Tax', 'Tax', 'Net Income', -1, 9)
            ) AS t(account_key, account_name, account_group, pnl_subtotal, sign_multiplier, sort_order)
        ) TO '{output_dir / "dim_account.parquet"}' (FORMAT PARQUET);
    """)

    # 3. Dimension: Cost Centers (MPK)
    con.execute(f"""
        COPY (
            SELECT * FROM (VALUES
                ('CC-100', 'Enterprise Data & AI', 'Technology', 'VP Engineering'),
                ('CC-200', 'Cloud Platform & FinOps', 'Technology', 'VP Engineering'),
                ('CC-300', 'DACH & CEE Sales', 'Commercial', 'Chief Revenue Officer'),
                ('CC-400', 'Strategic Controlling & FP&A', 'Finance', 'CFO'),
                ('CC-500', 'Executive & Legal', 'Corporate', 'CEO')
            ) AS t(cost_center_key, cost_center_name, division, executive_owner)
        ) TO '{output_dir / "dim_cost_center.parquet"}' (FORMAT PARQUET);
    """)

    # 4. Fact: FX Rates (Daily PLN base rates)
    con.execute(f"""
        COPY (
            SELECT
                CAST(strftime(d, '%Y%m%d') AS INTEGER) AS date_key,
                curr.currency_code,
                CASE
                    WHEN curr.currency_code = 'PLN' THEN 1.0000
                    ELSE ROUND(curr.base_rate + 0.08 * SIN(EXTRACT(DOY FROM d) / 30.0), 4)
                END AS pln_exchange_rate
            FROM generate_series(DATE '2024-01-01', DATE '2026-12-31', INTERVAL 1 DAY) AS t(d)
            CROSS JOIN (VALUES
                ('PLN', 1.0000),
                ('EUR', 4.3000),
                ('USD', 4.0000)
            ) AS curr(currency_code, base_rate)
        ) TO '{output_dir / "fact_fx_rates.parquet"}' (FORMAT PARQUET);
    """)


    # 5. Fact: Actuals (Daily grain, transactional currency, 50,000 ledger entries)
    con.execute(f"""
        COPY (
            WITH seq AS (
                SELECT range AS tx_id FROM range(1, 50001)
            )
            SELECT
                tx_id AS ledger_entry_id,
                CAST(strftime(DATE '2024-01-01' + CAST((tx_id * 17) % 1095 AS INTEGER), '%Y%m%d') AS INTEGER) AS date_key,
                CASE (tx_id % 9)
                    WHEN 0 THEN '4000' WHEN 1 THEN '4100' WHEN 2 THEN '5000'
                    WHEN 3 THEN '5100' WHEN 4 THEN '6000' WHEN 5 THEN '6100'
                    WHEN 6 THEN '6200' WHEN 7 THEN '7000' ELSE '8000'
                END AS account_key,
                CASE (tx_id % 5)
                    WHEN 0 THEN 'CC-100' WHEN 1 THEN 'CC-200' WHEN 2 THEN 'CC-300'
                    WHEN 3 THEN 'CC-400' ELSE 'CC-500'
                END AS cost_center_key,
                CASE (tx_id % 3)
                    WHEN 0 THEN 'PLN' WHEN 1 THEN 'EUR' ELSE 'USD'
                END AS currency_code,
                ROUND(1500.0 + ((tx_id * 31) % 25000) * 1.15, 2) AS amount_local
            FROM seq
        ) TO '{output_dir / "fact_actuals.parquet"}' (FORMAT PARQUET);
    """)

    # 6. Fact: Budget (Monthly grain - mixed granularity challenge for DAX modeling!)
    con.execute(f"""
        COPY (
            SELECT
                CAST(strftime(m, '%Y%m01') AS INTEGER) AS month_start_date_key,
                a.account_key,
                c.cost_center_key,
                ROUND(180000.0 + (HASH(a.account_key, c.cost_center_key, m) % 90000), 2) AS budget_amount_pln
            FROM generate_series(DATE '2024-01-01', DATE '2026-12-01', INTERVAL 1 MONTH) AS t(m)
            CROSS JOIN (VALUES ('4000'),('4100'),('5000'),('5100'),('6000'),('6100'),('6200'),('7000'),('8000')) AS a(account_key)
            CROSS JOIN (VALUES ('CC-100'),('CC-200'),('CC-300'),('CC-400'),('CC-500')) AS c(cost_center_key)
        ) TO '{output_dir / "fact_budget.parquet"}' (FORMAT PARQUET);
    """)

    con.close()
    print(f"Successfully generated 6 Parquet tables in {output_dir.resolve()}")

if __name__ == "__main__":
    build_controlling_dataset()
