"""Phase 5 (ML): Monthly demand forecasting for top categories.

Important data-quality finding discovered during EDA:
    From 2017-10 onward, DataCo's product catalog switches abruptly — the
    historical top 5 categories (Cleats, Women's Apparel, Indoor/Outdoor Games,
    Cardio Equipment, Shop By Sport) drop to 0 units from 2017-11 to 2018-01,
    while basket size collapses from 3.00 to 1.02 items/order.

    Therefore, model evaluation uses a clean chronological split strictly inside
    the stable catalog regime:
        - Train: 2015-01 to 2017-03 (27 months)
        - Test : 2017-04 to 2017-09 (6 months)
    And the chart explicitly shades 2017-10 to 2018-01 as the catalog shift!

Models compared (recursive multi-step forecasting, no target leakage):
    1. Seasonal Naive (lag-12: same month last year)
    2. 3-Month Rolling Mean (lagged, recursively updated)
    3. Ridge Regression with lag features (lag_1, lag_2, lag_3, lag_12) + cyclical month

Outputs:
    - outputs/charts/12_ml_demand_forecast.png
    - outputs/tables/ml_demand_forecast_metrics.csv
    - outputs/tables/ml_demand_forecast_predictions.csv
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, root_mean_squared_error

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from config import CHARTS_DIR, ORDER_ITEMS_CSV, ORDERS_CSV, PRODUCTS_CSV, TABLES_DIR

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
    }
)

TRAIN_END = "2017-03"
TEST_START = "2017-04"
TEST_END = "2017-09"
SHIFT_START = "2017-10"


def mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    mask = y_true != 0
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100)


def build_monthly_series() -> tuple[pd.DataFrame, list[str]]:
    orders = pd.read_csv(ORDERS_CSV, usecols=["order_id", "order_month"])
    items = pd.read_csv(ORDER_ITEMS_CSV, usecols=["order_id", "product_card_id", "order_item_quantity"])
    products = pd.read_csv(PRODUCTS_CSV, usecols=["product_card_id", "category_name"])

    merged = (
        items.merge(orders, on="order_id", how="left")
        .merge(products, on="product_card_id", how="left")
    )

    top5 = (
        merged.groupby("category_name")["order_item_quantity"]
        .sum()
        .nlargest(5)
        .index.tolist()
    )

    piv = merged.pivot_table(
        index="order_month",
        columns="category_name",
        values="order_item_quantity",
        aggfunc="sum",
        fill_value=0,
    ).sort_index()

    df = piv[top5].copy()
    df["Total Portfolio"] = piv.sum(axis=1)
    return df, ["Total Portfolio"] + top5


def forecast_seasonal_naive(history: list[float], horizon: int) -> np.ndarray:
    """Predict month t as value at t-12."""
    preds = []
    buf = list(history)
    for _ in range(horizon):
        pred = buf[-12]
        preds.append(pred)
        buf.append(pred)
    return np.array(preds, dtype=float)


def forecast_rolling_mean(history: list[float], horizon: int, window: int = 3) -> np.ndarray:
    """Recursive 3-month rolling average forecast."""
    preds = []
    buf = list(history)
    for _ in range(horizon):
        pred = float(np.mean(buf[-window:]))
        preds.append(pred)
        buf.append(pred)
    return np.array(preds, dtype=float)


def _lag_row(buf: list[float], month_num: int) -> list[float]:
    return [
        buf[-1],
        buf[-2],
        buf[-3],
        buf[-12],
        np.sin(2 * np.pi * month_num / 12.0),
        np.cos(2 * np.pi * month_num / 12.0),
    ]


def forecast_ridge_lags(series: pd.Series, train_end: str, horizon: int) -> np.ndarray:
    """Fit Ridge regression on lag_1, lag_2, lag_3, lag_12 + cyclical month."""
    train = series.loc[:train_end]
    dates = pd.to_datetime(train.index + "-01")
    vals = train.values.astype(float)

    X_rows, y_rows = [], []
    for i in range(12, len(vals)):
        m = int(dates[i].month)
        X_rows.append(
            [
                vals[i - 1],
                vals[i - 2],
                vals[i - 3],
                vals[i - 12],
                np.sin(2 * np.pi * m / 12.0),
                np.cos(2 * np.pi * m / 12.0),
            ]
        )
        y_rows.append(vals[i])

    model = Ridge(alpha=10.0)
    model.fit(np.array(X_rows), np.array(y_rows))

    buf = list(vals)
    last_date = dates[-1]
    preds = []
    for step in range(1, horizon + 1):
        fut_date = last_date + pd.DateOffset(months=step)
        row = np.array([_lag_row(buf, int(fut_date.month))])
        pred = max(0.0, float(model.predict(row)[0]))
        preds.append(pred)
        buf.append(pred)
    return np.array(preds, dtype=float)


def plot_forecasts(monthly_df: pd.DataFrame, pred_df: pd.DataFrame, series_list: list[str], out_path: Path) -> None:
    fig, axes = plt.subplots(2, 3, figsize=(16.5, 9.2), dpi=160)
    fig.patch.set_facecolor("white")
    months = monthly_df.index.tolist()
    x_idx = np.arange(len(months))
    test_idx = [months.index(m) for m in monthly_df.loc[TEST_START:TEST_END].index]
    shift_start_i = months.index(SHIFT_START)

    for ax, col in zip(axes.flat, series_list):
        y = monthly_df[col].values
        ax.plot(x_idx, y, color="#1E3A5F", lw=2.0, marker="o", ms=3.2, label="Actual")

        sub = pred_df[pred_df["series"] == col]
        for model_name, color, ls in [
            ("Seasonal Naive (lag-12)", "#95A5A6", "--"),
            ("3-Mo Rolling Mean", "#2A9D8F", "-."),
            ("Ridge Lag Model", "#E76F51", "-"),
        ]:
            vals = sub[sub["model"] == model_name]["predicted"].values
            ax.plot(test_idx, vals, color=color, lw=2.1, linestyle=ls, label=model_name)

        # Highlight evaluation window & catalog shift
        ax.axvspan(test_idx[0], test_idx[-1], color="#E9C46A", alpha=0.18, label="Test (2017-04..09)")
        ax.axvspan(shift_start_i, len(months) - 1, color="#C0392B", alpha=0.12, label="Catalog Shift (2017-10+)")

        ax.set_title(col, fontsize=11.5, fontweight="bold", pad=8)
        ticks = list(range(0, len(months), 6))
        ax.set_xticks(ticks, [months[t] for t in ticks], rotation=30, fontsize=8.5)
        ax.set_ylabel("Units Sold")

    handles, labels = axes.flat[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.96), ncol=6, frameon=True, fontsize=9)
    fig.suptitle(
        "Phase 5 ML · Monthly Demand Forecasting (Top 5 Categories + Total Portfolio)",
        fontsize=14.5,
        fontweight="bold",
        y=1.01,
        color="#0F1E33",
    )
    fig.text(
        0.5,
        -0.01,
        "Note: Evaluation uses stable catalog regime (Train: 2015-01..2017-03 | Test: 2017-04..2017-09). "
        "Historical top-5 categories drop to 0 units after 2017-10 due to a catalog regime shift.",
        ha="center",
        fontsize=9.2,
        color="#52606D",
        style="italic",
    )
    plt.tight_layout(rect=[0, 0.01, 1, 0.93])
    fig.savefig(out_path, bbox_inches="tight", dpi=160)
    plt.close(fig)


def main() -> None:
    monthly_df, series_list = build_monthly_series()
    test_months = monthly_df.loc[TEST_START:TEST_END].index.tolist()
    horizon = len(test_months)

    metric_rows = []
    pred_rows = []

    print(f"[SPLIT] Train: 2015-01 -> {TRAIN_END} ({len(monthly_df.loc[:TRAIN_END])} mo) | Test: {TEST_START} -> {TEST_END} ({horizon} mo)")

    for col in series_list:
        series = monthly_df[col]
        hist = series.loc[:TRAIN_END].values.tolist()
        y_true = series.loc[TEST_START:TEST_END].values.astype(float)

        forecasts = {
            "Seasonal Naive (lag-12)": forecast_seasonal_naive(hist, horizon),
            "3-Mo Rolling Mean": forecast_rolling_mean(hist, horizon, window=3),
            "Ridge Lag Model": forecast_ridge_lags(series, TRAIN_END, horizon),
        }

        print(f"\n[{col}]")
        for mname, y_pred in forecasts.items():
            mae_val = mean_absolute_error(y_true, y_pred)
            rmse_val = root_mean_squared_error(y_true, y_pred)
            mape_val = mape(y_true, y_pred)
            metric_rows.append(
                {
                    "series": col,
                    "model": mname,
                    "mae": round(mae_val, 2),
                    "rmse": round(rmse_val, 2),
                    "mape_pct": round(mape_val, 2),
                }
            )
            for mo, act, prd in zip(test_months, y_true, y_pred):
                pred_rows.append(
                    {
                        "series": col,
                        "order_month": mo,
                        "model": mname,
                        "actual": round(float(act), 1),
                        "predicted": round(float(prd), 1),
                    }
                )
            print(f"  -> {mname:24s} | MAE={mae_val:7.1f}  RMSE={rmse_val:7.1f}  MAPE={mape_val:5.2f}%")

    metrics_df = pd.DataFrame(metric_rows)
    preds_df = pd.DataFrame(pred_rows)

    metrics_path = TABLES_DIR / "ml_demand_forecast_metrics.csv"
    preds_path = TABLES_DIR / "ml_demand_forecast_predictions.csv"
    chart_path = CHARTS_DIR / "12_ml_demand_forecast.png"

    metrics_df.to_csv(metrics_path, index=False)
    preds_df.to_csv(preds_path, index=False)
    plot_forecasts(monthly_df, preds_df, series_list, chart_path)

    print(f"\n[SAVED] {metrics_path}")
    print(f"[SAVED] {preds_path}")
    print(f"[SAVED] {chart_path}")


if __name__ == "__main__":
    main()
