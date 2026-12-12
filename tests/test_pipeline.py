"""Guards the headline numbers quoted on the resume / README."""
import pytest

from analytics.pipeline import run


@pytest.fixture(scope="module")
def results():
    return run(write=False)


def test_volume(results):
    k = results["kpis"]
    assert k["transactions"] == 9993
    assert k["customers"] == 793


def test_high_value_tier(results):
    k = results["kpis"]
    assert round(k["high_value_customer_share"], 2) == 0.34
    assert round(k["high_value_revenue_share"], 2) == 0.65


def test_churn(results):
    k = results["kpis"]
    assert k["churn_risk_customers"] == 40
    assert round(k["churn_risk_revenue"] / 1000) == 258


def test_furniture(results):
    k = results["kpis"]
    assert round(k["furniture_revenue_share"], 2) == 0.32
    assert round(k["furniture_margin"], 3) == 0.025
    assert round(k["margin"], 3) == 0.125


def test_segments_cover_everyone(results):
    assert sum(s["customers"] for s in results["segments"]) == 793
    assert len(results["segments"]) == results["kpis"]["kmeans_k"]
