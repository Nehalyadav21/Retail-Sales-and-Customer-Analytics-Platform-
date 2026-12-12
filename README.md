# Retail Customer Analytics & Revenue Optimization Platform

End-to-end customer and category analytics on the public **Sample Superstore** dataset:
a Python pipeline (Pandas, NumPy, Scikit-learn) segments customers with RFM + K-Means,
flags high-value accounts at risk of churning, finds where margin is being lost, and turns
each finding into a recommended action. A **FastAPI** service serves the results to a
**React** dashboard that pairs every KPI with the action behind it.

![Dashboard](docs/dashboard.png)

## Headline findings

| Finding | Figure |
|---|---|
| Data analysed | 9,993 transactions, 793 customers, Jan 2015 – Dec 2018 |
| Revenue concentration | Top **34%** of customers (267) drive **65%** of revenue |
| Churn risk | **40** high-value accounts with no order in 180+ days, carrying **$258K** lifetime revenue |
| Category margin | Furniture is **32%** of revenue at a **2.5%** margin vs. a **12.5%** company average |
| Discounting | Furniture lines discounted above 20% lost **$54K**; margin goes negative from 21% discount up |
| Loss-making sub-categories | Tables, Bookcases, Supplies: **−$22K** profit on $369K revenue |

All of these are asserted in `tests/test_pipeline.py`, so they can't drift silently.

## Project structure

```
├── data/superstore.csv          # Sample Superstore orders (9,994 raw rows)
├── analytics/                   # Python analysis package
│   ├── config.py                # every threshold, in one place
│   ├── load.py                  # load + clean (drops 1 duplicate line)
│   ├── rfm.py                   # RFM table, quintile scores, Pareto / high-value tier
│   ├── segmentation.py          # K-Means on log-scaled RFM, k picked by silhouette
│   ├── churn.py                 # churn-risk flag
│   ├── categories.py            # category / sub-category / discount-band margins, trend
│   ├── recommend.py             # findings -> recommended actions
│   └── pipeline.py              # runs everything -> outputs/
├── api/main.py                  # FastAPI service
├── frontend/                    # React + Vite + Recharts dashboard
├── tests/test_pipeline.py       # locks the headline numbers
└── outputs/                     # generated: results.json, customers.csv
```

## Run it

**1. Pipeline + API** (Python 3.10+)

```bash
pip install -r requirements.txt
python -m analytics.pipeline          # writes outputs/results.json and outputs/customers.csv
pytest -q                             # 5 tests
uvicorn api.main:app --reload         # http://localhost:8000/docs
```

**2. Dashboard** (Node 18+)

```bash
cd frontend
npm install
npm run dev                           # http://localhost:5173 (proxies /api to :8000)
```

If the API isn't running, the dashboard falls back to the bundled `outputs/results.json`
(badge in the top right shows "Bundled data"). `npm run build:demo` builds a single
self-contained HTML file in `frontend/dist-demo/` that needs no backend.

### API endpoints

| Method | Path | Returns |
|---|---|---|
| GET | `/api/summary` | everything the dashboard needs, one call |
| GET | `/api/kpis` | headline KPIs |
| GET | `/api/segments` | K-Means segment profiles + k-selection diagnostics |
| GET | `/api/pareto` | cumulative revenue curve |
| GET | `/api/churn` | the 40 high-churn accounts |
| GET | `/api/categories?level=category\|subcategory` | revenue, profit, margin, share |
| GET | `/api/discounts` | margin by discount band per category |
| GET | `/api/trend` | monthly revenue / profit / active customers |
| GET | `/api/recommendations` | actions with evidence and value at stake |
| GET | `/api/customers?segment=&high_value=&churn_risk=&search=&limit=&offset=` | filterable customer list |
| GET | `/api/customers/{id}` | one customer's RFM profile |
| POST | `/api/refresh` | re-run the pipeline after replacing the CSV |

## Methodology (and how to defend it)

**Cleaning.** The raw file has 9,994 order lines; one is an exact duplicate of another
except for its Row ID, so it's dropped → 9,993. Recency is measured from the day after
the last order in the data (2018-12-31), not today's date, so results are reproducible.

**RFM.** Per customer: Recency (days since last order), Frequency (distinct orders),
Monetary (total sales). Each is also scored 1–5 by quintile (`rfm_score`, e.g. `555`).

**K-Means segmentation.** R, F, M are right-skewed (a handful of customers spend 10× the
median), so they are `log1p`-transformed and standardised before clustering; without
that, K-Means just isolates monetary outliers. k is chosen by silhouette score over
k = 4–8 (k = 2 scores highest but only splits active vs. inactive, which isn't actionable).
k = 4 wins. Clusters are named from their centroids (highest spend → Champions, longest
recency → Hibernating, shortest → Recent/Promising, remainder → At Risk), not hard-coded
ids, so names stay correct across sklearn versions.

**High-value tier.** Customers ranked by lifetime revenue; the tier is the smallest group
that together accounts for 65% of revenue. That is 267 customers, 34% of the base. This
is a revenue-concentration (Pareto) cut on the RFM Monetary value; the K-Means segments
show *how* those customers behave (164 of the 267 are Champions, 37 are already At Risk).

**Churn risk.** A high-value customer with no order for more than 180 days. 180 days is
about 1.4× the median gap between a customer's consecutive orders (128 days), i.e. they've
missed roughly one and a half normal purchase cycles. → 40 accounts, $257.6K revenue.

**Category actions.** Margin = profit / sales. A category is flagged when its margin is
below half the company average while carrying at least 3% of revenue (Furniture). Discount
bands show *why*: Furniture margin is +23% at no discount and turns negative from 21%
discount upwards. Every number in a recommendation is an observed figure, not a forecast.

**Likely interview questions**
- *Why log-transform before K-Means?* Skew; K-Means uses Euclidean distance, so large
  monetary values dominate otherwise.
- *Why k = 4?* Best silhouette among actionable k; elbow flattens after 4 (see `/api/segments`).
- *Why 65% / 180 days?* Both are business thresholds in `config.py`; change them and re-run.
  The tests document the values the headline numbers depend on.
- *Limitations?* No real churn labels, so churn risk is rule-based, not a trained model; the
  next step would be a classifier (e.g. logistic regression on RFM features) validated on a
  time-based split. Revenue at risk is lifetime revenue, not a forecast of lost revenue.

## Data

Sample Superstore, the public sample dataset distributed with Tableau.
