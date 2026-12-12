"""End-to-end pipeline: raw CSV -> customer segments, churn flags, category
insights and recommendations -> JSON/CSV in outputs/.

Run:  python -m analytics.pipeline
"""
import json

from . import categories as cat
from .churn import churn_list, flag_churn, median_order_gap
from .config import CHURN_RECENCY_DAYS, HIGH_VALUE_REVENUE_SHARE, OUTPUT_DIR
from .load import load_transactions, snapshot_date
from .recommend import build_recommendations
from .rfm import add_high_value_tier, build_rfm, pareto_curve
from .segmentation import segment_customers, segment_summary


def _records(frame):
    return json.loads(frame.round(4).to_json(orient="records"))


def run(write: bool = True) -> dict:
    df = load_transactions()

    rfm = build_rfm(df)
    rfm = add_high_value_tier(rfm)
    rfm, seg_info = segment_customers(rfm)
    rfm = flag_churn(rfm)

    cats = cat.category_table(df)
    subcats = cat.subcategory_table(df)
    recs = build_recommendations(df, rfm, cats, subcats, CHURN_RECENCY_DAYS)

    hv = rfm[rfm["high_value"]]
    churn = rfm[rfm["churn_risk"]]
    total_rev = df["sales"].sum()
    furniture = cats.set_index("category").loc["Furniture"]

    kpis = {
        "transactions": int(len(df)),
        "orders": int(df["order_id"].nunique()),
        "customers": int(len(rfm)),
        "revenue": round(float(total_rev), 2),
        "profit": round(float(df["profit"].sum()), 2),
        "margin": round(float(df["profit"].sum() / total_rev), 4),
        "date_from": df["order_date"].min().strftime("%Y-%m-%d"),
        "date_to": df["order_date"].max().strftime("%Y-%m-%d"),
        "snapshot_date": snapshot_date(df).strftime("%Y-%m-%d"),
        "high_value_customers": int(len(hv)),
        "high_value_customer_share": round(len(hv) / len(rfm), 4),
        "high_value_revenue_share": round(float(hv["monetary"].sum() / total_rev), 4),
        "churn_risk_customers": int(len(churn)),
        "churn_risk_revenue": round(float(churn["monetary"].sum()), 2),
        "furniture_revenue_share": round(float(furniture["revenue_share"]), 4),
        "furniture_margin": round(float(furniture["margin"]), 4),
        "median_order_gap_days": median_order_gap(df),
        "kmeans_k": seg_info["k"],
    }

    results = {
        "kpis": kpis,
        "config": {"high_value_revenue_share": HIGH_VALUE_REVENUE_SHARE,
                   "churn_recency_days": CHURN_RECENCY_DAYS},
        "kmeans_diagnostics": seg_info["diagnostics"],
        "segments": segment_summary(rfm),
        "pareto": pareto_curve(rfm),
        "churn": churn_list(rfm),
        "categories": _records(cats),
        "subcategories": _records(subcats),
        "discount_bands": _records(cat.discount_bands(df)),
        "trend": _records(cat.monthly_trend(df)),
        "recommendations": recs,
    }

    if write:
        OUTPUT_DIR.mkdir(exist_ok=True)
        (OUTPUT_DIR / "results.json").write_text(json.dumps(results, indent=2, default=str))
        cols = ["customer_name", "segment", "region", "recency", "frequency", "monetary", "profit",
                "r_score", "f_score", "m_score", "rfm_score", "kmeans_segment", "high_value",
                "churn_risk", "revenue_rank"]
        rfm[cols].sort_values("revenue_rank").to_csv(OUTPUT_DIR / "customers.csv")
    return results


if __name__ == "__main__":
    k = run()["kpis"]
    print(f"Transactions: {k['transactions']:,} | Customers: {k['customers']:,} | K-Means k={k['kmeans_k']}")
    print(f"High-value tier: {k['high_value_customer_share']:.1%} of customers -> "
          f"{k['high_value_revenue_share']:.1%} of revenue")
    print(f"High churn risk: {k['churn_risk_customers']} accounts, ${k['churn_risk_revenue']:,.0f} revenue")
    print(f"Furniture: {k['furniture_revenue_share']:.1%} of revenue at {k['furniture_margin']:.1%} margin "
          f"(company {k['margin']:.1%})")
    print("Outputs written to outputs/results.json and outputs/customers.csv")
