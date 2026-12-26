"""Phase 5 (ML): Late-delivery risk classifier (order-level, leak-free).

Predicts whether a deliverable order will arrive late *at order placement*
(before shipping occurs), strictly excluding post-order/outcome columns.

Models compared (chronological 80/20 train/test split):
    1. Majority-class baseline (DummyClassifier)
    2. Logistic Regression (OneHotEncoder + StandardScaler)
    3. Random Forest Classifier
    4. HistGradientBoosting Classifier

Outputs:
    - outputs/charts/11_ml_late_delivery_eval.png
    - outputs/tables/ml_late_delivery_metrics.csv
    - outputs/tables/ml_late_delivery_feature_importance.csv
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# Allow importing shared config from src/
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from config import CHARTS_DIR, CUSTOMERS_CSV, ORDER_ITEMS_CSV, ORDERS_CSV, PRODUCTS_CSV, TABLES_DIR

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
    }
)

# Explicitly documented post-shipment / leakage columns that MUST NEVER be used:
LEAKAGE_COLUMNS = [
    "days_for_shipping_real",
    "delay_days",
    "delivery_status",
    "late_delivery_risk",
    "order_to_ship_days",
    "shipping_date",
    "order_status",
]


def build_order_feature_table() -> pd.DataFrame:
    """Build one-row-per-order modeling table using only pre-shipment features."""
    orders = pd.read_csv(ORDERS_CSV, parse_dates=["order_date"])
    customers = pd.read_csv(CUSTOMERS_CSV, usecols=["customer_id", "customer_segment"])
    items = pd.read_csv(
        ORDER_ITEMS_CSV,
        usecols=[
            "order_id",
            "product_card_id",
            "order_item_quantity",
            "order_item_discount_rate",
            "net_sales",
        ],
    )
    products = pd.read_csv(
        PRODUCTS_CSV,
        usecols=["product_card_id", "category_name", "department_name"],
    )

    items = items.merge(products, on="product_card_id", how="left")

    # Dominant category/department per order (by highest line-item net sales)
    dominant = (
        items.sort_values(["order_id", "net_sales"], ascending=[True, False])
        .drop_duplicates(subset=["order_id"], keep="first")[
            ["order_id", "category_name", "department_name"]
        ]
        .rename(
            columns={
                "category_name": "primary_category",
                "department_name": "primary_department",
            }
        )
    )

    basket = (
        items.groupby("order_id", as_index=False)
        .agg(
            item_count=("order_item_quantity", "size"),
            total_quantity=("order_item_quantity", "sum"),
            avg_discount_rate=("order_item_discount_rate", "mean"),
            order_net_sales=("net_sales", "sum"),
        )
        .merge(dominant, on="order_id", how="left")
    )

    # Filter strictly to deliverable orders (exclude CANCELED & SUSPECTED_FRAUD)
    df = orders.loc[orders["is_deliverable"] == 1].copy()
    df = df.merge(customers, on="customer_id", how="left")
    df = df.merge(basket, on="order_id", how="left")

    # Extract calendar features known at order placement
    df["order_month_num"] = df["order_date"].dt.month
    df["order_dow"] = df["order_date"].dt.dayofweek
    df["order_hour"] = df["order_date"].dt.hour
    df["is_weekend"] = (df["order_dow"] >= 5).astype(int)

    # Drop all leakage columns immediately to guarantee zero accidental use
    df = df.drop(columns=[c for c in LEAKAGE_COLUMNS if c in df.columns])

    return df.sort_values("order_date").reset_index(drop=True)


def make_preprocessor(num_cols: list[str], cat_cols: list[str], dense: bool = False) -> ColumnTransformer:
    ohe = OneHotEncoder(handle_unknown="ignore", sparse_output=not dense)
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), num_cols),
            ("cat", ohe, cat_cols),
        ]
    )


def evaluate_model(name: str, model: Pipeline, X_test: pd.DataFrame, y_test: pd.Series) -> tuple[dict, np.ndarray, np.ndarray]:
    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]
    metrics = {
        "model": name,
        "accuracy": round(accuracy_score(y_test, y_pred), 4),
        "precision": round(precision_score(y_test, y_pred, zero_division=0), 4),
        "recall": round(recall_score(y_test, y_pred, zero_division=0), 4),
        "f1": round(f1_score(y_test, y_pred, zero_division=0), 4),
        "roc_auc": round(roc_auc_score(y_test, y_proba), 4),
    }
    return metrics, y_pred, y_proba


def plot_evaluation(
    roc_data: dict[str, tuple[np.ndarray, np.ndarray, float]],
    cm: np.ndarray,
    best_name: str,
    imp_df: pd.DataFrame,
    out_path: Path,
) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.2), dpi=160)
    fig.patch.set_facecolor("white")

    # Panel 1: ROC Curves
    ax = axes[0]
    colors = ["#7F8C8D", "#457B9D", "#2A9D8F", "#E76F51"]
    for (name, (fpr, tpr, auc)), col in zip(roc_data.items(), colors):
        ax.plot(fpr, tpr, lw=2.2, color=col, label=f"{name} (AUC = {auc:.3f})")
    ax.plot([0, 1], [0, 1], "--", lw=1.2, color="#B0BEC5")
    ax.set_title("ROC Curves (Chronological Holdout)", fontsize=11.5, fontweight="bold", pad=10)
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.legend(loc="lower right", fontsize=8.3, frameon=True)

    # Panel 2: Confusion Matrix (Best Model)
    ax = axes[1]
    im = ax.imshow(cm, cmap="Blues")
    ax.set_xticks([0, 1], ["Pred On-Time", "Pred Late"])
    ax.set_yticks([0, 1], ["Actual On-Time", "Actual Late"])
    ax.set_title(f"Confusion Matrix — {best_name}", fontsize=11.5, fontweight="bold", pad=10)
    ax.grid(False)
    thresh = cm.max() / 2
    for i in range(2):
        for j in range(2):
            pct = cm[i, j] / cm.sum() * 100
            ax.text(
                j,
                i,
                f"{cm[i, j]:,}\n({pct:.1f}%)",
                ha="center",
                va="center",
                fontsize=11,
                fontweight="bold",
                color="white" if cm[i, j] > thresh else "#1D2430",
            )
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    # Panel 3: Permutation Feature Importance (Top 10)
    ax = axes[2]
    top_imp = imp_df.head(10).iloc[::-1]
    bar_colors = ["#E76F51" if x >= top_imp["importance_mean"].max() * 0.5 else "#1E3A5F" for x in top_imp["importance_mean"]]
    ax.barh(top_imp["feature"], top_imp["importance_mean"], xerr=top_imp["importance_std"], color=bar_colors, alpha=0.92, capsize=3)
    ax.set_title("Top 10 Pre-Shipment Features\n(Permutation Importance on ROC-AUC)", fontsize=11.5, fontweight="bold", pad=10)
    ax.set_xlabel("Mean ROC-AUC Drop When Shuffled")

    fig.suptitle(
        "Phase 5 ML · Leak-Free Late-Delivery Risk Classifier (Pre-Shipment Features Only)",
        fontsize=14,
        fontweight="bold",
        y=1.02,
        color="#0F1E33",
    )
    plt.tight_layout()
    fig.savefig(out_path, bbox_inches="tight", dpi=160)
    plt.close(fig)


def main() -> None:
    df = build_order_feature_table()
    print(f"[DATA] Deliverable orders: {len(df):,} | Late share: {df['is_late'].mean():.4f}")

    num_cols = [
        "days_for_shipment_scheduled",
        "item_count",
        "total_quantity",
        "avg_discount_rate",
        "order_net_sales",
        "order_month_num",
        "order_dow",
        "order_hour",
        "is_weekend",
    ]
    cat_cols = [
        "shipping_mode",
        "market",
        "order_region",
        "payment_type",
        "customer_segment",
        "primary_department",
    ]
    feature_cols = num_cols + cat_cols

    # Double-check zero leakage columns slipped in
    overlap = set(feature_cols).intersection(LEAKAGE_COLUMNS)
    assert not overlap, f"Leakage columns detected: {overlap}"

    # Chronological 80/20 split (no random shuffling)
    split_idx = int(len(df) * 0.80)
    train_df = df.iloc[:split_idx]
    test_df = df.iloc[split_idx:]

    print(
        f"[SPLIT] Train: {len(train_df):,} orders ({train_df['order_date'].min().date()} -> {train_df['order_date'].max().date()}) | "
        f"Test: {len(test_df):,} orders ({test_df['order_date'].min().date()} -> {test_df['order_date'].max().date()})"
    )

    X_train, y_train = train_df[feature_cols], train_df["is_late"]
    X_test, y_test = test_df[feature_cols], test_df["is_late"]

    models: dict[str, Pipeline] = {
        "Majority Baseline": Pipeline(
            [("clf", DummyClassifier(strategy="most_frequent"))]
        ),
        "Logistic Regression": Pipeline(
            [
                ("prep", make_preprocessor(num_cols, cat_cols, dense=False)),
                ("clf", LogisticRegression(max_iter=1000, random_state=42)),
            ]
        ),
        "Random Forest": Pipeline(
            [
                ("prep", make_preprocessor(num_cols, cat_cols, dense=False)),
                (
                    "clf",
                    RandomForestClassifier(
                        n_estimators=250,
                        max_depth=14,
                        min_samples_leaf=20,
                        random_state=42,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
        "HistGradientBoosting": Pipeline(
            [
                ("prep", make_preprocessor(num_cols, cat_cols, dense=True)),
                (
                    "clf",
                    HistGradientBoostingClassifier(
                        max_depth=6,
                        learning_rate=0.06,
                        max_iter=200,
                        random_state=42,
                    ),
                ),
            ]
        ),
    }

    results = []
    roc_data = {}
    preds_map = {}

    for name, pipe in models.items():
        pipe.fit(X_train, y_train)
        metrics, y_pred, y_proba = evaluate_model(name, pipe, X_test, y_test)
        results.append(metrics)
        preds_map[name] = (y_pred, y_proba)
        fpr, tpr, _ = roc_curve(y_test, y_proba)
        roc_data[name] = (fpr, tpr, metrics["roc_auc"])
        print(f"  -> {name:22s} | Acc={metrics['accuracy']:.4f}  Prec={metrics['precision']:.4f}  Rec={metrics['recall']:.4f}  F1={metrics['f1']:.4f}  AUC={metrics['roc_auc']:.4f}")

    # Also check robustness on pre-shift test slice (before 2017-10 basket shift)
    pre_shift_mask = test_df["order_date"] < "2017-10-01"
    if pre_shift_mask.sum() > 0:
        print(f"\n[CHECK] Test rows before 2017-10 regime shift: {pre_shift_mask.sum():,} | after: {(~pre_shift_mask).sum():,}")
        best_tmp = max(results, key=lambda r: r["roc_auc"])["model"]
        y_pred_best, y_proba_best = preds_map[best_tmp]
        print(
            f"  -> {best_tmp} pre-2017-10 AUC={roc_auc_score(y_test[pre_shift_mask], y_proba_best[pre_shift_mask]):.4f} "
            f"| 2017-10+ AUC={roc_auc_score(y_test[~pre_shift_mask], y_proba_best[~pre_shift_mask]):.4f}"
        )

    metrics_df = pd.DataFrame(results).sort_values("roc_auc", ascending=False)
    metrics_path = TABLES_DIR / "ml_late_delivery_metrics.csv"
    metrics_df.to_csv(metrics_path, index=False)

    best_name = metrics_df.iloc[0]["model"]
    best_pipe = models[best_name]
    y_pred_best, _ = preds_map[best_name]
    cm = confusion_matrix(y_test, y_pred_best)

    # Permutation importance at the original (pre-OHE) feature level — easiest to interpret
    perm = permutation_importance(
        best_pipe,
        X_test,
        y_test,
        scoring="roc_auc",
        n_repeats=5,
        random_state=42,
        n_jobs=-1,
    )
    imp_df = (
        pd.DataFrame(
            {
                "feature": feature_cols,
                "importance_mean": perm.importances_mean,
                "importance_std": perm.importances_std,
            }
        )
        .sort_values("importance_mean", ascending=False)
        .reset_index(drop=True)
    )
    imp_path = TABLES_DIR / "ml_late_delivery_feature_importance.csv"
    imp_df.to_csv(imp_path, index=False)

    print(f"\n[BEST] {best_name} | Top 5 features:")
    print(imp_df.head(5).to_string(index=False))

    chart_path = CHARTS_DIR / "11_ml_late_delivery_eval.png"
    plot_evaluation(roc_data, cm, best_name, imp_df, chart_path)

    print(f"\n[SAVED] {metrics_path}")
    print(f"[SAVED] {imp_path}")
    print(f"[SAVED] {chart_path}")


if __name__ == "__main__":
    main()
