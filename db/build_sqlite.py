from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

import pandas as pd


def load_csv_table(conn: sqlite3.Connection, csv_path: Path, table_name: str) -> int:
    df = pd.read_csv(csv_path)
    df.to_sql(table_name, conn, if_exists="replace", index=False)
    return len(df)


def apply_schema(conn: sqlite3.Connection, schema_path: Path) -> None:
    schema_sql = schema_path.read_text(encoding="utf-8")
    conn.executescript(schema_sql)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build SQLite database from generated sales CSV files.")
    parser.add_argument("--input-dir", default="data/output", help="Directory containing generated CSV files.")
    parser.add_argument("--db-path", default="db/sales_demo.sqlite", help="Output SQLite database path.")
    parser.add_argument("--schema", default="db/schema.sql", help="Schema SQL file.")
    args = parser.parse_args()

    input_dir = Path(args.input_dir)
    db_path = Path(args.db_path)
    schema_path = Path(args.schema)

    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        apply_schema(conn, schema_path)

        counts = {}
        for table in ("customers", "products", "reps", "orders"):
            csv_path = input_dir / f"{table}.csv"
            if not csv_path.exists():
                raise FileNotFoundError(f"Missing CSV for table '{table}': {csv_path}")
            counts[table] = load_csv_table(conn, csv_path, table)

        apply_schema(conn, schema_path)

        print("SQLite build completed:")
        for table, count in counts.items():
            print(f"- {table}: {count} rows")
        print(f"- database: {db_path}")


if __name__ == "__main__":
    main()
