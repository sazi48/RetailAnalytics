import pandas as pd
import plotly.express as px
import streamlit as st
from retail import CACHE, cohorts, metrics, monthly, products, rfm

st.set_page_config(page_title="RetailAnalytics", layout="wide")
st.title("RetailAnalytics")
st.caption("Online Retail   /   United Kingdom   /   December 2010 – December 2011   /   GBP")


@st.cache_data
def dataset(version):
    d = pd.read_parquet(CACHE)
    d = d[d.kind != "other"].copy()
    segments = rfm(d[d.kind == "sale"]).segment
    d["segment"] = d.CustomerID.map(segments).fillna("Unassigned")
    return d


if not CACHE.exists():
    st.info("Run python retail.py to prepare the verified workbook.")
    st.stop()

data = dataset(CACHE.stat().st_mtime_ns)
with st.sidebar:
    page = st.radio("Explore", ["Overview", "Sales Analytics", "Product Analytics",
                               "Customer Analytics", "Geographic Analytics", "Returns & Cancellations"])
    first, last = data.InvoiceDate.min().date(), data.InvoiceDate.max().date()
    dates = st.date_input("Transaction dates", (first, last), min_value=first, max_value=last)
    countries = st.multiselect("Countries", sorted(data.Country.unique()))
    codes = st.multiselect("Product codes", sorted(data.StockCode.unique()))
    segments = st.multiselect("Customer segments", sorted(data.segment.unique()))
    st.caption("Empty filters include all values. Segments use the full purchase history.")
if len(dates) != 2:
    st.info("Choose an end date.")
    st.stop()
d = data[(data.InvoiceDate >= pd.Timestamp(dates[0])) &
         (data.InvoiceDate < pd.Timestamp(dates[1]) + pd.Timedelta(days=1))]
for column, choices in [("Country", countries), ("StockCode", codes), ("segment", segments)]:
    if choices:
        d = d[d[column].isin(choices)]
if d.empty:
    st.info("No transactions match these filters.")
    st.stop()

s = d[d.kind == "sale"]
k = metrics(d)
st.subheader(page)
def money(value):
    if value >= 1_000_000:
        return f"£{value/1_000_000:.3f}m"
    return f"£{value:,.2f}"


for col, (label, value) in zip(st.columns(5), [
    ("Gross sales", money(k["gross"])), ("Net sales", money(k["net"])),
    ("Orders", f"{k['orders']:,}"), ("Known buyers", f"{k['customers']:,}"),
    ("Average order", f"£{k['aov']:,.2f}" if k["orders"] else "—")]):
    detail = {"Gross sales": k["gross"], "Net sales": k["net"]}.get(label)
    col.metric(label, value, help=f"£{detail:,.2f}" if detail is not None else None)

st.caption("Net sales deduct credits on their posting date. Order values reflect selected lines. December 2011 ends on the 9th.")
colors = ["#087f80", "#e08a36", "#344e7c", "#935b9b"]


def chart(fig):
    fig.update_layout(height=390, margin=dict(t=65, b=30, l=15, r=15),
                      legend=dict(orientation="h", y=1.08, title=None))
    st.plotly_chart(fig, width="stretch")


if page in ("Overview", "Sales Analytics"):
    table = monthly(d)
    for date in dates:
        stamp = pd.Timestamp(date)
        if not stamp.is_month_start and date == dates[0]:
            table.loc[table.index <= stamp.strftime("%Y-%m"), "growth"] = float("nan")
            following = (stamp + pd.offsets.MonthBegin()).strftime("%Y-%m")
            table.loc[table.index == following, "growth"] = float("nan")
        if not stamp.is_month_end and date == dates[1]:
            table.loc[table.index == stamp.strftime("%Y-%m"), "growth"] = float("nan")
    chart(px.line(table, y=["gross", "net"], markers=True, title="Monthly revenue",
                  labels={"value": "GBP", "month": "Month"}, color_discrete_sequence=colors))
    if page == "Sales Analytics":
        chart(px.bar(table, y="orders", title="Orders by month", labels={"month": "Month", "orders": "Orders"},
                     color_discrete_sequence=colors))
        if not s.empty:
            baskets = s.groupby("InvoiceNo").amount.sum()
            chart(px.histogram(baskets, x="amount", nbins=50, title="Order value distribution",
                               labels={"amount": "Order value (GBP)", "count": "Orders"},
                               color_discrete_sequence=colors))
    else:
        st.caption(f"Units sold  {k['units']:,}   ·   Credits  £{k['credits']:,.2f}   ·   "
                   f"Cancellation invoices  {k['cancellations']:,}")
elif page == "Product Analytics":
    if s.empty:
        st.info("No sales in this selection.")
        st.stop()
    table = products(s)
    measure = st.radio("Rank by", ["revenue", "units"], horizontal=True)
    chart(px.bar(table.nlargest(12, measure), y=measure, color="abc", title="Top 12 codes",
                 labels={"StockCode": "Product code", "revenue": "Gross sales (GBP)", "units": "Units"},
                 color_discrete_sequence=colors))
elif page == "Customer Analytics":
    buyers = s.dropna(subset=["CustomerID"])
    if buyers.empty:
        st.info("No identified buyers in this selection.")
        st.stop()
    table = buyers.groupby("segment").agg(buyers=("CustomerID", "nunique"), gross=("amount", "sum"))
    chart(px.bar(table, y="gross", title="Sales by customer segment", labels={"gross": "GBP", "segment": "Segment"},
                 color_discrete_sequence=colors))
    st.caption(f"Repeat buyers  {k['repeat']:.1%}   ·   Cohorts use first observed purchase within the selection.")
    grid = cohorts(buyers)
    if not grid.empty:
        chart(px.imshow(grid, text_auto=".0%", zmin=0, zmax=1, color_continuous_scale="Teal",
                        title="Monthly retention through November 2011",
                        labels={"x": "Months since first purchase", "y": "Cohort", "color": "Share"}))
elif page == "Geographic Analytics":
    table = d.assign(gross=d.amount.where(d.kind == "sale", 0)).groupby("Country").agg(
        gross=("gross", "sum"), net=("amount", "sum")).sort_values("gross", ascending=False)
    chart(px.bar(table.head(12), y="gross", title="Top countries by gross sales",
                 labels={"gross": "GBP"}, color_discrete_sequence=colors))
else:
    credits = d[d.kind == "cancel"]
    st.caption(f"Cancellation invoices account for {k['cancellation_share']:.1%} of recorded sales and cancellation invoices.")
    table = credits.groupby("StockCode").agg(credits=("amount", "sum"), invoices=("InvoiceNo", "nunique"))
    table.credits = -table.credits
    table = table.sort_values("credits", ascending=False)
    chart(px.bar(table.head(12), y="credits", title="Largest credits by code",
                 labels={"credits": "Credits (GBP)", "StockCode": "Product code"}, color_discrete_sequence=colors))
st.dataframe(table, width="stretch", column_config={"growth": st.column_config.NumberColumn("Growth", format="percent")})
st.download_button("Download aggregates (CSV)", table.to_csv().encode("utf-8-sig"), "retail.csv", "text/csv")
