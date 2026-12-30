import os
from pathlib import Path
import pandas as pd
import pytest
from retail import classify, metrics, cohorts, monthly, CACHE, products


@pytest.fixture
def sample():
    frame = pd.DataFrame([
        ("1", 2, 1.25, "A"), ("1", 2, 1.25, "A"), ("2", 1, 3, "A"),
        ("3", 1, 4, None), ("C4", -1, 1.25, "A"), ("5", -2, 1, "B"),
        ("6", 2, 0, "C"), ("C7", 1, 5, "C")],
        columns=["InvoiceNo", "Quantity", "UnitPrice", "CustomerID"])
    return classify(frame.assign(StockCode="x", InvoiceDate="2011-01-02", Country="UK", Description=None))


def test_classification(sample):
    assert sample.kind.tolist() == ["sale"]*4 + ["cancel"] + ["other"]*3
    assert sample.duplicate.sum() == 1
    assert sample.amount.iloc[0] == 2.5
    assert sample.CustomerID.isna().sum() == 1


def test_metrics(sample):
    result = metrics(sample)
    assert result["gross"] == 12
    assert result["net"] == 10.75
    assert result["orders"] == 3
    assert result["customers"] == 1
    assert result["repeat"] == 1
    assert result["aov"] == 4
    assert result["cancellation_share"] == .25


def test_empty(sample):
    assert metrics(sample.iloc[:0])["aov"] is None
    assert cohorts(sample.iloc[:0]).empty


def test_cohort_window(sample):
    sample.loc[2, "InvoiceDate"] = pd.Timestamp("2011-02-01")
    grid = cohorts(sample[sample.kind == "sale"])
    assert grid.loc["2011-01", 1] == 1
    assert grid.loc["2011-01", 2] == 0
    assert pd.isna(grid.loc["2011-01", 11])


@pytest.mark.skipif(not CACHE.exists(), reason="Run retail.py first")
def test_full_data():
    d = pd.read_parquet(CACHE)
    assert len(d) == 541909
    assert metrics(d)["net"] == pytest.approx(9769872.054)
    assert monthly(d).net.sum() == pytest.approx(metrics(d)["net"])
    assert pd.isna(monthly(d).loc["2011-12", "growth"])
    assert products(d[d.kind == "sale"]).revenue.sum() == pytest.approx(metrics(d)["gross"])


@pytest.mark.skipif(not os.getenv("RETAIL_TEST_DB"), reason="Set RETAIL_TEST_DB=1 after loading the dedicated database")
def test_database():
    from database import connect, verify
    with connect().connect() as conn:
        verify(conn, pd.read_parquet(CACHE))
        for query in Path("queries.sql").read_text().split(";"):
            if query.strip():
                assert conn.exec_driver_sql(query).first() is not None

