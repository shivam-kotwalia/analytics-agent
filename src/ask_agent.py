from __future__ import annotations
import argparse
import os
import sqlite3
from pathlib import Path
import pandas as pd
from dotenv import load_dotenv
from report_builder import build_insight_report, format_report_markdown


DEFAULT_DB = "db/sales_demo.sqlite"
DEFAULT_CONTEXT_FILE = "context/business_context.md"


def read_context(path: str) -> str:
    context_path = Path(path)
    if not context_path.exists():
        return ""
    return context_path.read_text(encoding="utf-8")


def is_read_only_sql(sql: str) -> bool:
    forbidden = ["insert", "update", "delete", "drop", "alter", "create", "replace", "truncate", "attach"]
    clean = sql.strip().lower()
    return clean.startswith("select") and not any(word in clean for word in forbidden)


def heuristic_sql(question: str) -> str:
    q = question.lower()

    if "region" in q and "sales" in q:
        return """
SELECT c.region,
       ROUND(SUM(o.quantity * o.unit_price * (1 - o.discount_pct) - o.returned_qty * o.unit_price), 2) AS net_sales
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
GROUP BY c.region
ORDER BY net_sales DESC;
""".strip()

    if "category" in q or "product" in q:
        return """
SELECT p.category,
       ROUND(SUM(o.quantity * o.unit_price * (1 - o.discount_pct)), 2) AS gross_sales,
       ROUND(SUM((o.quantity - o.returned_qty) * (o.unit_price * (1 - o.discount_pct))), 2) AS net_sales
FROM orders o
JOIN products p ON o.product_id = p.product_id
GROUP BY p.category
ORDER BY net_sales DESC;
""".strip()

    if "month" in q or "trend" in q or "time" in q:
        return """
SELECT strftime('%Y-%m', o.order_date) AS month,
       ROUND(SUM((o.quantity - o.returned_qty) * (o.unit_price * (1 - o.discount_pct))), 2) AS net_sales
FROM orders o
GROUP BY month
ORDER BY month;
""".strip()

    return """
SELECT channel,
       COUNT(*) AS orders,
       ROUND(SUM((quantity - returned_qty) * (unit_price * (1 - discount_pct))), 2) AS net_sales,
       ROUND(AVG((quantity - returned_qty) * (unit_price * (1 - discount_pct))), 2) AS avg_order_value
FROM orders
GROUP BY channel
ORDER BY net_sales DESC;
""".strip()


def generate_sql(question: str, context: str) -> str:
    # Local fallback mode for workshop reliability. If an API key is available,
    # this can be extended with LLM-based SQL generation.
    _ = context
    return heuristic_sql(question)


def run_query(db_path: str, sql: str) -> pd.DataFrame:
    with sqlite3.connect(db_path) as conn:
        return pd.read_sql_query(sql, conn)


def main() -> None:
    load_dotenv()

    parser = argparse.ArgumentParser(description="Ask business questions to the sales SQLite dataset.")
    parser.add_argument("--db", default=DEFAULT_DB, help="Path to SQLite database")
    parser.add_argument("--context", default=DEFAULT_CONTEXT_FILE, help="Business context markdown file")
    parser.add_argument("--question", required=True, help="Natural language business question")
    parser.add_argument("--limit", type=int, default=20, help="Display row limit")
    args = parser.parse_args()

    if not Path(args.db).exists():
        raise FileNotFoundError(f"Database not found: {args.db}")

    context = read_context(args.context)
    sql = generate_sql(args.question, context)

    if not is_read_only_sql(sql):
        raise ValueError("Generated SQL is not read-only. Aborting for safety.")

    df = run_query(args.db, sql)
    report = build_insight_report(df, args.question)

    print("=== Generated SQL ===")
    print(sql)
    print("\n=== Insight Report ===")
    print(format_report_markdown(report))
    print("\n=== Query Result Preview ===")
    print(df.head(args.limit).to_string(index=False))


if __name__ == "__main__":
    main()
