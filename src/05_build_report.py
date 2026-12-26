"""Build a self-contained, recruiter-friendly visual HTML report (report.html)."""

from __future__ import annotations

import base64
import html
from pathlib import Path

import pandas as pd

from config import CHARTS_DIR, PROJECT_ROOT, TABLES_DIR

REPORT_PATH = PROJECT_ROOT / "report.html"

CHART_SECTIONS = [
    ("01_late_rate_by_shipping_mode.png", "PS3 · Shipping Mode SLA Performance", "First Class misses SLA 100.0% of the time (1.0d scheduled vs. 2.0d actual), while Standard Class is the most reliable tier (39.85% late). Yet First Class is faster than Standard and earns the highest profit/order ($63.81)."),
    ("02_top_regions_late_deliveries.png", "PS1 · Top 12 Regions by Late Volume", "Western Europe (5,585 late orders, 58.4%) and Central America (5,156, 57.3%) generate the highest late volume, making top-volume regions the highest-leverage audit targets."),
    ("03_late_rate_heatmap_region_mode.png", "PS1 & PS3 · Region × Shipping Mode Heatmap", "Every region shows the exact same vertical banding—proving delays stem from shipping-tier SLAs rather than isolated regional logistics failures."),
    ("04_monthly_late_rate_and_orders.png", "Trend · Monthly Orders & Late Rate (2015–2018)", "Late rate remained steady (~55%–60%) every month. Starting 2017-10, order count rose +22% while basket size collapsed from 3.00 to 1.02 items/order, slashing Jan 2018 net sales to $298K."),
    ("05_cost_of_delay_exposure.png", "PS5 · Cost of Delay Exposure", "$18.08M net sales (54.7%, $2.14M profit) are exposed to late deliveries, whereas $1.41M (4.3%, $160.5K profit) are directly lost on CANCELED and SUSPECTED_FRAUD orders."),
    ("06_top_unprofitable_categories.png", "PS6 · Top 12 Loss-Making Categories", "All 50 categories are net profitable overall, yet 18.71% of line items lose money (-$3.88M gross loss). High-volume categories like Fishing (-$729K) and Cleats (-$453K) drive the dollar leak."),
    ("07_discount_band_profit_margin.png", "PS6 · Profit Margin by Discount Band", "Weighted profit margin tapers from 13.09% (0% discount) to 11.65% (21%+ discount), while loss-row share edges up from 18.38% to 19.03%."),
    ("08_market_profit_vs_late_rate.png", "PS8 · Region Comparison: Late Rate vs. Profit Margin", "Bottom-right quadrant regions (notably Western Europe & Pacific Asia subregions) combine above-median delays with below-median margin."),
    ("09_order_status_breakdown.png", "PS11 · Order Status Distribution", "10.92% of all orders (7,183 / 65,752) sit in risk statuses: ON_HOLD (5.51%), SUSPECTED_FRAUD (2.26%), CANCELED (2.08%), and PAYMENT_REVIEW (1.07%)."),
    ("10_fraud_cancel_by_payment_and_market.png", "PS11 · Fraud & Cancellation Concentration", "100% of CANCELED (1,367) and SUSPECTED_FRAUD (1,488) orders occur on TRANSFER (15.79% combined rate). DEBIT holds 100% of ON_HOLD; PAYMENT holds 100% of PAYMENT_REVIEW; CASH is 100% CLOSED."),
    ("11_ml_late_delivery_eval.png", "Phase 5 ML · Late-Delivery Risk Classifier (Leak-Free)", "Random Forest achieves ROC-AUC 0.777 (89.7% precision) on a chronological holdout using pre-shipment features only. Permutation importance uncovered a hard 12:00 noon cutoff on Same Day orders: 0% late before noon vs. 100% late from 12:00–23:59."),
    ("12_ml_demand_forecast.png", "Phase 5 ML · Monthly Demand Forecasting", "Evaluated on the stable catalog regime (2017-04..09), winning models achieve 3.97%–5.02% MAPE across Total Portfolio and the top 5 categories (Ridge Lag wins 4 of 6). After 2017-10, the catalog switches abruptly and historical top-5 categories drop to zero."),
]


def img_to_data_uri(path: Path) -> str:
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{data}"


def build_kpi_map() -> dict[str, float]:
    df = pd.read_csv(TABLES_DIR / "kpi_headline.csv")
    return dict(zip(df["metric"], df["value"]))


def main() -> None:
    k = build_kpi_map()
    cards = [
        ("Total Orders", f"{int(k['total_orders']):,}", f"{int(k['total_line_items']):,} line items"),
        ("Net Sales", f"${k['total_net_sales']/1e6:.2f}M", f"${k['total_gross_sales']/1e6:.2f}M gross"),
        ("Total Profit", f"${k['total_profit']/1e6:.2f}M", f"{k['weighted_profit_margin_pct']:.2f}% weighted margin"),
        ("Profit / Order", f"${k['profit_per_order']:.2f}", "Order-grain average"),
        ("On-Time Rate", f"{k['on_time_delivery_rate_pct']:.2f}%", f"{k['late_delivery_rate_pct']:.2f}% late (deliverable)"),
        ("Fulfillment Rate", f"{k['fulfillment_rate_pct']:.2f}%", "COMPLETE + CLOSED"),
        ("Late Revenue Exposed", f"${k['revenue_exposed_to_late_orders']/1e6:.2f}M", f"${k['profit_exposed_to_late_orders']/1e6:.2f}M profit exposed"),
        ("Cancel / Fraud Lost", f"${k['revenue_lost_cancel_fraud']/1e6:.2f}M", f"{int(k['cancel_or_fraud_orders']):,} orders"),
    ]

    kpi_html = "\n".join(
        f"""
        <div class="kpi-card">
          <div class="kpi-label">{html.escape(label)}</div>
          <div class="kpi-value">{html.escape(value)}</div>
          <div class="kpi-sub">{html.escape(sub)}</div>
        </div>"""
        for label, value, sub in cards
    )

    chart_blocks = []
    for filename, heading, caption in CHART_SECTIONS:
        path = CHARTS_DIR / filename
        if not path.exists():
            continue
        uri = img_to_data_uri(path)
        chart_blocks.append(
            f"""
            <article class="chart-card">
              <h3>{html.escape(heading)}</h3>
              <p class="chart-note">{html.escape(caption)}</p>
              <img src="{uri}" alt="{html.escape(heading)}" loading="lazy" />
            </article>"""
        )

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>DataCo Global Supply Chain Analytics — Executive Report</title>
  <style>
    :root {{
      --navy: #14365D;
      --blue: #1D4E89;
      --teal: #2E7D8B;
      --accent: #D95F02;
      --danger: #B22222;
      --bg: #F4F6F9;
      --card: #FFFFFF;
      --text: #1F2933;
      --muted: #52606D;
      --border: #E2E8F0;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.55;
    }}
    header {{
      background: linear-gradient(135deg, var(--navy), var(--blue));
      color: #fff;
      padding: 40px 24px 36px;
    }}
    .wrap {{
      max-width: 1120px;
      margin: 0 auto;
    }}
    .eyebrow {{
      text-transform: uppercase;
      letter-spacing: 0.1em;
      font-size: 12px;
      opacity: 0.85;
      margin-bottom: 8px;
    }}
    h1 {{
      margin: 0 0 10px;
      font-size: 32px;
      line-height: 1.2;
    }}
    .lead {{
      margin: 0;
      max-width: 780px;
      font-size: 16px;
      opacity: 0.92;
    }}
    .badges {{
      margin-top: 18px;
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }}
    .badge {{
      background: rgba(255,255,255,0.16);
      border: 1px solid rgba(255,255,255,0.28);
      border-radius: 999px;
      padding: 4px 12px;
      font-size: 12px;
      font-weight: 600;
    }}
    main {{
      padding: 28px 24px 56px;
    }}
    section {{
      margin-bottom: 32px;
    }}
    h2 {{
      color: var(--navy);
      font-size: 22px;
      border-bottom: 2px solid var(--border);
      padding-bottom: 8px;
      margin: 0 0 16px;
    }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 14px;
    }}
    .kpi-card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-top: 3px solid var(--blue);
      border-radius: 10px;
      padding: 16px 18px;
      box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
    }}
    .kpi-label {{
      font-size: 12px;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--muted);
      font-weight: 600;
    }}
    .kpi-value {{
      font-size: 28px;
      font-weight: 800;
      color: var(--navy);
      margin: 4px 0;
    }}
    .kpi-sub {{
      font-size: 12.5px;
      color: var(--muted);
    }}
    .panel {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 20px 22px;
      box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
    }}
    .findings {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(290px, 1fr));
      gap: 16px;
    }}
    .finding {{
      background: var(--card);
      border: 1px solid var(--border);
      border-left: 4px solid var(--accent);
      border-radius: 8px;
      padding: 16px 18px;
    }}
    .finding h3 {{
      margin: 0 0 6px;
      font-size: 16px;
      color: var(--navy);
    }}
    .finding p {{
      margin: 0;
      font-size: 14px;
      color: #334E68;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 14px;
    }}
    th, td {{
      text-align: left;
      padding: 10px 12px;
      border-bottom: 1px solid var(--border);
      vertical-align: top;
    }}
    th {{
      background: #EEF2F7;
      color: var(--navy);
      font-weight: 700;
    }}
    .chart-card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 18px 20px;
      margin-bottom: 18px;
      box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
      page-break-inside: avoid;
    }}
    .chart-card h3 {{
      margin: 0 0 4px;
      color: var(--navy);
      font-size: 17px;
    }}
    .chart-note {{
      margin: 0 0 12px;
      color: var(--muted);
      font-size: 13.5px;
    }}
    .chart-card img {{
      width: 100%;
      height: auto;
      display: block;
      border-radius: 6px;
      border: 1px solid #F1F5F9;
    }}
    .caveat {{
      border-left: 4px solid var(--teal);
      background: #F0F7F9;
      padding: 14px 18px;
      border-radius: 6px;
      font-size: 13.5px;
      color: #243B53;
    }}
    footer {{
      text-align: center;
      color: var(--muted);
      font-size: 12.5px;
      padding: 18px 24px 36px;
    }}
    @media print {{
      body {{ background: #fff; }}
      header {{ padding: 24px; }}
      .chart-card, .kpi-card, .finding {{ box-shadow: none; }}
      .kpi-grid {{ grid-template-columns: repeat(4, 1fr); }}
    }}
  </style>
</head>
<body>
  <header>
    <div class="wrap">
      <div class="eyebrow">Portfolio Case Study · DataCo Global Supply Chain (2015–2018)</div>
      <h1>Reducing Late Deliveries &amp; Protecting Profit Across Global Markets</h1>
      <p class="lead">
        End-to-end analysis of <strong>65,752 unique orders</strong> (<strong>180,519 line items</strong>, <strong>$33.05M net sales</strong>)
        diagnosing delivery reliability, shipping-mode SLA mismatches, margin leakage, regional gaps, and order-status risk—with quantified recommendations.
      </p>
      <div class="badges">
        <span class="badge">Python · Pandas · NumPy · Matplotlib</span>
        <span class="badge">MySQL 8.0 (4-Table Normalized Schema)</span>
        <span class="badge">CTEs · Window Functions · IQR Outliers</span>
        <span class="badge">6 Problem Statements · 10 Charts</span>
      </div>
    </div>
  </header>

  <main class="wrap">
    <section>
      <h2>Headline KPIs</h2>
      <div class="kpi-grid">{kpi_html}
      </div>
    </section>

    <section>
      <h2>Top 3 Surprising Findings</h2>
      <div class="findings">
        <div class="finding">
          <h3>1. SLA Mismatch, Not Geography (PS1 &amp; PS3)</h3>
          <p>Late rates barely vary across markets (56.6%–57.7%), yet <strong>First Class misses SLA 100.0%</strong> (1.0d scheduled vs. 2.0d actual) and <strong>Second Class misses 80.0%</strong> (2.0d vs. 4.0d). First Class is still faster than Standard and earns the highest profit/order ($63.81).</p>
        </div>
        <div class="finding">
          <h3>2. -$3.88M Hidden Loss Inside Profitable SKUs (PS5 &amp; PS6)</h3>
          <p>Only 3 products have negative net total profit, yet <strong>18.71% of line items lose money</strong>—accumulating -$3.88M gross loss vs. $3.97M net profit. Weighted margin drops from 13.09% (0% discount) to 11.65% (21%+).</p>
        </div>
        <div class="finding">
          <h3>3. 100% of Fraud &amp; Cancels on TRANSFER (PS8 &amp; PS11)</h3>
          <p>All <strong>1,367 CANCELED</strong> and <strong>1,488 SUSPECTED_FRAUD</strong> orders ($1.41M) occur on <code>TRANSFER</code> (15.79% combined rate). Meanwhile, <strong>Pacific Asia</strong> trails on profit/order ($48.80 vs. $65.78 in USCA).</p>
        </div>
      </div>
    </section>

    <section>
      <h2>Prioritized Action Plan</h2>
      <div class="panel">
        <table>
          <thead>
            <tr>
              <th>Priority</th>
              <th>Recommended Action</th>
              <th>Target Segment</th>
              <th>Estimated Impact</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>1</strong></td>
              <td>Recalibrate First/Second Class SLAs (1d→2d, 2d→4d) &amp; cut 1–2d warehouse dispatch lag</td>
              <td>First &amp; Second Class (21,858 deliverable orders)</td>
              <td>Addresses <strong>19,405 late orders</strong> (53.8% of delays) while keeping $63.81/order tier intact</td>
            </tr>
            <tr>
              <td><strong>2</strong></td>
              <td>Add pre-fulfillment verification / 2-step check on <code>TRANSFER</code> payments</td>
              <td><code>TRANSFER</code> (18,077 orders; 15.8% cancel/fraud)</td>
              <td>Screens <strong>100%</strong> of cancel/fraud risk (<strong>$1.41M</strong> revenue / $160.5K profit) before shipping</td>
            </tr>
            <tr>
              <td><strong>3</strong></td>
              <td>Audit negative-profit rows in top 5 categories &amp; tighten &gt;15% discount caps</td>
              <td>Fishing, Cleats, Camping &amp; Hiking, Cardio, Water Sports</td>
              <td>Eliminating 10% of loss rows recovers <strong>~$388K</strong> gross profit (+9.8% total profit lift)</td>
            </tr>
            <tr>
              <td><strong>4</strong></td>
              <td>Grow basket size &amp; unit economics in Pacific Asia; review Western Europe dispatch</td>
              <td>Pacific Asia ($48.80/order) &amp; Western Europe (58.4% late)</td>
              <td>Reaching global avg profit/order ($60.33) in Pacific Asia adds <strong>~$203K</strong> profit</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section>
      <h2>Visual Analysis (All 10 Charts)</h2>
      {"".join(chart_blocks)}
    </section>

    <section>
      <h2>Analytical Guardrails &amp; Data Caveats</h2>
      <div class="caveat">
        <ul style="margin:0; padding-left:18px;">
          <li><strong>Strict Grain Separation:</strong> Order KPIs (OTD%, fraud rate) use <code>orders</code> (65,752 rows); revenue/profit use <code>order_items</code> (180,519 rows). <code>CANCELED</code> and <code>SUSPECTED_FRAUD</code> orders are excluded from delivery SLA denominators.</li>
          <li><strong>Weighted Margins &amp; Honest Framing:</strong> Aggregate margins use <code>SUM(profit) / SUM(net_sales)</code>. Late-order revenue ($18.08M) is framed as <em>exposed</em>, not 100% lost.</li>
          <li><strong>Late-2017 Basket-Size Shift:</strong> From 2015-01 to 2017-09 orders averaged 3.00 items/order. In 2017-10 to 2018-01, volume jumped +22% while items/order dropped to 1.02—lowering Jan 2018 sales to $298K.</li>
          <li><strong>Deterministic Payment–Status Mapping:</strong> <code>TRANSFER</code> = 100% of cancels/fraud, <code>DEBIT</code> = 100% of <code>ON_HOLD</code>, <code>PAYMENT</code> = 100% of <code>PAYMENT_REVIEW</code>, <code>CASH</code> = 100% <code>CLOSED</code>. Validate whether this reflects real gateway rules before production deployment.</li>
        </ul>
      </div>
    </section>
  </main>

  <footer>
    DataCo Global Supply Chain Analytics · Reproducible Python + MySQL 8.0 Pipeline · Tip: Press Ctrl+P to export this page as a PDF.
  </footer>
</body>
</html>
"""
    REPORT_PATH.write_text(page, encoding="utf-8")
    size_mb = REPORT_PATH.stat().st_size / (1024 * 1024)
    print(f"[SAVED] Self-contained executive report -> {REPORT_PATH} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
