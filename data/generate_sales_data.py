from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml
from faker import Faker


@dataclass
class Config:
    seed: int
    rows: int
    start_date: str
    end_date: str
    regions: list[str]
    channels: list[str]
    segments: list[str]
    categories: dict[str, list[str]]


def load_config(config_path: Path) -> Config:
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    return Config(
        seed=int(raw["seed"]),
        rows=int(raw["rows"]),
        start_date=str(raw["start_date"]),
        end_date=str(raw["end_date"]),
        regions=list(raw["regions"]),
        channels=list(raw["channels"]),
        segments=list(raw["segments"]),
        categories=dict(raw["categories"]),
    )


def build_products(cfg: Config, rng: np.random.Generator) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    product_counter = 1
    for category, subs in cfg.categories.items():
        for sub in subs:
            for variant in range(1, 9):
                base_price = float(rng.uniform(15, 1200))
                cost_ratio = float(rng.uniform(0.45, 0.78))
                rows.append(
                    {
                        "product_id": f"P{product_counter:04d}",
                        "product_name": f"{sub} Item {variant}",
                        "category": category,
                        "subcategory": sub,
                        "unit_price": round(base_price, 2),
                        "unit_cost": round(base_price * cost_ratio, 2),
                    }
                )
                product_counter += 1
    return pd.DataFrame(rows)


def build_customers(cfg: Config, faker: Faker, rng: np.random.Generator) -> pd.DataFrame:
    n_customers = max(5000, cfg.rows // 20)
    signup_days = pd.date_range("2021-01-01", cfg.end_date, freq="D")

    rows = []
    for i in range(1, n_customers + 1):
        rows.append(
            {
                "customer_id": f"C{i:06d}",
                "customer_name": faker.company(),
                "segment": rng.choice(cfg.segments, p=[0.55, 0.3, 0.15]),
                "region": rng.choice(cfg.regions),
                "signup_date": str(pd.Timestamp(rng.choice(signup_days)).date()),
                "is_active": int(rng.random() > 0.08),
            }
        )
    return pd.DataFrame(rows)


def build_reps(cfg: Config, faker: Faker, rng: np.random.Generator) -> pd.DataFrame:
    rep_count = 40
    rows = []
    for i in range(1, rep_count + 1):
        rows.append(
            {
                "rep_id": f"R{i:03d}",
                "rep_name": faker.name(),
                "region": rng.choice(cfg.regions),
                "tenure_months": int(rng.integers(3, 84)),
            }
        )
    return pd.DataFrame(rows)


def build_orders(
    cfg: Config,
    customers: pd.DataFrame,
    products: pd.DataFrame,
    reps: pd.DataFrame,
    rng: np.random.Generator,
) -> pd.DataFrame:
    order_dates = pd.date_range(cfg.start_date, cfg.end_date, freq="D")

    month_seasonality = {
        1: 0.95,
        2: 0.92,
        3: 1.0,
        4: 1.03,
        5: 1.06,
        6: 1.1,
        7: 1.04,
        8: 1.01,
        9: 1.08,
        10: 1.15,
        11: 1.24,
        12: 1.3,
    }

    customer_ids = customers["customer_id"].to_numpy()
    product_ids = products["product_id"].to_numpy()
    rep_ids = reps["rep_id"].to_numpy()

    product_lookup = products.set_index("product_id")[["unit_price", "unit_cost"]]

    rows: list[dict[str, Any]] = []
    for i in range(1, cfg.rows + 1):
        date_val = pd.Timestamp(rng.choice(order_dates))
        seasonality = month_seasonality[date_val.month]

        quantity = int(rng.choice([1, 2, 3, 4, 5], p=[0.45, 0.27, 0.15, 0.08, 0.05]))
        quantity = max(1, int(round(quantity * seasonality)))

        product_id = str(rng.choice(product_ids))
        rep_id = str(rng.choice(rep_ids))

        base_price = float(product_lookup.loc[product_id, "unit_price"])
        base_cost = float(product_lookup.loc[product_id, "unit_cost"])

        promo_month = date_val.month in (11, 12)
        discount_pct = float(rng.uniform(0.0, 0.22 if promo_month else 0.12))

        return_prob = 0.025 if date_val.month in (11, 12) else 0.018
        is_returned = int(rng.random() < return_prob)
        returned_qty = int(rng.integers(1, quantity + 1)) if is_returned else 0

        channel = str(rng.choice(cfg.channels, p=[0.55, 0.3, 0.15]))
        ship_delay_days = int(rng.choice([0, 1, 2, 3, 4, 5, 7], p=[0.25, 0.25, 0.2, 0.15, 0.08, 0.05, 0.02]))

        rows.append(
            {
                "order_id": f"O{i:09d}",
                "order_date": str(date_val.date()),
                "customer_id": str(rng.choice(customer_ids)),
                "product_id": product_id,
                "rep_id": rep_id,
                "channel": channel,
                "quantity": quantity,
                "unit_price": round(base_price, 2),
                "unit_cost": round(base_cost, 2),
                "discount_pct": round(discount_pct, 4),
                "return_flag": is_returned,
                "returned_qty": returned_qty,
                "ship_delay_days": ship_delay_days,
            }
        )

    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic sales data for analytics agent demos.")
    parser.add_argument("--config", default="data/sales_seed_config.yaml", help="Path to YAML config file.")
    parser.add_argument("--output-dir", default="data/output", help="Directory to write CSV files.")
    parser.add_argument("--rows", type=int, default=None, help="Optional override for number of order rows.")
    args = parser.parse_args()

    cfg = load_config(Path(args.config))
    if args.rows is not None:
        cfg.rows = args.rows

    faker = Faker()
    faker.seed_instance(cfg.seed)
    rng = np.random.default_rng(cfg.seed)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    products = build_products(cfg, rng)
    customers = build_customers(cfg, faker, rng)
    reps = build_reps(cfg, faker, rng)
    orders = build_orders(cfg, customers, products, reps, rng)

    products.to_csv(output_dir / "products.csv", index=False)
    customers.to_csv(output_dir / "customers.csv", index=False)
    reps.to_csv(output_dir / "reps.csv", index=False)
    orders.to_csv(output_dir / "orders.csv", index=False)

    print("Generated demo dataset:")
    print(f"- products: {len(products)}")
    print(f"- customers: {len(customers)}")
    print(f"- reps: {len(reps)}")
    print(f"- orders: {len(orders)}")
    print(f"- output_dir: {output_dir}")


if __name__ == "__main__":
    main()
