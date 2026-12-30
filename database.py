"""Refresh the dedicated retail schema in a single transaction."""
import os
from pathlib import Path
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine
from retail import CACHE, metrics


def connect():
    load_dotenv(".env")
    return create_engine(os.environ["RETAIL_DATABASE_URL"])


def load(db, d):
    with db.begin() as conn:
        conn.exec_driver_sql(Path("schema.sql").read_text())
        conn.exec_driver_sql("TRUNCATE retail.line, retail.customer, retail.product")
        conn.exec_driver_sql("CREATE TEMP TABLE stage (LIKE retail.line INCLUDING GENERATED) ON COMMIT DROP")
        cols = ["line_id", "InvoiceNo", "StockCode", "Description", "Quantity",
                "InvoiceDate", "UnitPrice", "CustomerID", "Country", "duplicate", "kind"]
        with conn.connection.driver_connection.cursor() as cur:
            with cur.copy("COPY stage (line_id,invoice,code,description,quantity,occurred,price,customer_id,country,duplicate,kind) FROM STDIN") as copy:
                for row in d[cols].itertuples(index=False, name=None):
                    copy.write_row([None if pd.isna(v) else v for v in row])
        conn.exec_driver_sql("INSERT INTO retail.product SELECT DISTINCT code FROM stage")
        conn.exec_driver_sql("INSERT INTO retail.customer SELECT DISTINCT customer_id FROM stage WHERE customer_id IS NOT NULL")
        conn.exec_driver_sql("INSERT INTO retail.line SELECT line_id,invoice,code,description,quantity,occurred,price,customer_id,country,duplicate,kind FROM stage")
        verify(conn, d)


def verify(conn, d):
    sql = """WITH orders AS (
        SELECT customer_id, count(DISTINCT invoice) AS n
        FROM retail.line WHERE kind='sale' AND customer_id IS NOT NULL GROUP BY 1
    )
    SELECT count(*) AS lines, sum(amount) FILTER (WHERE kind='sale') AS gross,
        -sum(amount) FILTER (WHERE kind='cancel') AS credits,
        sum(amount) FILTER (WHERE kind<>'other') AS net,
        count(DISTINCT invoice) FILTER (WHERE kind='sale') AS orders,
        count(DISTINCT invoice) FILTER (WHERE kind='cancel') AS cancellations,
        sum(quantity) FILTER (WHERE kind='sale') AS units,
        (SELECT count(*) FROM orders) AS customers,
        (SELECT avg((n>1)::integer) FROM orders) AS repeat
    FROM retail.line"""
    actual = conn.exec_driver_sql(sql).mappings().one()
    expected = dict(metrics(d), lines=len(d))
    for k, value in actual.items():
        if abs(float(value)-expected[k]) > 1e-6:
            raise ValueError(f"{k} differs between PostgreSQL and pandas")
    print("Verified", dict(actual))


if __name__ == "__main__":
    load(connect(), pd.read_parquet(CACHE))
