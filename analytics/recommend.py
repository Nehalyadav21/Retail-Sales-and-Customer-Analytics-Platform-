"""Turn analysis outputs into recommended actions.

Every number in a recommendation is an observed figure from the data (revenue
at risk, profit lost on deep discounts), not a forecast, so each one can be
traced back and defended.
"""
import pandas as pd

from .config import LOW_MARGIN_RATIO, MIN_REVENUE_SHARE


def _money(x: float) -> str:
    return f"${x / 1000:,.0f}K" if abs(x) >= 1000 else f"${x:,.0f}"


def build_recommendations(df: pd.DataFrame, rfm: pd.DataFrame, cats: pd.DataFrame,
                          subcats: pd.DataFrame, churn_days: int) -> list[dict]:
    recs = []
    company_margin = df["profit"].sum() / df["sales"].sum()

    # 1. Churn win-back
    at_risk = rfm[rfm["churn_risk"]]
    if len(at_risk):
        recs.append({
            "area": "Retention",
            "priority": "High",
            "title": f"Win back {len(at_risk)} high-value accounts",
            "evidence": (f"{len(at_risk)} customers in the high-value tier have not ordered in "
                         f"{churn_days}+ days. They account for {_money(at_risk['monetary'].sum())} "
                         f"of lifetime revenue."),
            "action": "Account-manager outreach plus a time-boxed reactivation offer, starting with the largest accounts.",
            "metric": "Share of flagged accounts placing an order within 90 days",
            "value_at_stake": round(float(at_risk["monetary"].sum()), 2),
        })

    # 2. Low-margin categories
    for _, row in cats.iterrows():
        if row["margin"] < LOW_MARGIN_RATIO * company_margin and row["revenue_share"] >= MIN_REVENUE_SHARE:
            deep = df[(df["category"] == row["category"]) & (df["discount"] > 0.2)]
            recs.append({
                "area": "Category margin",
                "priority": "High",
                "title": f"Fix {row['category']} margin",
                "evidence": (f"{row['category']} is {row['revenue_share']:.0%} of revenue but earns a "
                             f"{row['margin']:.1%} margin vs. a {company_margin:.1%} company average. "
                             f"Order lines discounted above 20% lost {_money(-deep['profit'].sum())}."),
                "action": "Cap discounts at 20% in this category and review pricing of loss-making sub-categories.",
                "metric": f"{row['category']} margin, tracked monthly",
                "value_at_stake": round(float(-deep["profit"].sum()), 2),
            })

    # 3. Loss-making sub-categories
    losers = subcats[subcats["profit"] < 0].sort_values("profit")
    if len(losers):
        names = ", ".join(losers["sub_category"])
        recs.append({
            "area": "Assortment",
            "priority": "Medium",
            "title": f"Review {len(losers)} loss-making sub-categories",
            "evidence": f"{names} lost {_money(-losers['profit'].sum())} combined on {_money(losers['revenue'].sum())} of revenue.",
            "action": "Reprice, renegotiate supplier cost, or stop discounting; delist if margin stays negative.",
            "metric": "Sub-category profit",
            "value_at_stake": round(float(-losers["profit"].sum()), 2),
        })

    # 4. Protect the high-value tier
    hv = rfm[rfm["high_value"]]
    recs.append({
        "area": "Loyalty",
        "priority": "Medium",
        "title": "Protect the high-value tier",
        "evidence": (f"{len(hv)} customers ({len(hv) / len(rfm):.0%}) drive "
                     f"{hv['monetary'].sum() / rfm['monetary'].sum():.0%} of revenue."),
        "action": "Loyalty tier with priority shipping and early access; monitor recency monthly so they don't slip into churn risk.",
        "metric": "Revenue retention of the high-value tier",
        "value_at_stake": round(float(hv["monetary"].sum()), 2),
    })

    # 5. Grow high-margin categories
    best = cats.sort_values("margin", ascending=False).iloc[0]
    recs.append({
        "area": "Growth",
        "priority": "Low",
        "title": f"Cross-sell {best['category']}",
        "evidence": f"{best['category']} earns a {best['margin']:.1%} margin on {best['revenue_share']:.0%} of revenue.",
        "action": f"Bundle {best['category']} items into Champions and Recent/Promising campaigns.",
        "metric": f"{best['category']} revenue per active customer",
        "value_at_stake": round(float(best["profit"]), 2),
    })
    return recs
