# Sales Database ERD

## Entity Relationship Diagram

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : places
    PRODUCTS ||--o{ ORDERS : includes
    REPS ||--o{ ORDERS : manages

    CUSTOMERS {
        string customer_id PK
        string customer_name
        string segment
        string region
        string signup_date
        int is_active
    }

    PRODUCTS {
        string product_id PK
        string product_name
        string category
        string subcategory
        float unit_price
        float unit_cost
    }

    REPS {
        string rep_id PK
        string rep_name
        string region
        int tenure_months
    }

    ORDERS {
        string order_id PK
        string order_date
        string customer_id FK
        string product_id FK
        string rep_id FK
        string channel
        int quantity
        float unit_price
        float unit_cost
        float discount_pct
        int return_flag
        int returned_qty
        int ship_delay_days
    }
```

## Schema Summary

| Table | Grain | Primary Key | Row Count (approx) |
|-------|-------|-------------|-------------------|
| **CUSTOMERS** | 1 per customer | customer_id | ~6,000 |
| **PRODUCTS** | 1 per product | product_id | 72 (9 per category × 8 variants) |
| **REPS** | 1 per sales rep | rep_id | 40 |
| **ORDERS** | 1 per order line | order_id | 120,000 |

## Key Relationships

- `ORDERS.customer_id` → `CUSTOMERS.customer_id` (many-to-one)
- `ORDERS.product_id` → `PRODUCTS.product_id` (many-to-one)
- `ORDERS.rep_id` → `REPS.rep_id` (many-to-one)

## Dimension Hierarchies

### Geography
- Customer & Rep both have `region` (North, South, East, West)

### Product
- Product categorized into `category` → `subcategory` → `product_name`
- Categories: Electronics, Furniture, Office Supplies

### Customer Segmentation
- Customers segmented into: SMB, Mid-Market, Enterprise

### Sales Channel
- Online, Retail, Partner
