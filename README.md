# RetailAnalytics

[Русская версия](README.ru.md) · [English report](reports/RetailAnalytics_en.pdf) · [Русский отчёт](reports/RetailAnalytics_ru.pdf)

What changes when a retailer ranks products by sales after credits? In this UK store, a single order of 80,995 units put code 23843 third by gross revenue. A credit for the same amount brought its net sales to zero. The top gross code, DOT, represents postage.

| Gross sales | Credits | Net sales | Orders | Identified buyers |
|---:|---:|---:|---:|---:|
| £10,666,684.54 | £896,812.49 | £9,769,872.05 | 19,960 | 4,338 |

![Streamlit overview with monthly gross and net sales](overview.png)

[Customer segmentation and retention](customer.png) · [Exploratory notebook](01_eda.ipynb) · [SQL examples](queries.sql)

## Run locally

Use Python 3.11. The commands below use Windows PowerShell from the repository root. On macOS or Linux, replace the executable path with `.venv/bin/python`.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

If pip reports missing SOCKS support, download the [PySocks 1.7.1 wheel](https://pypi.org/project/PySocks/1.7.1/#files) and install it locally with `python -m pip install --no-index PATH_TO_WHEEL` using the virtual environment interpreter before retrying the requirements.

Download the [UCI archive](https://archive.ics.uci.edu/static/public/352/online+retail.zip) and extract `Online Retail.xlsx` into `data/raw`. The loader checks its SHA-256 before processing. The workbook and generated Parquet file stay local.

```powershell
.\.venv\Scripts\python.exe retail.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Open the local address printed by Streamlit. Select dates, countries, codes or customer segments. Each page exports its aggregate table. For the notebook, run `.\.venv\Scripts\python.exe -m notebook --config=./jupyter_server_config.py`. The configuration disables the JupyterLab server extension for this launch to avoid a SOCKS4 incompatibility.

## PostgreSQL

Create a dedicated empty database and copy `.env.example` to `.env`. Set the connection string for a role allowed to create the retail schema. The loader replaces the three retail tables' contents within one transaction. It rolls back if the Python and SQL totals differ.

```powershell
.\.venv\Scripts\python.exe database.py
$env:RETAIL_TEST_DB = "1"
.\.venv\Scripts\python.exe -m pytest -q
```

To regenerate the reports, run `.\.venv\Scripts\python.exe report.py`. Set `RETAIL_FONT_DIR` to the directory containing Arial regular and bold TTF files if the Windows fonts directory is unavailable.

## Architecture

```mermaid
flowchart LR
    A[UCI workbook] --> B[Python validation and classification]
    B --> C[Local Parquet]
    C --> D[Streamlit and Plotly]
    C --> E[PostgreSQL COPY]
    C --> F[PDF reports]
    E --> G[SQL reconciliation]
    C --> G
    A --> H[Jupyter EDA]
```

```mermaid
erDiagram
    PRODUCT ||--o{ LINE : classifies
    CUSTOMER o|--o{ LINE : places
    PRODUCT {
        text code PK
    }
    CUSTOMER {
        text id PK
    }
    LINE {
        int line_id PK
        text invoice
        text code FK
        text customer_id FK
        timestamp occurred
        numeric price
        int quantity
        numeric amount
        text kind
    }
```

## Interpretation

Sales include positive quantities and prices on non-C invoices. Credits require a C prefix, negative quantity and positive price. The 2,517 other lines remain available for quality checks. Exact repeats stay in the baseline because the workbook has no line identifier. Excluding them reduces net sales by £21,740.98.

Gross sales sum line values in GBP. Net sales subtract credits on their posting date. Order value is gross divided by distinct sales invoices. Units sum positive quantities, including service lines. Repeat buyers placed at least two orders among customers with known IDs. The 16.12% cancellation share counts credit invoices among sales and credit invoices combined. It cannot identify the share of original orders returned.

Monthly growth compares consecutive complete months. December 2011 has nine days. Customer segments use full-history RFM scores. Cohorts use the first observed purchase in the selected window and exclude December 2011. See the [methodology](METHODS.md) for formulas.

Data by Daqing Chen, UCI Machine Learning Repository, 2015. [Online Retail](https://doi.org/10.24432/C5BW33) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [Source and changes](DATA_SOURCE.md)
