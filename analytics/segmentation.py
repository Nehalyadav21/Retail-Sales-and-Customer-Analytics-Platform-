"""K-Means behavioural segmentation on R, F, M."""
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from .config import K_RANGE, RANDOM_STATE

FEATURES = ["recency", "frequency", "monetary"]


def _features(rfm: pd.DataFrame) -> np.ndarray:
    # RFM values are right-skewed (a few customers spend 10x the median), so log
    # them before scaling; otherwise K-Means just splits on monetary outliers.
    return StandardScaler().fit_transform(np.log1p(rfm[FEATURES]))


def choose_k(rfm: pd.DataFrame, k_range=K_RANGE, min_k: int = 4) -> tuple[int, list[dict]]:
    """Return the k with the best silhouette score (at least `min_k`, so segments
    stay actionable) plus the full diagnostics table (inertia + silhouette)."""
    X = _features(rfm)
    diagnostics = []
    for k in k_range:
        km = KMeans(n_clusters=k, n_init=10, random_state=RANDOM_STATE).fit(X)
        diagnostics.append({
            "k": k,
            "inertia": round(float(km.inertia_), 2),
            "silhouette": round(float(silhouette_score(X, km.labels_)), 4),
        })
    eligible = [d for d in diagnostics if d["k"] >= min_k]
    best = max(eligible, key=lambda d: d["silhouette"])["k"]
    return best, diagnostics


def _name_segments(profile: pd.DataFrame) -> dict[int, str]:
    """Name clusters from their centroid profile rather than hard-coding ids,
    which change between sklearn versions/seeds."""
    names = {}
    remaining = profile.copy()

    champ = remaining["monetary"].idxmax()
    names[champ] = "Champions"
    remaining = remaining.drop(champ)

    lost = remaining["recency"].idxmax()
    names[lost] = "Hibernating"
    remaining = remaining.drop(lost)

    if len(remaining):
        recent = remaining["recency"].idxmin()
        names[recent] = "Recent / Promising"
        remaining = remaining.drop(recent)
    for i, cid in enumerate(remaining.sort_values("monetary", ascending=False).index):
        names[cid] = "At Risk" if i == 0 else f"Needs Attention {i}"
    return names


def segment_customers(rfm: pd.DataFrame, k: int | None = None) -> tuple[pd.DataFrame, dict]:
    diagnostics = None
    if k is None:
        k, diagnostics = choose_k(rfm)
    km = KMeans(n_clusters=k, n_init=10, random_state=RANDOM_STATE).fit(_features(rfm))
    rfm = rfm.copy()
    rfm["cluster"] = km.labels_
    profile = rfm.groupby("cluster")[FEATURES].mean()
    names = _name_segments(profile)
    rfm["kmeans_segment"] = rfm["cluster"].map(names)
    return rfm, {"k": k, "diagnostics": diagnostics}


def segment_summary(rfm: pd.DataFrame) -> list[dict]:
    total_rev, n = rfm["monetary"].sum(), len(rfm)
    g = rfm.groupby("kmeans_segment").agg(
        customers=("monetary", "size"),
        revenue=("monetary", "sum"),
        profit=("profit", "sum"),
        avg_recency=("recency", "mean"),
        avg_frequency=("frequency", "mean"),
        avg_monetary=("monetary", "mean"),
        high_value_customers=("high_value", "sum"),
    )
    g["customer_share"] = g["customers"] / n
    g["revenue_share"] = g["revenue"] / total_rev
    g = g.sort_values("revenue", ascending=False).reset_index()
    return g.round(4).to_dict(orient="records")
