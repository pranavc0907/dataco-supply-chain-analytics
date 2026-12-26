"""Phase 1: Inspect, clean, feature-engineer, and normalize DataCo dataset."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd

from config import (
    CLEANED_CSV,
    CUSTOMERS_CSV,
    DATASET_PATH,
    DESCRIPTION_PATH,
    NON_DELIVERABLE_STATUSES,
    ORDER_ITEMS_CSV,
    ORDERS_CSV,
    PRODUCTS_CSV,
    TABLES_DIR,
)


def read_csv_safely(path: Path) -> pd.DataFrame:
    """Read CSV trying common encodings (DataCo is typically ISO-8859-1 / latin-1)."""
    for encoding in ("utf-8-sig", "utf-8", "latin-1", "cp1252"):
        try:
            df = pd.read_csv(path, encoding=encoding, low_memory=False)
            print(f"[INFO] Loaded {path.name} with encoding={encoding} shape={df.shape}")
            return df
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Could not decode {path} with standard encodings.")


def to_snake_case(name: str) -> str:
    """Normalize column names to clean snake_case."""
    name = name.strip().lower()
    name = re.sub(r"[()\[\]]+", "", name)
    name = re.sub(r"[^a-z0-9]+", "_", name)
    return name.strip("_")


def inspect_dataframe(df: pd.DataFrame, label: str = "RAW") -> pd.DataFrame:
    """Print shape, duplicates, and null summary; return null profile table."""
    print(f"\n=== {label} INSPECTION ===")
    print(f"Shape: {df.shape[0]:,} rows x {df.shape[1]} columns")
    print(f"Exact duplicate rows: {df.duplicated().sum():,}")
    if "order_item_id" in df.columns:
        print(f"Duplicate order_item_id: {df.duplicated(subset=['order_item_id']).sum():,}")
    if "order_id" in df.columns:
        print(f"Unique orders (order_id): {df['order_id'].nunique():,}")

    profile = pd.DataFrame(
        {
            "column": df.columns,
            "dtype": df.dtypes.astype(str).values,
            "null_count": df.isna().sum().values,
            "null_pct": (df.isna().mean() * 100).round(2).values,
            "n_unique": df.nunique(dropna=True).values,
        }
    ).sort_values(["null_pct", "column"], ascending=[False, True])

    null_cols = profile[profile["null_count"] > 0]
    if null_cols.empty:
        print("Null values: None")
    else:
        print("Columns with nulls:")
        print(null_cols.to_string(index=False))

    return profile


def drop_redundant_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Drop PII/constant/high-null/verified-duplicate columns with explicit checks."""
    to_drop: list[str] = []

    # PII / masked constants / URLs
    for col in ("customer_email", "customer_password", "product_image"):
        if col in df.columns:
            to_drop.append(col)

    # Fully null or >80% null columns (e.g., product_description, order_zipcode)
    for col in ("product_description", "order_zipcode"):
        if col in df.columns:
            null_pct = df[col].isna().mean() * 100
            if null_pct > 80:
                print(f"[DROP] {col} ({null_pct:.1f}% null)")
                to_drop.append(col)

    # Verified duplicate/redundant columns
    duplicate_pairs = [
        ("benefit_per_order", "order_profit_per_order"),
        ("sales_per_customer", "order_item_total"),
        ("order_customer_id", "customer_id"),
        ("order_item_cardprod_id", "product_card_id"),
        ("product_category_id", "category_id"),
    ]
    for redundant, canonical in duplicate_pairs:
        if redundant in df.columns and canonical in df.columns:
            s1 = df[redundant]
            s2 = df[canonical]
            if pd.api.types.is_numeric_dtype(s1) and pd.api.types.is_numeric_dtype(s2):
                is_equal = np.allclose(
                    s1.fillna(-999999).astype(float),
                    s2.fillna(-999999).astype(float),
                    atol=1e-6,
                )
            else:
                is_equal = s1.fillna("__NA__").equals(s2.fillna("__NA__"))
            if is_equal:
                print(f"[DROP] {redundant} (verified identical to {canonical})")
                to_drop.append(redundant)
            else:
                print(f"[KEEP] {redundant} differs from {canonical} — keeping both!")

    # Deduplicate drop list preserving order
    to_drop = list(dict.fromkeys(to_drop))
    print(f"[INFO] Dropping {len(to_drop)} columns: {to_drop}")
    return df.drop(columns=to_drop)


def parse_and_clean(df: pd.DataFrame) -> pd.DataFrame:
    """Clean text fields, parse dates, and remove duplicates."""
    df = df.copy()
    df.columns = [to_snake_case(c) for c in df.columns]

    # Strip leading/trailing whitespace on object columns
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].astype(str).str.strip().replace({"nan": np.nan, "None": np.nan, "": np.nan})

    # Parse dates
    for date_col in ("order_date_dateorders", "shipping_date_dateorders"):
        if date_col in df.columns:
            df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
            bad = int(df[date_col].isna().sum())
            print(f"[DATE] Parsed {date_col}: {bad:,} unparsed/null rows")

    # Drop exact duplicates and duplicate order_item_id
    before = len(df)
    df = df.drop_duplicates()
    if "order_item_id" in df.columns:
        df = df.drop_duplicates(subset=["order_item_id"], keep="first")
    print(f"[CLEAN] Removed {before - len(df):,} duplicate rows (now {len(df):,})")

    # Fill customer_zipcode as clean string (preserve leading zeros where possible)
    if "customer_zipcode" in df.columns:
        df["customer_zipcode"] = (
            df["customer_zipcode"]
            .astype(str)
            .str.replace(r"\.0$", "", regex=True)
            .replace({"nan": np.nan, "None": np.nan})
        )

    # Check consistency between delivery_status and late_delivery_risk
    if {"delivery_status", "late_delivery_risk", "order_status"}.issubset(df.columns):
        deliverable = ~df["order_status"].isin(NON_DELIVERABLE_STATUSES) & (
            df["delivery_status"] != "Shipping canceled"
        )
        mismatches = (
            (df.loc[deliverable, "delivery_status"] == "Late delivery").astype(int)
            != df.loc[deliverable, "late_delivery_risk"].astype(int)
        ).sum()
        print(f"[CHECK] delivery_status vs late_delivery_risk mismatches (deliverable): {mismatches:,}")

    df = drop_redundant_columns(df)
    return df


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create core analytical features."""
    df = df.copy()

    # Delivery timing features
    df["delay_days"] = (
        df["days_for_shipping_real"] - df["days_for_shipment_scheduled"]
    ).astype(int)

    df["is_deliverable"] = (
        (~df["order_status"].isin(NON_DELIVERABLE_STATUSES))
        & (df["delivery_status"] != "Shipping canceled")
    ).astype(int)

    df["is_late"] = (df["delivery_status"] == "Late delivery").astype(int)

    df["order_to_ship_days"] = (
        (df["shipping_date_dateorders"] - df["order_date_dateorders"]).dt.total_seconds()
        / 86400.0
    ).round(4)

    # Calendar features
    df["order_year"] = df["order_date_dateorders"].dt.year
    df["order_month"] = df["order_date_dateorders"].dt.to_period("M").astype(str)
    df["order_quarter"] = (
        df["order_date_dateorders"].dt.year.astype(str)
        + "-Q"
        + df["order_date_dateorders"].dt.quarter.astype(str)
    )

    # Financial features
    df["profit_margin"] = np.where(
        df["order_item_total"] != 0,
        df["order_profit_per_order"] / df["order_item_total"],
        np.nan,
    )
    df["is_unprofitable"] = (df["order_profit_per_order"] < 0).astype(int)

    # Discount bands (order_item_discount_rate is a decimal e.g. 0.0 - 0.25)
    bins = [-0.001, 0.0, 0.05, 0.10, 0.15, 0.20, 1.0]
    labels = ["0%", "1-5%", "6-10%", "11-15%", "16-20%", "21%+"]
    df["discount_band"] = pd.cut(
        df["order_item_discount_rate"].fillna(0),
        bins=bins,
        labels=labels,
    ).astype(str)

    # Check negative lead times if any
    neg_ship = int((df["order_to_ship_days"] < 0).sum())
    if neg_ship > 0:
        print(f"[WARN] {neg_ship:,} rows have negative order_to_ship_days (inspect data quality!)")

    return df


def split_normalized_tables(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Split cleaned master dataframe into 4 MySQL-ready normalized tables."""
    # 1. customers
    customer_cols = [
        "customer_id",
        "customer_fname",
        "customer_lname",
        "customer_segment",
        "customer_city",
        "customer_state",
        "customer_country",
        "customer_street",
        "customer_zipcode",
    ]
    customers = (
        df[[c for c in customer_cols if c in df.columns]]
        .sort_values("customer_id")
        .drop_duplicates(subset=["customer_id"], keep="last")
        .reset_index(drop=True)
    )

    # Check if customer attributes vary per customer_id
    dup_cust_attrs = df.groupby("customer_id")["customer_city"].nunique()
    if (dup_cust_attrs > 1).any():
        print(
            f"[WARN] {(dup_cust_attrs > 1).sum():,} customer_ids have >1 city; kept latest row."
        )

    # 2. products
    product_cols = [
        "product_card_id",
        "product_name",
        "product_price",
        "product_status",
        "category_id",
        "category_name",
        "department_id",
        "department_name",
    ]
    products = (
        df[[c for c in product_cols if c in df.columns]]
        .sort_values("product_card_id")
        .drop_duplicates(subset=["product_card_id"], keep="last")
        .reset_index(drop=True)
    )

    # 3. orders
    order_cols = [
        "order_id",
        "customer_id",
        "order_date_dateorders",
        "shipping_date_dateorders",
        "order_year",
        "order_month",
        "order_quarter",
        "order_status",
        "delivery_status",
        "shipping_mode",
        "days_for_shipping_real",
        "days_for_shipment_scheduled",
        "delay_days",
        "order_to_ship_days",
        "is_deliverable",
        "is_late",
        "late_delivery_risk",
        "market",
        "order_region",
        "order_country",
        "order_state",
        "order_city",
        "latitude",
        "longitude",
        "type",
    ]
    orders = (
        df[[c for c in order_cols if c in df.columns]]
        .rename(
            columns={
                "order_date_dateorders": "order_date",
                "shipping_date_dateorders": "shipping_date",
                "type": "payment_type",
            }
        )
        .sort_values("order_id")
        .drop_duplicates(subset=["order_id"], keep="first")
        .reset_index(drop=True)
    )

    # 4. order_items
    item_cols = [
        "order_item_id",
        "order_id",
        "product_card_id",
        "order_item_product_price",
        "order_item_quantity",
        "sales",
        "order_item_discount",
        "order_item_discount_rate",
        "discount_band",
        "order_item_total",
        "order_profit_per_order",
        "order_item_profit_ratio",
        "profit_margin",
        "is_unprofitable",
    ]
    order_items = (
        df[[c for c in item_cols if c in df.columns]]
        .rename(
            columns={
                "sales": "gross_sales",
                "order_item_total": "net_sales",
                "order_profit_per_order": "profit",
            }
        )
        .sort_values("order_item_id")
        .reset_index(drop=True)
    )

    # Verify PK uniqueness & FK integrity
    assert customers["customer_id"].is_unique, "customer_id is not unique!"
    assert products["product_card_id"].is_unique, "product_card_id is not unique!"
    assert orders["order_id"].is_unique, "order_id is not unique!"
    assert order_items["order_item_id"].is_unique, "order_item_id is not unique!"
    assert orders["customer_id"].isin(customers["customer_id"]).all(), "Orphan customer_id in orders!"
    assert order_items["order_id"].isin(orders["order_id"]).all(), "Orphan order_id in order_items!"
    assert order_items["product_card_id"].isin(products["product_card_id"]).all(), "Orphan product_card_id!"

    # Check if order-level attributes ever differ within the same order_id
    for col in ("order_status", "delivery_status", "shipping_mode", "delay_days"):
        if col in df.columns:
            multi = (df.groupby("order_id")[col].nunique() > 1).sum()
            if multi > 0:
                print(f"[WARN] {multi:,} orders have multiple values of {col} across line items.")

    print("\n=== NORMALIZED TABLES ===")
    tables = {
        "customers": customers,
        "products": products,
        "orders": orders,
        "order_items": order_items,
    }
    for name, tbl in tables.items():
        print(f"  {name:12s}: {len(tbl):,} rows x {tbl.shape[1]} cols (PK unique, FKs valid)")

    return tables


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean and normalize DataCo Supply Chain dataset.")
    parser.add_argument("--input", type=Path, default=DATASET_PATH, help="Path to DataCoSupplyChainDataset.csv")
    parser.add_argument(
        "--description",
        type=Path,
        default=DESCRIPTION_PATH,
        help="Path to DescriptionDataCoSupplyChain.csv",
    )
    args = parser.parse_args()

    if not args.input.exists():
        raise FileNotFoundError(
            f"Dataset not found at {args.input}. "
            "Set DATACO_RAW_DIR in .env or pass --input <path-to-csv>."
        )

    if args.description.exists():
        desc_df = read_csv_safely(args.description)
        desc_out = TABLES_DIR / "raw_column_descriptions.csv"
        desc_df.to_csv(desc_out, index=False)
        print(f"[SAVED] Column descriptions -> {desc_out}")
    else:
        print(f"[INFO] Description file not found at {args.description} (continuing).")

    raw_df = read_csv_safely(args.input)
    raw_profile = inspect_dataframe(raw_df, label="RAW")
    raw_profile.to_csv(TABLES_DIR / "raw_data_profile.csv", index=False)

    clean_df = parse_and_clean(raw_df)
    clean_df = engineer_features(clean_df)
    clean_profile = inspect_dataframe(clean_df, label="CLEANED")
    clean_profile.to_csv(TABLES_DIR / "cleaned_data_profile.csv", index=False)

    clean_df.to_csv(CLEANED_CSV, index=False)
    print(f"\n[SAVED] Cleaned master dataset -> {CLEANED_CSV}")

    tables = split_normalized_tables(clean_df)
    out_map = {
        "customers": CUSTOMERS_CSV,
        "products": PRODUCTS_CSV,
        "orders": ORDERS_CSV,
        "order_items": ORDER_ITEMS_CSV,
    }
    for name, tbl in tables.items():
        tbl.to_csv(out_map[name], index=False)
        print(f"[SAVED] {name} -> {out_map[name]}")


if __name__ == "__main__":
    main()
