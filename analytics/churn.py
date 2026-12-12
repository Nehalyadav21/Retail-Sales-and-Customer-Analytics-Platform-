"""Churn-risk flag for high-value customers."""
import pandas as pd

from .config import CHURN_RECENCY_DAYS


def median_order_gap(df: pd.DataFrame) -> float:
    """Median days between consecutive orders of the same customer."""
    orders = df.drop_duplicates(["customer_id", "order_id"]).sort_values("order_date")
    gaps = orders.groupby("customer_id")["order_date"].diff().dt.days.dropna()
    return float(gaps.median())


def flag_churn(rfm: pd.DataFrame, days: int = CHURN_RECENCY_DAYS) -> pd.DataFrame:
    rfm = rfm.copy()
    rfm["churn_risk"] = rfm["high_value"] & (rfm["recency"] > days)
    return rfm


def churn_list(rfm: pd.DataFrame) -> list[dict]:
    cols = ["customer_name", "segment", "region", "kmeans_segment", "recency",
            "frequency", "monetary", "profit", "last_order"]
    out = rfm.loc[rfm["churn_risk"], cols].sort_values("monetary", ascending=False).reset_index()
    out["last_order"] = out["last_order"].dt.strftime("%Y-%m-%d")
    return out.round(2).to_dict(orient="records")
