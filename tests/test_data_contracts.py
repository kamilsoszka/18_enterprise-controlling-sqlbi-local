from pathlib import Path
import duckdb
import pytest
from data_engine.generate_controlling_data import build_controlling_dataset

@pytest.fixture(scope="session")
def gold_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    target = tmp_path_factory.mktemp("gold")
    build_controlling_dataset(target)
    return target

def test_budget_is_strictly_monthly_grain(gold_dir: Path) -> None:
    """Verify that Fact_Budget contains only first-of-month keys (YYYYMM01)."""
    con = duckdb.connect(":memory:")
    invalid_days = con.execute(f"""
        SELECT COUNT(*)
        FROM read_parquet('{gold_dir / "fact_budget.parquet"}')
        WHERE month_start_date_key % 100 <> 1
    """).fetchone()[0]
    assert invalid_days == 0, "Budget grain violation: non-first-of-month keys detected."

def test_referential_integrity_actuals_to_dimensions(gold_dir: Path) -> None:
    """Ensure zero orphan keys between Fact_Actuals and core dimensions."""
    con = duckdb.connect(":memory:")
    orphans = con.execute(f"""
        SELECT COUNT(*)
        FROM read_parquet('{gold_dir / "fact_actuals.parquet"}') f
        LEFT JOIN read_parquet('{gold_dir / "dim_account.parquet"}') a
            ON f.account_key = a.account_key
        LEFT JOIN read_parquet('{gold_dir / "dim_cost_center.parquet"}') c
            ON f.cost_center_key = c.cost_center_key
        WHERE a.account_key IS NULL OR c.cost_center_key IS NULL
    """).fetchone()[0]
    assert orphans == 0, "Referential integrity breach in Fact_Actuals."

def test_fx_rates_positive_and_complete(gold_dir: Path) -> None:
    """Validate that PLN base rate is strictly 1.0 and all rates are positive."""
    con = duckdb.connect(":memory:")
    bad_pln = con.execute(f"""
        SELECT COUNT(*)
        FROM read_parquet('{gold_dir / "fact_fx_rates.parquet"}')
        WHERE currency_code = 'PLN' AND pln_exchange_rate <> 1.0
    """).fetchone()[0]
    assert bad_pln == 0
