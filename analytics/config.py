"""Central configuration. Every threshold used in the analysis lives here so it can be
defended (and changed) in one place."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "superstore.csv"
OUTPUT_DIR = ROOT / "outputs"

# --- Segmentation -----------------------------------------------------------
# K-Means is run on log-transformed, standardised R, F, M. k is chosen by
# silhouette score over this range (see segmentation.choose_k).
K_RANGE = range(2, 9)
RANDOM_STATE = 42

# --- High-value tier --------------------------------------------------------
# High-value customers = the smallest group of customers (ranked by lifetime
# revenue) that together account for this share of total revenue.
HIGH_VALUE_REVENUE_SHARE = 0.65

# --- Churn risk -------------------------------------------------------------
# A high-value customer with no order in this many days (relative to the day
# after the last order in the dataset) is flagged as high churn risk.
# 180 days is ~1.4x the median gap between a customer's orders (128 days) and
# roughly two quarters with no purchase.
CHURN_RECENCY_DAYS = 180

# --- Category actions -------------------------------------------------------
# A category/sub-category is flagged when its margin is below this fraction of
# the company-wide margin while carrying at least MIN_REVENUE_SHARE of revenue.
LOW_MARGIN_RATIO = 0.5
MIN_REVENUE_SHARE = 0.03
