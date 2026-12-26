"""Phase 3: Compute KPIs, segmented summaries, NumPy percentiles/outliers, and MoM trends."""

from __future__ import annotations

import numpy as np
import pandas as pd

from config import (
    AT_RISK_STATUSES,
    CUSTOMERS_CSV,
    FULFILLED_STATUSES,
    NON_DELIVERABLE_STATUSES,
    ORDER_ITEMS_CSV,
    ORDERS_CSV,
    PRODUCTS_CSV,
    TABLES_DIR,
)


def load_tables() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    for path in (CUSTOMERS_CSV, PRODUCTS_CSV, ORDERS_CSV, ORDER_ITEMS_CSV):
        if not path.exists():
            raise FileNotFoundError(
                f"Missing {path}. Run `python src/01_data_prep.py` first."
            )
    customers = pd.read_csv(CUSTOMERS_CSV, low_memory=False)
    products = pd.read_csv(PRODUCTS_CSV, low_memory=False)
    orders = pd.read_csv(ORDERS_CSV, parse_dates=["order_date", "shipping_date"], low_memory=False)
    order_items = pd.read_csv(ORDER_ITEMS_CSV, low_memory=False)
    return customers, products, orders, order_items


def compute_headline_kpis(orders: pd.DataFrame, order_items: pd.DataFrame) -> pd.DataFrame:
    """Compute core executive KPIs preserving strict order vs. line-item grain."""
    deliverable = orders[orders["is_deliverable"] == 1]
    late_orders = deliverable[deliverable["is_late"] == 1]
    on_time_orders = deliverable[deliverable["is_late"] == 0]
    fulfilled = orders[orders["order_status"].isin(FULFILLED_STATUSES)]
    cancel_fraud = orders[orders["order_status"].isin(NON_DELIVERABLE_STATUSES)]

    items_joined = order_items.merge(
        orders[["order_id", "order_status", "is_deliverable", "is_late"]],
        on="order_id",
        how="left",
    )
    late_items = items_joined[(items_joined["is_deliverable"] == 1) & (items_joined["is_late"] == 1)]
    cf_items = items_joined[items_joined["order_status"].isin(NON_DELIVERABLE_STATUSES)]

    total_orders = len(orders)
    total_net_sales = float(order_items["net_sales"].sum())
    total_profit = float(order_items["profit"].sum())

    metrics = [
        ("total_orders", total_orders, "count"),
        ("total_line_items", len(order_items), "count"),
        ("deliverable_orders", len(deliverable), "count"),
        ("late_orders", len(late_orders), "count"),
        ("on_time_orders", len(on_time_orders), "count"),
        ("cancel_or_fraud_orders", len(cancel_fraud), "count"),
        ("fulfillment_rate_pct", len(fulfilled) / total_orders * 100, "%"),
        ("late_delivery_rate_pct", len(late_orders) / len(deliverable) * 100, "%"),
        ("on_time_delivery_rate_pct", len(on_time_orders) / len(deliverable) * 100, "%"),
        ("avg_scheduled_lead_days", float(deliverable["days_for_shipment_scheduled"].mean()), "days"),
        ("avg_actual_lead_days", float(deliverable["days_for_shipping_real"].mean()), "days"),
        ("avg_delay_days", float(deliverable["delay_days"].mean()), "days"),
        ("avg_order_to_ship_days", float(deliverable["order_to_ship_days"].mean()), "days"),
        ("total_gross_sales", float(order_items["gross_sales"].sum()), "$"),
        ("total_net_sales", total_net_sales, "$"),
        ("total_profit", total_profit, "$"),
        ("weighted_profit_margin_pct", total_profit / total_net_sales * 100, "%"),
        ("profit_per_order", total_profit / total_orders, "$"),
        ("revenue_exposed_to_late_orders", float(late_items["net_sales"].sum()), "$"),
        ("profit_exposed_to_late_orders", float(late_items["profit"].sum()), "$"),
        ("revenue_lost_cancel_fraud", float(cf_items["net_sales"].sum()), "$"),
        ("profit_lost_cancel_fraud", float(cf_items["profit"].sum()), "$"),
        ("unprofitable_item_share_pct", float(order_items["is_unprofitable"].mean() * 100), "%"),
    ]
    kpi_df = pd.DataFrame(metrics, columns=["metric", "value", "unit"])
    kpi_df["value"] = kpi_df["value"].round(2)
    return kpi_df


def segment_kpis(
    items_full: pd.DataFrame, orders_full: pd.DataFrame, group_cols: list[str], item_grain_only: bool = False
) -> pd.DataFrame:
    """Compute segment KPIs by one or more columns."""
    fin = items_full.groupby(group_cols, observed=True).agg(
        line_items=("order_item_id", "count"),
        net_sales=("net_sales", "sum"),
        total_profit=("profit", "sum"),
        gross_negative_profit=("profit", lambda s: s[s < 0].sum()),
        avg_discount_pct=("order_item_discount_rate", lambda s: s.mean() * 100),
        unprofitable_item_pct=("is_unprofitable", lambda s: s.mean() * 100),
    )

    if item_grain_only:
        deliv = items_full[items_full["is_deliverable"] == 1].groupby(group_cols, observed=True).agg(
            deliverable_count=("order_item_id", "count"),
            late_count=("is_late", "sum"),
            avg_scheduled_days=("days_for_shipment_scheduled", "mean"),
            avg_actual_days=("days_for_shipping_real", "mean"),
            avg_delay_days=("delay_days", "mean"),
        )
        out = fin.join(deliv, how="left").reset_index()
        out["late_rate_pct"] = (out["late_count"] / out["deliverable_count"].replace(0, np.nan)) * 100
        out["on_time_rate_pct"] = 100 - out["late_rate_pct"]
        out["profit_margin_pct"] = (out["total_profit"] / out["net_sales"].replace(0, np.nan)) * 100
        out["profit_per_item"] = out["total_profit"] / out["line_items"].replace(0, np.nan)
    else:
        ord_agg = orders_full.groupby(group_cols, observed=True).agg(
            total_orders=("order_id", "count"),
            deliverable_orders=("is_deliverable", "sum"),
            late_orders=("is_late", lambda s: s[orders_full.loc[s.index, "is_deliverable"] == 1].sum()),
            canceled_orders=("order_status", lambda s: (s == "CANCELED").sum()),
            suspected_fraud_orders=("order_status", lambda s: (s == "SUSPECTED_FRAUD").sum()),
            at_risk_orders=("order_status", lambda s: s.isin(AT_RISK_STATUSES).sum()),
            avg_scheduled_days=("days_for_shipment_scheduled", lambda s: s[orders_full.loc[s.index, "is_deliverable"] == 1].mean()),
            avg_actual_days=("days_for_shipping_real", lambda s: s[orders_full.loc[s.index, "is_deliverable"] == 1].mean()),
            avg_delay_days=("delay_days", lambda s: s[orders_full.loc[s.index, "is_deliverable"] == 1].mean()),
        )
        out = ord_agg.join(fin, how="left").reset_index()
        out["late_rate_pct"] = (out["late_orders"] / out["deliverable_orders"].replace(0, np.nan)) * 100
        out["on_time_rate_pct"] = 100 - out["late_rate_pct"]
        out["fraud_rate_pct"] = (out["suspected_fraud_orders"] / out["total_orders"].replace(0, np.nan)) * 100
        out["cancel_rate_pct"] = (out["canceled_orders"] / out["total_orders"].replace(0, np.nan)) * 100
        out["at_risk_rate_pct"] = (out["at_risk_orders"] / out["total_orders"].replace(0, np.nan)) * 100
        out["profit_margin_pct"] = (out["total_profit"] / out["net_sales"].replace(0, np.nan)) * 100
        out["profit_per_order"] = out["total_profit"] / out["total_orders"].replace(0, np.nan)

    num_cols = out.select_dtypes(include=[np.number]).columns
    out[num_cols] = out[num_cols].round(2)
    return out


def compute_percentiles_and_outliers(orders: pd.DataFrame, order_items: pd.DataFrame) -> pd.DataFrame:
    """Use NumPy percentiles & IQR fences for distribution & outlier checks."""
    deliverable = orders[orders["is_deliverable"] == 1]
    series_map = {
        "delay_days (deliverable orders)": deliverable["delay_days"].dropna().to_numpy(dtype=float),
        "order_to_ship_days (deliverable orders)": deliverable["order_to_ship_days"].dropna().to_numpy(dtype=float),
        "net_sales (line items)": order_items["net_sales"].dropna().to_numpy(dtype=float),
        "profit (line items)": order_items["profit"].dropna().to_numpy(dtype=float),
        "discount_rate (line items)": order_items["order_item_discount_rate"].dropna().to_numpy(dtype=float),
    }
    rows = []
    for name, arr in series_map.items():
        p10, p25, p50, p75, p90, p95, p99 = np.percentile(arr, [10, 25, 50, 75, 90, 95, 99])
        iqr = p75 - p25
        low_fence = p25 - 1.5 * iqr
        high_fence = p75 + 1.5 * iqr
        outliers = int(np.sum((arr < low_fence) | (arr > high_fence)))
        rows.append(
            {
                "metric": name,
                "n": len(arr),
                "mean": round(float(np.mean(arr)), 3),
                "std": round(float(np.std(arr)), 3),
                "min": round(float(np.min(arr)), 3),
                "p10": round(float(p10), 3),
                "p25": round(float(p25), 3),
                "p50_median": round(float(p50), 3),
                "p75": round(float(p75), 3),
                "p90": round(float(p90), 3),
                "p95": round(float(p95), 3),
                "p99": round(float(p99), 3),
                "max": round(float(np.max(arr)), 3),
                "iqr": round(float(iqr), 3),
                "iqr_low_fence": round(float(low_fence), 3),
                "iqr_high_fence": round(float(high_fence), 3),
                "outlier_count": outliers,
                "outlier_pct": round(outliers / len(arr) * 100, 2),
            }
        )
    return pd.DataFrame(rows)


def compute_monthly_trends(orders: pd.DataFrame, order_items: pd.DataFrame) -> pd.DataFrame:
    """Compute monthly orders, late rate, sales, profit, and MoM changes."""
    mo = orders.groupby("order_month", observed=True).agg(
        total_orders=("order_id", "count"),
        deliverable_orders=("is_deliverable", "sum"),
        late_orders=("is_late", lambda s: s[orders.loc[s.index, "is_deliverable"] == 1].sum()),
    )
    items_m = order_items.merge(orders[["order_id", "order_month"]], on="order_id", how="left")
    mf = items_m.groupby("order_month", observed=True).agg(
        net_sales=("net_sales", "sum"),
        total_profit=("profit", "sum"),
    )
    trend = mo.join(mf, how="left").reset_index().sort_values("order_month")
    trend["late_rate_pct"] = trend["late_orders"] / trend["deliverable_orders"].replace(0, np.nan) * 100
    trend["profit_margin_pct"] = trend["total_profit"] / trend["net_sales"].replace(0, np.nan) * 100
    trend["mom_orders_pct"] = trend["total_orders"].pct_change() * 100
    trend["mom_sales_pct"] = trend["net_sales"].pct_change() * 100
    trend["mom_profit_pct"] = trend["total_profit"].pct_change() * 100
    trend["mom_late_rate_pp"] = trend["late_rate_pct"].diff()
    trend["running_net_sales"] = trend["net_sales"].cumsum()
    trend["running_late_orders"] = trend["late_orders"].cumsum()
    num_cols = trend.select_dtypes(include=[np.number]).columns
    trend[num_cols] = trend[num_cols].round(2)
    return trend


def main() -> None:
    customers, products, orders, order_items = load_tables()

    orders_full = orders.merge(
        customers[["customer_id", "customer_segment"]], on="customer_id", how="left"
    )
    items_full = (
        order_items.merge(orders_full, on="order_id", how="left")
        .merge(
            products[["product_card_id", "product_name", "category_name", "department_name"]],
            on="product_card_id",
            how="left",
        )
    )

    headline = compute_headline_kpis(orders, order_items)
    headline.to_csv(TABLES_DIR / "kpi_headline.csv", index=False)
    print("=== HEADLINE KPIs ===")
    print(headline.to_string(index=False))

    # Segment tables
    segments = {
        "kpi_by_shipping_mode.csv": (["shipping_mode"], False),
        "kpi_by_market.csv": (["market"], False),
        "kpi_by_region.csv": (["market", "order_region"], False),
        "kpi_by_region_mode.csv": (["order_region", "shipping_mode"], False),
        "kpi_by_customer_segment.csv": (["customer_segment"], False),
        "kpi_by_order_status.csv": (["order_status"], False),
        "kpi_by_payment_type.csv": (["payment_type"], False),
        "kpi_by_category.csv": (["category_name"], True),
        "kpi_by_product.csv": (["product_card_id", "product_name", "category_name"], True),
        "kpi_by_discount_band.csv": (["discount_band"], True),
    }
    for filename, (cols, item_only) in segments.items():
        tbl = segment_kpis(items_full, orders_full, cols, item_grain_only=item_only)
        tbl.to_csv(TABLES_DIR / filename, index=False)
        print(f"[SAVED] {TABLES_DIR / filename} ({len(tbl):,} rows)")

    # NumPy percentiles & outliers
    dist_df = compute_percentiles_and_outliers(orders, order_items)
    dist_df.to_csv(TABLES_DIR / "numpy_percentiles_outliers.csv", index=False)
    print("\n=== NUMPY PERCENTILES & OUTLIERS ===")
    print(dist_df[["metric", "p25", "p50_median", "p75", "p95", "outlier_count", "outlier_pct"]].to_string(index=False))

    # Monthly trend & MoM
    trend_df = compute_monthly_trends(orders, order_items)
    trend_df.to_csv(TABLES_DIR / "monthly_trend_mom.csv", index=False)
    print(f"\n[SAVED] {TABLES_DIR / 'monthly_trend_mom.csv'} ({len(trend_df):,} months)")

    # Cost of delay summary table
    def classify(row):
        if row["order_status"] in NON_DELIVERABLE_STATUSES:
            return "Canceled / Suspected Fraud"
        if row["is_late"] == 1:
            return "Late Delivery (Exposed)"
        return "On-Time / Early Delivery"

    items_full["delivery_outcome"] = items_full.apply(classify, axis=1)
    outcome_tbl = items_full.groupby("delivery_outcome").agg(
        orders=("order_id", "nunique"),
        line_items=("order_item_id", "count"),
        net_sales=("net_sales", "sum"),
        total_profit=("profit", "sum"),
    ).reset_index()
    outcome_tbl["share_of_sales_pct"] = (outcome_tbl["net_sales"] / outcome_tbl["net_sales"].sum() * 100).round(2)
    outcome_tbl["share_of_profit_pct"] = (outcome_tbl["total_profit"] / outcome_tbl["total_profit"].sum() * 100).round(2)
    outcome_tbl["profit_margin_pct"] = (outcome_tbl["total_profit"] / outcome_tbl["net_sales"] * 100).round(2)
    outcome_tbl[["net_sales", "total_profit"]] = outcome_tbl[["net_sales", "total_profit"]].round(2)
    outcome_tbl.to_csv(TABLES_DIR / "cost_of_delay_summary.csv", index=False)
    print("\n=== COST OF DELAY SUMMARY ===")
    print(outcome_tbl.to_string(index=False))


if __name__ == "__main__":
    main()
