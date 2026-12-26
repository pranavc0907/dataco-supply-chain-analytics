# Data Dictionary

> Populated from `DescriptionDataCoSupplyChain.csv` once the dataset path is run via `src/01_data_prep.py`, plus the engineered columns below.

## Engineered Features (`src/01_data_prep.py`)

| Column | Type | Definition |
|--------|------|------------|
| `delay_days` | INT | `days_for_shipping_real - days_for_shipment_scheduled` (>0 late, 0 on time, <0 early) |
| `is_late` | TINYINT (0/1) | `1` when `delivery_status == 'Late delivery'`, `0` otherwise (filtered to deliverable rows for delivery KPIs) |
| `is_deliverable` | TINYINT (0/1) | `1` when `order_status` is not in `('CANCELED', 'SUSPECTED_FRAUD')` and `delivery_status != 'Shipping canceled'` |
| `order_to_ship_days` | FLOAT | `(shipping_date_dateorders - order_date_dateorders)` converted to days |
| `order_month` | VARCHAR(7) | `YYYY-MM` string derived from `order_date_dateorders` |
| `order_year` | INT | Year derived from `order_date_dateorders` |
| `order_quarter` | VARCHAR(7) | `YYYY-Q#` quarter label |
| `profit_margin` | FLOAT | `order_profit_per_order / order_item_total` (NaN when `order_item_total == 0`; use weighted ratio `sum(profit)/sum(net_sales)` for aggregates) |
| `is_unprofitable` | TINYINT (0/1) | `1` when `order_profit_per_order < 0` |
| `discount_band` | VARCHAR(20) | Binned `order_item_discount_rate`: `0%`, `1-5%`, `6-10%`, `11-15%`, `16-20%`, `21%+` |

## Dropped Columns (with Justification)

| Raw Column | Reason Dropped |
|------------|----------------|
| `Customer Email` | Masked constant (`XXXXXXXXX`), zero analytical value |
| `Customer Password` | Masked constant (`XXXXXXXXX`), zero analytical value |
| `Product Description` | 100% null in standard DataCo release (dropped only if confirmed 100% null at runtime) |
| `Product Image` | External image URLs, no analytical value |
| `Order Zipcode` | Predominantly null (dropped only if >80% null; logged at runtime) |
| `Benefit per order` | Exact duplicate check vs. `Order Profit Per Order` (dropped only if verified identical) |
| `Sales per customer` | Exact duplicate check vs. `Order Item Total` (dropped only if verified identical) |
| `Order Customer Id` | Duplicate FK of `Customer Id` (verified identical before dropping) |
| `Order Item Cardprod Id` | Duplicate FK of `Product Card Id` (verified identical before dropping) |
| `Product Category Id` | Duplicate FK of `Category Id` (verified identical before dropping) |

## Normalized MySQL Tables

1. **`customers`** — Grain: 1 row per `customer_id`
2. **`products`** — Grain: 1 row per `product_card_id`
3. **`orders`** — Grain: 1 row per `order_id`
4. **`order_items`** — Grain: 1 row per `order_item_id` (FKs: `order_id`, `product_card_id`)
