from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd


def test_net_sales_query_runs() -> None:
    db_path = Path("db/sales_demo.sqlite")
    if not db_path.exists():
        # Skip-like behavior without pytest dependency for decorators.
        return

    sql = """
SELECT ROUND(SUM((quantity - returned_qty) * (unit_price * (1 - discount_pct))), 2) AS net_sales
FROM orders;
"""
    with sqlite3.connect(db_path) as conn:
        df = pd.read_sql_query(sql, conn)

    assert "net_sales" in df.columns
    assert len(df) == 1


def test_monthly_trend_query_runs() -> None:
    db_path = Path("db/sales_demo.sqlite")
    if not db_path.exists():
        return

    sql = """
SELECT strftime('%Y-%m', order_date) AS month,
       ROUND(SUM((quantity - returned_qty) * (unit_price * (1 - discount_pct))), 2) AS net_sales
FROM orders
GROUP BY month
ORDER BY month;
"""
    with sqlite3.connect(db_path) as conn:
        df = pd.read_sql_query(sql, conn)

    assert "month" in df.columns
    assert "net_sales" in df.columns
