# Online Retail

Daqing Chen, Online Retail, UCI Machine Learning Repository, 2015. [Карточка набора](https://archive.ics.uci.edu/dataset/352/online+retail) · [DOI](https://doi.org/10.24432/C5BW33) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Набор содержит операции британского интернет-магазина с 1 декабря 2010 года по 9 декабря 2011 года. При использовании данных укажите автора, источник, лицензию и внесённые изменения.

## Получение и проверка

1. Скачайте [архив UCI](https://archive.ics.uci.edu/static/public/352/online+retail.zip).
2. Извлеките Online Retail.xlsx в data/raw. Храните результаты преобразований отдельно в data/processed.
3. Из корня проекта выполните в PowerShell

   ```powershell
   Get-FileHash -Algorithm SHA256 -LiteralPath 'data/raw/Online Retail.xlsx'
   ```

Ожидаемый SHA-256 файла Excel

`43465a06f2ccf7c8b5bd2892bc7defb52f97487934fe93b16ae4c3936424676d`

В проект скопирован файл из Downloads. Его хеш совпал с хешем файла внутри архива UCI. Копия сохранена без изменений. Исходные данные исключены из Git.

## Структура

На первом листе 541 909 строк данных и одна строка заголовков. Одна строка описывает позицию в счёте. UCI указывает шесть признаков и два идентификатора.

| Столбец | Значение |
|---|---|
| InvoiceNo | Номер счёта. Префикс C обозначает отмену |
| StockCode | Код товара |
| Description | Описание товара |
| Quantity | Количество единиц |
| InvoiceDate | Дата и время операции |
| UnitPrice | Цена за единицу в фунтах стерлингов |
| CustomerID | Идентификатор покупателя |
| Country | Страна покупателя |