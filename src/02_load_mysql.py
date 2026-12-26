"""Phase 1: Load normalized CSV tables into MySQL 8.0+ using SQLAlchemy & PyMySQL."""

from __future__ import annotations

import argparse
from urllib.parse import quote_plus

import pandas as pd
from sqlalchemy import create_engine, text

from config import (
    CUSTOMERS_CSV,
    MYSQL_DATABASE,
    MYSQL_HOST,
    MYSQL_PASSWORD,
    MYSQL_PORT,
    MYSQL_USER,
    ORDER_ITEMS_CSV,
    ORDERS_CSV,
    PRODUCTS_CSV,
    SQL_DIR,
)

LOAD_ORDER = [
    ("customers", CUSTOMERS_CSV),
    ("products", PRODUCTS_CSV),
    ("orders", ORDERS_CSV),
    ("order_items", ORDER_ITEMS_CSV),
]


def get_engine(include_db: bool = True):
    user = quote_plus(MYSQL_USER)
    password = quote_plus(MYSQL_PASSWORD)
    db_part = f"/{MYSQL_DATABASE}" if include_db else ""
    url = f"mysql+pymysql://{user}:{password}@{MYSQL_HOST}:{MYSQL_PORT}{db_part}?charset=utf8mb4"
    return create_engine(url, pool_pre_ping=True)


def execute_schema_file(engine) -> None:
    """Execute sql/01_schema_and_load.sql statements."""
    schema_path = SQL_DIR / "01_schema_and_load.sql"
    sql_text = schema_path.read_text(encoding="utf-8")
    # Strip line comments before splitting on semicolons
    lines = [ln for ln in sql_text.splitlines() if not ln.strip().startswith("--")]
    cleaned = "\n".join(lines)
    statements = [s.strip() for s in cleaned.split(";") if s.strip()]
    with engine.begin() as conn:
        for stmt in statements:
            conn.execute(text(stmt))
    print(f"[INFO] Executed schema script: {schema_path.name}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Load normalized DataCo CSVs into MySQL.")
    parser.add_argument(
        "--init-schema",
        action="store_true",
        help="Run sql/01_schema_and_load.sql (WARNING: drops & recreates tables).",
    )
    parser.add_argument(
        "--replace",
        action="store_true",
        help="Truncate existing table rows (FK-safe order) before loading.",
    )
    parser.add_argument("--chunksize", type=int, default=5000, help="Bulk insert chunk size.")
    args = parser.parse_args()

    # Check CSVs exist before touching DB
    for table_name, csv_path in LOAD_ORDER:
        if not csv_path.exists():
            raise FileNotFoundError(
                f"Missing {csv_path}. Run `python src/01_data_prep.py` first."
            )

    if args.init_schema:
        server_engine = get_engine(include_db=False)
        execute_schema_file(server_engine)

    engine = get_engine(include_db=True)

    if args.replace and not args.init_schema:
        with engine.begin() as conn:
            conn.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
            for table_name, _ in reversed(LOAD_ORDER):
                conn.execute(text(f"TRUNCATE TABLE {table_name}"))
            conn.execute(text("SET FOREIGN_KEY_CHECKS = 1"))
        print("[INFO] Truncated existing tables.")

    for table_name, csv_path in LOAD_ORDER:
        df = pd.read_csv(csv_path, low_memory=False)
        if table_name == "orders":
            for dt_col in ("order_date", "shipping_date"):
                if dt_col in df.columns:
                    df[dt_col] = pd.to_datetime(df[dt_col], errors="coerce")
        df.to_sql(
            name=table_name,
            con=engine,
            if_exists="append",
            index=False,
            chunksize=args.chunksize,
            method="multi",
        )
        print(f"[LOADED] {table_name:12s}: {len(df):,} rows from {csv_path.name}")

    print("\n=== MYSQL ROW COUNT VERIFICATION ===")
    with engine.connect() as conn:
        for table_name, _ in LOAD_ORDER:
            count = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}")).scalar()
            print(f"  {table_name:12s}: {count:,} rows")


if __name__ == "__main__":
    main()
