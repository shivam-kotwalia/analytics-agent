# Sales Business Context and Metric Definitions

## Business Goal
Use this dataset to answer common sales questions for leadership, product teams, and regional sales managers.

## Tables

### customers
- Grain: one row per customer.
- Primary key: customer_id.
- Important columns: segment, region, signup_date, is_active.

### products
- Grain: one row per product.
- Primary key: product_id.
- Important columns: category, subcategory, unit_price, unit_cost.

### reps
- Grain: one row per sales representative.
- Primary key: rep_id.
- Important columns: region, tenure_months.

### orders
- Grain: one row per order line.
- Primary key: order_id.
- Foreign keys: customer_id, product_id, rep_id.
- Important columns: order_date, channel, quantity, unit_price, unit_cost, discount_pct, return_flag, returned_qty, ship_delay_days.

## Approved Joins
- orders.customer_id = customers.customer_id
- orders.product_id = products.product_id
- orders.rep_id = reps.rep_id

## KPI Definitions
- Gross Sales = SUM(quantity * unit_price * (1 - discount_pct))
- Net Sales = SUM((quantity - returned_qty) * (unit_price * (1 - discount_pct)))
- COGS = SUM((quantity - returned_qty) * unit_cost)
- Gross Margin = SUM((quantity - returned_qty) * ((unit_price * (1 - discount_pct)) - unit_cost))
- AOV (Average Order Value) = AVG((quantity - returned_qty) * (unit_price * (1 - discount_pct)))
- Return Rate = SUM(returned_qty) / NULLIF(SUM(quantity), 0)

## Query Guardrails
- Use read-only SELECT statements only.
- Always apply clear aliases and rounded metrics for business readability.
- Prefer date aggregation using strftime('%Y-%m', order_date) for monthly trends.
- For large result sets, include LIMIT unless ranking or full trend is required.

## Known Caveats
- No external marketing spend data is available.
- No explicit lead-to-conversion funnel events are available; use order-level proxies only.
- Unit prices and costs are synthetic and for training/demo purposes.
