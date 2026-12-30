# RetailAnalytics

[English](README.md) · [Отчёт на русском](reports/RetailAnalytics_ru.pdf) · [English report](reports/RetailAnalytics_en.pdf)

Как изменится рейтинг товаров, если учесть отмены? Один заказ на 80 995 единиц вывел код 23843 на третье место по валовой выручке. Отмена на ту же сумму обнулила результат. Первое место занял код DOT, которым магазин обозначал доставку.

| Валовая выручка | Отмены | Чистая выручка | Заказы | Известные покупатели |
|---:|---:|---:|---:|---:|
| £10 666 684,54 | £896 812,49 | £9 769 872,05 | 19 960 | 4 338 |

![Динамика продаж в Streamlit](overview.png)

[Сегменты и удержание](customer.png) · [Исследование данных](01_eda.ipynb) · [SQL-запросы](queries.sql) · [Методика](METHODS.md)

## Запуск

Выполните команды в PowerShell из корня проекта. Используйте Python 3.11. Если команда `python` запускает MSYS2, укажите полный путь к CPython 3.11.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Если `pip` сообщает о недостающей поддержке SOCKS, скачайте [PySocks 1.7.1](https://pypi.org/project/PySocks/1.7.1/#files) в Downloads и перед установкой зависимостей выполните `.\.venv\Scripts\python.exe -m pip install --no-index "$env:USERPROFILE\Downloads\PySocks-1.7.1-py3-none-any.whl"`.

Скачайте [архив UCI](https://archive.ics.uci.edu/static/public/352/online+retail.zip) и извлеките `Online Retail.xlsx` в папку `data/raw`. Скрипт проверит SHA-256 и запишет результат в `data/processed/lines.parquet`.

```powershell
.\.venv\Scripts\python.exe retail.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Откройте локальный адрес из терминала. В боковой панели выберите период, страны, коды товаров и сегменты. Каждый раздел позволяет выгрузить агрегаты в CSV.

Для Jupyter используйте `.\.venv\Scripts\python.exe -m notebook --config=./jupyter_server_config.py`. Файл настроек отключает серверное расширение JupyterLab на время запуска из-за несовместимости с SOCKS4.

## PostgreSQL

Создайте отдельную пустую базу. Скопируйте `.env.example` в `.env` и укажите строку подключения с правом создания схемы. Загрузчик заменяет содержимое трёх таблиц схемы retail в одной транзакции. При расхождении показателей Python и SQL транзакция откатывается.

```powershell
.\.venv\Scripts\python.exe database.py
$env:RETAIL_TEST_DB = "1"
.\.venv\Scripts\python.exe -m pytest -q
```

Для повторной сборки отчётов запустите `.\.venv\Scripts\python.exe report.py`. Если шрифты Arial находятся вне папки Windows Fonts, задайте путь к ним в `RETAIL_FONT_DIR`.

## Архитектура

Python проверяет Excel и классифицирует позиции. Streamlit, PostgreSQL и генератор отчётов используют один файл Parquet. В PostgreSQL строки счёта связаны с каталогом кодов и справочником покупателей. Связь с покупателем необязательна. [Схемы проекта](README.md#architecture)

## Источник

Daqing Chen, Online Retail, UCI Machine Learning Repository, 2015. [Набор данных](https://doi.org/10.24432/C5BW33) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [Происхождение и преобразования](DATA_SOURCE.md)
