"""Customer-level RFM table, quintile scores and revenue concentration (Pareto)."""
import numpy as np
import pandas as pd

from .config import HIGH_VALUE_REVENUE_SHARE
from .load import snapshot_date


def build_rfm(df: pd.DataFrame) -> pd.DataFrame:
    snap = snapshot_date(df)
    rfm = df.groupby("customer_id").agg(
        customer_name=("customer_name", "first"),
        segment=("segment", "first"),
        region=("region", "first"),
        last_order=("order_date", "max"),
        first_order=("order_date", "min"),
        frequency=("order_id", "nunique"),
        monetary=("sales", "sum"),
        profit=("profit", "sum"),
    )
    rfm["recency"] = (snap - rfm["last_order"]).dt.days
    rfm["avg_order_value"] = rfm["monetary"] / rfm["frequency"]
    rfm["margin"] = rfm["profit"] / rfm["monetary"]

    # Quintile scores 1-5 (5 = best). rank(method="first") breaks ties so qcut
    # always produces five equal-sized bins.
    rfm["r_score"] = pd.qcut(rfm["recency"].rank(method="first"), 5, labels=[5, 4, 3, 2, 1]).astype(int)
    rfm["f_score"] = pd.qcut(rfm["frequency"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    rfm["m_score"] = pd.qcut(rfm["monetary"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    rfm["rfm_score"] = rfm["r_score"].astype(str) + rfm["f_score"].astype(str) + rfm["m_score"].astype(str)
    return rfm


def add_high_value_tier(rfm: pd.DataFrame, share: float = HIGH_VALUE_REVENUE_SHARE) -> pd.DataFrame:
    """Flag the smallest set of customers that together drive `share` of revenue."""
    rfm = rfm.sort_values("monetary", ascending=False).copy()
    cum_share = rfm["monetary"].cumsum() / rfm["monetary"].sum()
    n_high_value = int((cum_share < share).sum()) + 1
    rfm["revenue_rank"] = np.arange(1, len(rfm) + 1)
    rfm["cum_revenue_share"] = cum_share.values
    rfm["high_value"] = rfm["revenue_rank"] <= n_high_value
    return rfm


def pareto_curve(rfm: pd.DataFrame, points: int = 50) -> list[dict]:
    """Cumulative % of revenue vs cumulative % of customers, for charting."""
    ordered = rfm.sort_values("monetary", ascending=False)
    cum_rev = ordered["monetary"].cumsum().values / ordered["monetary"].sum()
    n = len(ordered)
    idx = np.unique(np.linspace(0, n - 1, points).astype(int))
    curve = [{"customer_pct": 0.0, "revenue_pct": 0.0}]
    curve += [{"customer_pct": round((i + 1) / n, 4), "revenue_pct": round(float(cum_rev[i]), 4)} for i in idx]
    return curve
