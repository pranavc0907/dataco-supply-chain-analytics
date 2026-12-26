"""Centralized configuration and paths for the DataCo analytics pipeline."""

from pathlib import Path
import os

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if load_dotenv is not None:
    load_dotenv(PROJECT_ROOT / ".env")

RAW_DIR = Path(os.getenv("DATACO_RAW_DIR", str(PROJECT_ROOT / "data" / "raw")))
if not RAW_DIR.is_absolute():
    RAW_DIR = PROJECT_ROOT / RAW_DIR

DATASET_PATH = RAW_DIR / os.getenv("DATACO_DATASET_FILE", "DataCoSupplyChainDataset.csv")
DESCRIPTION_PATH = RAW_DIR / os.getenv(
    "DATACO_DESCRIPTION_FILE", "DescriptionDataCoSupplyChain.csv"
)

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
CHARTS_DIR = PROJECT_ROOT / "outputs" / "charts"
TABLES_DIR = PROJECT_ROOT / "outputs" / "tables"
SQL_DIR = PROJECT_ROOT / "sql"
SQL_RESULTS_DIR = SQL_DIR / "results"

CLEANED_CSV = PROCESSED_DIR / "dataco_cleaned.csv"
CUSTOMERS_CSV = PROCESSED_DIR / "customers.csv"
PRODUCTS_CSV = PROCESSED_DIR / "products.csv"
ORDERS_CSV = PROCESSED_DIR / "orders.csv"
ORDER_ITEMS_CSV = PROCESSED_DIR / "order_items.csv"

# MySQL settings (never hardcode real passwords here; use .env)
MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "dataco_supply_chain")

# Analytical constants shared across scripts
NON_DELIVERABLE_STATUSES = ("CANCELED", "SUSPECTED_FRAUD")
AT_RISK_STATUSES = ("CANCELED", "SUSPECTED_FRAUD", "ON_HOLD", "PAYMENT_REVIEW")
FULFILLED_STATUSES = ("COMPLETE", "CLOSED")

for directory in (PROCESSED_DIR, CHARTS_DIR, TABLES_DIR, SQL_RESULTS_DIR):
    directory.mkdir(parents=True, exist_ok=True)
