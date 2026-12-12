"""FastAPI service exposing the analytics results.

Run:  uvicorn api.main:app --reload
Docs: http://localhost:8000/docs
"""
import csv
import json
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from analytics.config import OUTPUT_DIR
from analytics.pipeline import run

app = FastAPI(title="Retail Customer Analytics API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "POST"], allow_headers=["*"])

RESULTS_PATH = OUTPUT_DIR / "results.json"
CUSTOMERS_PATH = OUTPUT_DIR / "customers.csv"
_state: dict = {}


def _load() -> None:
    if not RESULTS_PATH.exists():
        run()
    _state["results"] = json.loads(RESULTS_PATH.read_text())
    with CUSTOMERS_PATH.open() as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in ("recency", "frequency", "r_score", "f_score", "m_score", "revenue_rank"):
            r[k] = int(r[k])
        for k in ("monetary", "profit"):
            r[k] = round(float(r[k]), 2)
        for k in ("high_value", "churn_risk"):
            r[k] = r[k] == "True"
    _state["customers"] = rows


@app.on_event("startup")
def startup() -> None:
    _load()


def _r(key: str):
    return _state["results"][key]


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/summary")
def summary():
    """Everything the dashboard needs in one call."""
    return _state["results"]


@app.get("/api/kpis")
def kpis():
    return _r("kpis")


@app.get("/api/segments")
def segments():
    return {"segments": _r("segments"), "diagnostics": _r("kmeans_diagnostics")}


@app.get("/api/pareto")
def pareto():
    return _r("pareto")


@app.get("/api/churn")
def churn():
    return _r("churn")


@app.get("/api/categories")
def categories(level: str = Query("category", pattern="^(category|subcategory)$")):
    return _r("categories") if level == "category" else _r("subcategories")


@app.get("/api/discounts")
def discounts():
    return _r("discount_bands")


@app.get("/api/trend")
def trend():
    return _r("trend")


@app.get("/api/recommendations")
def recommendations():
    return _r("recommendations")


@app.get("/api/customers")
def customers(
    segment: Optional[str] = None,
    high_value: Optional[bool] = None,
    churn_risk: Optional[bool] = None,
    search: Optional[str] = None,
    limit: int = Query(50, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    rows = _state["customers"]
    if segment:
        rows = [r for r in rows if r["kmeans_segment"] == segment]
    if high_value is not None:
        rows = [r for r in rows if r["high_value"] == high_value]
    if churn_risk is not None:
        rows = [r for r in rows if r["churn_risk"] == churn_risk]
    if search:
        s = search.lower()
        rows = [r for r in rows if s in r["customer_name"].lower() or s in r["customer_id"].lower()]
    return {"total": len(rows), "items": rows[offset: offset + limit]}


@app.get("/api/customers/{customer_id}")
def customer(customer_id: str):
    for r in _state["customers"]:
        if r["customer_id"] == customer_id:
            return r
    raise HTTPException(404, "Customer not found")


@app.post("/api/refresh")
def refresh():
    """Re-run the pipeline (e.g. after replacing data/superstore.csv)."""
    run()
    _load()
    return {"status": "refreshed", "kpis": _r("kpis")}
