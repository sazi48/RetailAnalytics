"""Retail line classification and shared metric definitions."""
from pathlib import Path
import hashlib

import numpy as np
import pandas as pd

RAW = Path("data/raw/Online Retail.xlsx")
CACHE = Path("data/processed/lines.parquet")
HASH = "43465a06f2ccf7c8b5bd2892bc7defb52f97487934fe93b16ae4c3936424676d"
KEYS = ["InvoiceNo", "StockCode", "Description", "Quantity", "InvoiceDate",
        "UnitPrice", "CustomerID", "Country"]


def read_source():
    if hashlib.sha256(RAW.read_bytes()).hexdigest() != HASH:
        raise ValueError("Unexpected source file. See DATA_SOURCE.md")
    frame = pd.read_excel(RAW, engine="openpyxl", keep_default_na=False,
                          na_values=[""], dtype={k: "string" for k in
                          ["InvoiceNo", "StockCode", "CustomerID", "Description", "Country"]})
    if frame.columns.tolist() != KEYS or len(frame) != 541909:
        raise ValueError("Unexpected workbook structure")
    return frame


def classify(frame):
    d = frame.copy()
    d["line_id"] = np.arange(2, len(d) + 2)
    d["duplicate"] = d.duplicated(KEYS)
    d["InvoiceDate"] = pd.to_datetime(d.InvoiceDate, errors="coerce")
    for col in ["Quantity", "UnitPrice"]:
        d[col] = pd.to_numeric(d[col], errors="coerce")
    valid = (d.InvoiceDate.between("2010-12-01", "2011-12-09 23:59:59")
             & d[["InvoiceNo", "StockCode", "Country"]].notna().all(axis=1)
             & np.isfinite(d.Quantity) & np.isfinite(d.UnitPrice)
             & d.Quantity.mod(1).eq(0) & d.UnitPrice.gt(0))
    cancel = d.InvoiceNo.str.startswith("C", na=False)
    d["kind"] = np.select([(valid & ~cancel & d.Quantity.gt(0)).to_numpy(bool),
                           (valid & cancel & d.Quantity.lt(0)).to_numpy(bool)],
                          ["sale", "cancel"], default="other")
    d["amount"] = (d.Quantity * d.UnitPrice).round(3)
    return d


def prepare():
    d = classify(read_source())
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    tmp = CACHE.with_suffix(".tmp")
    d.to_parquet(tmp, index=False)
    tmp.replace(CACHE)
    return d


def metrics(d):
    s = d[d.kind == "sale"]
    c = d[d.kind == "cancel"]
    gross = round(s.amount.sum(), 3)
    credits = round(-c.amount.sum(), 3)
    orders = s.InvoiceNo.nunique()
    cancels = c.InvoiceNo.nunique()
    counts = s.groupby("CustomerID").InvoiceNo.nunique()
    return dict(gross=gross, credits=credits, net=round(gross-credits, 3),
                orders=orders, customers=len(counts), units=int(s.Quantity.sum()),
                aov=gross/orders if orders else None, cancellations=cancels,
                repeat=counts.gt(1).mean() if len(counts) else None,
                cancellation_share=cancels/(orders+cancels) if orders+cancels else None)


def monthly(d):
    active = d[d.kind != "other"].copy()
    active["month"] = active.InvoiceDate.dt.strftime("%Y-%m")
    active["gross"] = active.amount.where(active.kind == "sale", 0)
    active["order"] = active.InvoiceNo.where(active.kind == "sale")
    m = active.groupby("month").agg(gross=("gross", "sum"), net=("amount", "sum"),
                                    orders=("order", "nunique"))
    m["growth"] = m.gross.pct_change(fill_method=None)
    m.loc[pd.Series(pd.PeriodIndex(m.index, freq="M").asi8, index=m.index).diff().ne(1), "growth"] = np.nan
    m.loc[m.index == "2011-12", "growth"] = np.nan
    return m


def products(s):
    p = s.groupby("StockCode").agg(revenue=("amount", "sum"), units=("Quantity", "sum"))
    p = p.sort_values("revenue", ascending=False, kind="stable")
    shares = p.revenue.cumsum().shift(fill_value=0) / p.revenue.sum()
    p["abc"] = np.select([shares < .8, shares < .95], ["A", "B"], default="C")
    return p


def rfm(s):
    r = s.groupby("CustomerID").agg(last=("InvoiceDate", "max"),
                                   frequency=("InvoiceNo", "nunique"), monetary=("amount", "sum"))
    r["recency"] = (pd.Timestamp("2011-12-10") - r["last"].dt.normalize()).dt.days
    for field in ("recency", "frequency", "monetary"):
        score = r[field].rank(pct=True, ascending=field != "recency")
        r[field[0].upper()] = np.ceil(score * 5).astype(int)
    r["segment"] = np.select([r.R.ge(4) & r.F.ge(4) & r.M.ge(4), r.R.le(2) & r.F.ge(3),
                              r.frequency.eq(1)], ["Champions", "At risk", "One-time"],
                             default="Regular")
    return r


def cohorts(s):
    months = s.dropna(subset=["CustomerID"]).copy()
    months["month"] = months.InvoiceDate.dt.to_period("M")
    months = months[months.month < pd.Period("2011-12")]
    months = months[["CustomerID", "month"]].drop_duplicates()
    if months.empty:
        return pd.DataFrame()
    months["cohort"] = months.groupby("CustomerID").month.transform("min")
    months["age"] = months.month.astype("int64") - months.cohort.astype("int64")
    grid = months.groupby(["cohort", "age"]).size().unstack().reindex(columns=range(12), fill_value=0)
    grid = grid.fillna(0).div(grid[0], axis=0)
    for cohort in grid.index:
        grid.loc[cohort, grid.columns > (pd.Period("2011-11") - cohort).n] = np.nan
    grid.index = grid.index.astype(str)
    return grid


if __name__ == "__main__":
    data = prepare()
    print(data.kind.value_counts(), data[KEYS].isna().sum(), data.duplicate.sum())
    print(metrics(data), metrics(data[~data.duplicate]))
    print(monthly(data))
