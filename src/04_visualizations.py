"""Phase 3: Generate 10 annotated Matplotlib charts saved to outputs/charts/."""

from __future__ import annotations

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

from config import CHARTS_DIR, TABLES_DIR

# Clean visual palette (colorblind-friendly muted tones)
PRIMARY = "#1D4E89"
SECONDARY = "#4A90A4"
ACCENT = "#D95F02"
DANGER = "#B22222"
SUCCESS = "#2E8B57"
NEUTRAL = "#7F8C8D"

plt.rcParams.update(
    {
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#CCCCCC",
        "axes.grid": True,
        "grid.color": "#EEEEEE",
        "grid.linewidth": 0.8,
        "font.size": 10,
        "axes.titlesize": 12,
        "axes.labelsize": 10,
        "savefig.dpi": 200,
    }
)


def add_header_footer(fig: plt.Figure, title: str, takeaway: str, footer: str = "Source: DataCo Supply Chain Dataset | Grain noted in title/axis") -> None:
    fig.suptitle(title, fontsize=14, fontweight="bold", x=0.04, ha="left", y=0.97)
    fig.text(0.04, 0.915, takeaway, fontsize=10, color="#444444", style="italic", ha="left", parse_math=False)
    fig.text(0.04, 0.015, footer, fontsize=8, color="#777777", ha="left", parse_math=False)


def fmt_millions(x: float, _pos=None) -> str:
    if abs(x) >= 1e6:
        return f"${x / 1e6:.1f}M"
    if abs(x) >= 1e3:
        return f"${x / 1e3:.0f}K"
    return f"${x:.0f}"


def chart_01_shipping_mode() -> None:
    df = pd.read_csv(TABLES_DIR / "kpi_by_shipping_mode.csv").sort_values("late_rate_pct", ascending=False)
    worst = df.iloc[0]
    best = df.iloc[-1]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5.5))
    colors = [DANGER if m == worst["shipping_mode"] else PRIMARY for m in df["shipping_mode"]]
    bars = ax1.bar(df["shipping_mode"], df["late_rate_pct"], color=colors, width=0.6)
    ax1.set_title("Late Delivery Rate (%) — Deliverable Orders")
    ax1.set_ylabel("Late Delivery Rate (%)")
    ax1.set_ylim(0, max(df["late_rate_pct"]) * 1.25)
    for bar, val in zip(bars, df["late_rate_pct"]):
        ax1.text(bar.get_x() + bar.get_width() / 2, val + 1.2, f"{val:.1f}%", ha="center", fontweight="bold")
    ax1.tick_params(axis="x", rotation=15)

    x = np.arange(len(df))
    w = 0.36
    b1 = ax2.bar(x - w / 2, df["avg_scheduled_days"], w, label="Scheduled (days)", color=SECONDARY)
    b2 = ax2.bar(x + w / 2, df["avg_actual_days"], w, label="Actual (days)", color=ACCENT)
    ax2.set_title("Scheduled vs. Actual Shipping Days")
    ax2.set_xticks(x)
    ax2.set_xticklabels(df["shipping_mode"], rotation=15)
    ax2.set_ylabel("Average Days")
    ax2.legend(frameon=False)
    for bar in list(b1) + list(b2):
        ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.08, f"{bar.get_height():.2f}", ha="center", fontsize=8.5)

    takeaway = (
        f"{worst['shipping_mode']} misses SLA most often ({worst['late_rate_pct']:.1f}% late, "
        f"+{worst['avg_delay_days']:.2f}d avg delay) vs. {best['shipping_mode']} ({best['late_rate_pct']:.1f}% late)."
    )
    add_header_footer(fig, "1. Shipping Mode SLA Performance & Reliability (PS3)", takeaway)
    fig.tight_layout(rect=[0.02, 0.04, 0.98, 0.89])
    fig.savefig(CHARTS_DIR / "01_late_rate_by_shipping_mode.png")
    plt.close(fig)


def chart_02_top_regions_late() -> None:
    df = pd.read_csv(TABLES_DIR / "kpi_by_region.csv").sort_values("late_orders", ascending=True).tail(12)
    top = df.iloc[-1]

    fig, ax = plt.subplots(figsize=(11, 6.2))
    bars = ax.barh(df["order_region"], df["late_orders"], color=PRIMARY, height=0.68)
    ax.set_xlabel("Late Deliverable Orders (Count)")
    ax.set_title("Top 12 Regions by Late Delivery Volume")
    ax.set_xlim(0, df["late_orders"].max() * 1.25)
    for bar, (_, row) in zip(bars, df.iterrows()):
        ax.text(
            bar.get_width() + df["late_orders"].max() * 0.015,
            bar.get_y() + bar.get_height() / 2,
            f"{int(row['late_orders']):,} ({row['late_rate_pct']:.1f}%)",
            va="center",
            fontsize=8.5,
        )

    takeaway = (
        f"{top['order_region']} drives the largest volume of late orders "
        f"({int(top['late_orders']):,} orders, {top['late_rate_pct']:.1f}% late rate)."
    )
    add_header_footer(fig, "2. Top 12 Regions Driving Late Delivery Volume (PS1)", takeaway)
    fig.tight_layout(rect=[0.02, 0.04, 0.98, 0.89])
    fig.savefig(CHARTS_DIR / "02_top_regions_late_deliveries.png")
    plt.close(fig)


def chart_03_heatmap_region_mode() -> None:
    df = pd.read_csv(TABLES_DIR / "kpi_by_region_mode.csv")
    pivot = df.pivot(index="order_region", columns="shipping_mode", values="late_rate_pct")
    # Order rows by average late rate desc
    pivot = pivot.loc[pivot.mean(axis=1).sort_values(ascending=False).index]

    fig, ax = plt.subplots(figsize=(11, 8.5))
    im = ax.imshow(pivot.values, aspect="auto", cmap="YlOrRd", vmin=0, vmax=100)
    ax.set_xticks(np.arange(len(pivot.columns)))
    ax.set_xticklabels(pivot.columns, rotation=15)
    ax.set_yticks(np.arange(len(pivot.index)))
    ax.set_yticklabels(pivot.index, fontsize=8.5)
    ax.grid(False)

    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            val = pivot.iat[i, j]
            if pd.notna(val):
                color = "white" if val >= 65 else "black"
                ax.text(j, i, f"{val:.0f}%", ha="center", va="center", color=color, fontsize=7.5)

    cbar = fig.colorbar(im, ax=ax, shrink=0.8)
    cbar.set_label("Late Delivery Rate (%)")

    worst_col = pivot.mean(axis=0).idxmax()
    worst_val = pivot.mean(axis=0).max()
    takeaway = f"Delays are systemic in {worst_col} (avg {worst_val:.1f}% late across regions), indicating a structural SLA mismatch."
    add_header_footer(fig, "3. Late Delivery Rate Heatmap: Region x Shipping Mode (PS1 & PS3)", takeaway)
    fig.tight_layout(rect=[0.02, 0.04, 0.96, 0.89])
    fig.savefig(CHARTS_DIR / "03_late_rate_heatmap_region_mode.png")
    plt.close(fig)


def chart_04_monthly_trend() -> None:
    df = pd.read_csv(TABLES_DIR / "monthly_trend_mom.csv").sort_values("order_month")
    x = np.arange(len(df))
    labels = df["order_month"].tolist()
    step = max(1, len(labels) // 12)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 6.8), sharex=True)
    ax1.bar(x, df["total_orders"], color=SECONDARY, alpha=0.85, label="Total Orders")
    ax1.set_ylabel("Total Orders")
    ax1.set_title("Monthly Order Volume")

    ax2.plot(x, df["late_rate_pct"], marker="o", markersize=4, linewidth=2, color=DANGER, label="Late Rate (%)")
    avg_late = df["late_rate_pct"].mean()
    ax2.axhline(avg_late, color=NEUTRAL, linestyle="--", linewidth=1, label=f"Overall Avg ({avg_late:.1f}%)")
    ax2.set_ylabel("Late Delivery Rate (%)")
    ax2.set_title("Monthly Late Delivery Rate (%)")
    ax2.set_xticks(x[::step])
    ax2.set_xticklabels(labels[::step], rotation=30, ha="right")
    ax2.legend(frameon=False, loc="best")

    peak_row = df.loc[df["late_rate_pct"].idxmax()]
    takeaway = (
        f"Monthly late rate stayed stable around {avg_late:.1f}% (peak: {peak_row['late_rate_pct']:.1f}% in {peak_row['order_month']}); "
        f"order volume rose +22% from 2017-10 as basket size fell from 3.00 to 1.02 items/order."
    )
    add_header_footer(fig, "4. Monthly Order Volume & Late Delivery Rate Trend", takeaway)
    fig.tight_layout(rect=[0.02, 0.04, 0.98, 0.89])
    fig.savefig(CHARTS_DIR / "04_monthly_late_rate_and_orders.png")
    plt.close(fig)


def chart_05_cost_of_delay() -> None:
    df = pd.read_csv(TABLES_DIR / "cost_of_delay_summary.csv")
    order_pref = ["Late Delivery (Exposed)", "On-Time / Early Delivery", "Canceled / Suspected Fraud"]
    df["sort_key"] = df["delivery_outcome"].map({k: i for i, k in enumerate(order_pref)})
    df = df.sort_values("sort_key")

    color_map = {
        "On-Time / Early Delivery": SUCCESS,
        "Late Delivery (Exposed)": ACCENT,
        "Canceled / Suspected Fraud": DANGER,
    }
    colors = [color_map.get(k, NEUTRAL) for k in df["delivery_outcome"]]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5.5))
    b1 = ax1.bar(df["delivery_outcome"], df["net_sales"], color=colors, width=0.58)
    ax1.set_title("Net Revenue by Delivery Outcome")
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(fmt_millions))
    ax1.set_ylim(0, df["net_sales"].max() * 1.25)
    ax1.tick_params(axis="x", rotation=12)
    for bar, (_, row) in zip(b1, df.iterrows()):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + df["net_sales"].max() * 0.02,
            f"${row['net_sales']/1e6:.2f}M\n({row['share_of_sales_pct']:.1f}%)",
            ha="center",
            fontsize=8.5,
            fontweight="bold",
        )

    b2 = ax2.bar(df["delivery_outcome"], df["total_profit"], color=colors, width=0.58)
    ax2.set_title("Total Profit by Delivery Outcome")
    ax2.yaxis.set_major_formatter(mticker.FuncFormatter(fmt_millions))
    ax2.set_ylim(0, df["total_profit"].max() * 1.25)
    ax2.tick_params(axis="x", rotation=12)
    for bar, (_, row) in zip(b2, df.iterrows()):
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + df["total_profit"].max() * 0.02,
            f"${row['total_profit']/1e6:.2f}M\n({row['share_of_profit_pct']:.1f}%)",
            ha="center",
            fontsize=8.5,
            fontweight="bold",
        )

    late_row = df[df["delivery_outcome"] == "Late Delivery (Exposed)"]
    cf_row = df[df["delivery_outcome"] == "Canceled / Suspected Fraud"]
    late_sales = float(late_row["net_sales"].iloc[0]) if not late_row.empty else 0.0
    cf_sales = float(cf_row["net_sales"].iloc[0]) if not cf_row.empty else 0.0
    takeaway = f"${late_sales/1e6:.2f}M in net revenue is exposed to late deliveries, while ${cf_sales/1e6:.2f}M is lost to canceled/fraud orders."
    add_header_footer(fig, "5. Financial Exposure: Late vs. On-Time vs. Canceled/Fraud Orders (PS5)", takeaway)
    fig.tight_layout(rect=[0.02, 0.04, 0.98, 0.89])
    fig.savefig(CHARTS_DIR / "05_cost_of_delay_exposure.png")
    plt.close(fig)


def chart_06_unprofitable_categories() -> None:
    df = pd.read_csv(TABLES_DIR / "kpi_by_category.csv").sort_values("gross_negative_profit", ascending=True).head(12)
    df = df.sort_values("gross_negative_profit", ascending=False)
    worst = df.iloc[-1]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 6.2), sharey=True)
    ax1.barh(df["category_name"], df["gross_negative_profit"].abs(), color=DANGER, height=0.65)
    ax1.set_title("Gross Loss on Negative-Profit Items ($)")
    ax1.xaxis.set_major_formatter(mticker.FuncFormatter(fmt_millions))
    ax1.set_xlabel("Total Negative Profit (Absolute $)")

    ax2.barh(df["category_name"], df["unprofitable_item_pct"], color=ACCENT, height=0.65)
    ax2.set_title("Share of Items with Negative Profit (%)")
    ax2.set_xlabel("Unprofitable Line Items (%)")
    ax2.set_xlim(0, max(df["unprofitable_item_pct"]) * 1.25)
    for i, val in enumerate(df["unprofitable_item_pct"]):
        ax2.text(val + 0.4, i, f"{val:.1f}%", va="center", fontsize=8.5)

    takeaway = (
        f"{worst['category_name']} accumulates the largest gross loss on unprofitable items "
        f"(${abs(worst['gross_negative_profit']):,.0f}; {worst['unprofitable_item_pct']:.1f}% loss-making rows)."
    )
    add_header_footer(fig, "6. Top 12 Categories by Loss on Unprofitable Line Items (PS6)", takeaway)
    fig.tight_layout(rect=[0.02, 0.04, 0.98, 0.89])
    fig.savefig(CHARTS_DIR / "06_top_unprofitable_categories.png")
    plt.close(fig)


def chart_07_discount_profit_margin() -> None:
    df = pd.read_csv(TABLES_DIR / "kpi_by_discount_band.csv")
    order = ["0%", "1-5%", "6-10%", "11-15%", "16-20%", "21%+"]
    df["order"] = df["discount_band"].map({k: i for i, k in enumerate(order)})
    df = df.sort_values("order").dropna(subset=["order"])

    fig, ax1 = plt.subplots(figsize=(10.5, 5.5))
    x = np.arange(len(df))
    bars = ax1.bar(x, df["profit_margin_pct"], color=PRIMARY, width=0.55, label="Profit Margin (%)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(df["discount_band"])
    ax1.set_xlabel("Discount Rate Band")
    ax1.set_ylabel("Weighted Profit Margin (%)", color=PRIMARY)
    ax1.axhline(0, color="#333333", linewidth=0.8)
    for bar, val in zip(bars, df["profit_margin_pct"]):
        ax1.text(bar.get_x() + bar.get_width() / 2, val + (0.4 if val >= 0 else -1.2), f"{val:.1f}%", ha="center", fontsize=8.5, fontweight="bold")

    ax2 = ax1.twinx()
    ax2.spines["top"].set_visible(False)
    ax2.plot(x, df["unprofitable_item_pct"], color=DANGER, marker="o", linewidth=2, label="Unprofitable Items (%)")
    ax2.set_ylabel("Unprofitable Items (%)", color=DANGER)
    ax2.set_ylim(0, max(df["unprofitable_item_pct"].max() * 1.35, 10))

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, frameon=False, loc="upper left")

    best_band = df.loc[df["profit_margin_pct"].idxmax(), "discount_band"]
    worst_band = df.loc[df["profit_margin_pct"].idxmin(), "discount_band"]
    takeaway = f"Profit margin peaks in the {best_band} discount band and drops lowest in {worst_band}; check whether deep discounts lift volume or erode margin."
    add_header_footer(fig, "7. Profit Margin & Loss-Row Share by Discount Band (PS6)", takeaway)
    fig.tight_layout(rect=[0.02, 0.04, 0.98, 0.89])
    fig.savefig(CHARTS_DIR / "07_discount_band_profit_margin.png")
    plt.close(fig)


def chart_08_region_bubble() -> None:
    df = pd.read_csv(TABLES_DIR / "kpi_by_region.csv")
    fig, ax = plt.subplots(figsize=(11.5, 6.8))

    markets = df["market"].unique()
    cmap = plt.get_cmap("tab10")
    for idx, market in enumerate(markets):
        sub = df[df["market"] == market]
        sizes = np.clip(sub["net_sales"] / df["net_sales"].max() * 900, 60, 900)
        ax.scatter(
            sub["late_rate_pct"],
            sub["profit_margin_pct"],
            s=sizes,
            alpha=0.75,
            color=cmap(idx % 10),
            edgecolors="white",
            linewidth=0.8,
            label=market,
        )

    # Label top 8 regions by net sales
    for _, row in df.nlargest(8, "net_sales").iterrows():
        ax.annotate(
            row["order_region"],
            (row["late_rate_pct"], row["profit_margin_pct"]),
            xytext=(6, 4),
            textcoords="offset points",
            fontsize=8,
            color="#222222",
        )

    ax.axvline(df["late_rate_pct"].median(), color=NEUTRAL, linestyle="--", linewidth=0.9)
    ax.axhline(df["profit_margin_pct"].median(), color=NEUTRAL, linestyle="--", linewidth=0.9)
    ax.set_xlabel("Late Delivery Rate (%) — Deliverable Orders")
    ax.set_ylabel("Weighted Profit Margin (%)")
    ax.set_ylim(df["profit_margin_pct"].min() - 0.5, df["profit_margin_pct"].max() + 0.9)
    legend = ax.legend(
        title="Market (bubble size = Net Sales)",
        frameon=True,
        loc="upper center",
        ncol=5,
        fontsize=8.5,
        borderpad=0.5,
    )
    for handle in legend.legend_handles:
        handle.set_sizes([70])

    takeaway = "Bottom-right quadrant regions combine above-median delays with below-median profit margin — highest-priority targets."
    add_header_footer(fig, "8. Region Comparison: Late Rate vs. Profit Margin (PS8)", takeaway)
    fig.tight_layout(rect=[0.02, 0.04, 0.98, 0.89])
    fig.savefig(CHARTS_DIR / "08_market_profit_vs_late_rate.png")
    plt.close(fig)


def chart_09_order_status() -> None:
    df = pd.read_csv(TABLES_DIR / "kpi_by_order_status.csv").sort_values("total_orders", ascending=True)
    total = df["total_orders"].sum()
    df["share_pct"] = df["total_orders"] / total * 100

    risk_statuses = {"CANCELED", "SUSPECTED_FRAUD", "ON_HOLD", "PAYMENT_REVIEW"}
    colors = [DANGER if s in risk_statuses else PRIMARY for s in df["order_status"]]

    fig, ax = plt.subplots(figsize=(10.5, 5.8))
    bars = ax.barh(df["order_status"], df["total_orders"], color=colors, height=0.65)
    ax.set_xlabel("Orders (Count)")
    ax.set_xlim(0, df["total_orders"].max() * 1.25)
    for bar, (_, row) in zip(bars, df.iterrows()):
        ax.text(
            bar.get_width() + df["total_orders"].max() * 0.015,
            bar.get_y() + bar.get_height() / 2,
            f"{int(row['total_orders']):,} ({row['share_pct']:.1f}%)",
            va="center",
            fontsize=8.5,
        )

    risk_share = df[df["order_status"].isin(risk_statuses)]["share_pct"].sum()
    takeaway = f"Risk statuses (CANCELED, SUSPECTED_FRAUD, ON_HOLD, PAYMENT_REVIEW — red) represent {risk_share:.1f}% of all orders."
    add_header_footer(fig, "9. Order Status Distribution Highlighting Operational Risk (PS11)", takeaway)
    fig.tight_layout(rect=[0.02, 0.04, 0.98, 0.89])
    fig.savefig(CHARTS_DIR / "09_order_status_breakdown.png")
    plt.close(fig)


def chart_10_fraud_cancel_drivers() -> None:
    pay = pd.read_csv(TABLES_DIR / "kpi_by_payment_type.csv").sort_values("fraud_rate_pct", ascending=False)
    mkt = pd.read_csv(TABLES_DIR / "kpi_by_market.csv").sort_values("at_risk_rate_pct", ascending=False)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 5.5))
    x1 = np.arange(len(pay))
    w = 0.36
    ax1.bar(x1 - w / 2, pay["fraud_rate_pct"], w, color=DANGER, label="Suspected Fraud %")
    ax1.bar(x1 + w / 2, pay["cancel_rate_pct"], w, color=ACCENT, label="Canceled %")
    ax1.set_xticks(x1)
    ax1.set_xticklabels(pay["payment_type"], rotation=15)
    ax1.set_ylabel("Share of Orders (%)")
    ax1.set_title("Fraud & Cancellation Rate by Payment Type")
    ax1.legend(frameon=False)

    x2 = np.arange(len(mkt))
    ax2.bar(x2 - w / 2, mkt["fraud_rate_pct"], w, color=DANGER, label="Suspected Fraud %")
    ax2.bar(x2 + w / 2, mkt["cancel_rate_pct"], w, color=ACCENT, label="Canceled %")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(mkt["market"], rotation=15)
    ax2.set_ylabel("Share of Orders (%)")
    ax2.set_title("Fraud & Cancellation Rate by Market")
    ax2.set_ylim(0, max(mkt["fraud_rate_pct"].max(), mkt["cancel_rate_pct"].max()) * 1.32)
    ax2.legend(frameon=False, ncol=2, loc="upper center")

    top_pay = pay.iloc[0]
    takeaway = f"{top_pay['payment_type']} shows the highest suspected-fraud rate ({top_pay['fraud_rate_pct']:.2f}% of orders); use this to focus payment-screening controls."
    add_header_footer(fig, "10. Suspected Fraud & Cancellation Concentration (PS11)", takeaway)
    fig.tight_layout(rect=[0.02, 0.04, 0.98, 0.89])
    fig.savefig(CHARTS_DIR / "10_fraud_cancel_by_payment_and_market.png")
    plt.close(fig)


def main() -> None:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    builders = [
        chart_01_shipping_mode,
        chart_02_top_regions_late,
        chart_03_heatmap_region_mode,
        chart_04_monthly_trend,
        chart_05_cost_of_delay,
        chart_06_unprofitable_categories,
        chart_07_discount_profit_margin,
        chart_08_region_bubble,
        chart_09_order_status,
        chart_10_fraud_cancel_drivers,
    ]
    for fn in builders:
        fn()
        print(f"[CHART] Generated {fn.__name__}")
    print(f"\n[DONE] Saved {len(builders)} charts to {CHARTS_DIR}")


if __name__ == "__main__":
    main()
