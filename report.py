"""Build the English and Russian reports from the prepared dataset."""
import os
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
from retail import CACHE, metrics, monthly, cohorts, rfm, products

fonts = Path(os.getenv("RETAIL_FONT_DIR", "C:/Windows/Fonts"))
for name, filename in [("Body", "arial.ttf"), ("Bold", "arialbd.ttf")]:
    pdfmetrics.registerFont(TTFont(name, str(fonts / filename)))
d = pd.read_parquet(CACHE)
s = d[d.kind == "sale"]
k = metrics(d)
m = monthly(d)
grid = cohorts(s)
segments = rfm(s).groupby("segment").monetary.agg(["size", "sum"])
p = products(s)
net = d[d.kind != "other"].groupby("StockCode").amount.sum()
orders = s.groupby("InvoiceNo").amount.sum()
output = Path("reports")
output.mkdir(exist_ok=True)
navy, teal, ink = "#16344B", "#087C7E", "#30485B"


def draw_chart(lang, kind):
    fig, ax = plt.subplots(figsize=(8, 3.4))
    if kind == "sales":
        ax.plot(m.index[:-1], m.gross[:-1]/1000, marker="o", color=teal, label="Gross" if lang == "en" else "Валовая")
        ax.plot(m.index[:-1], m.net[:-1]/1000, marker="o", color="#C57035", label="Net" if lang == "en" else "Чистая")
        ax.set_ylabel("GBP, thousands" if lang == "en" else "тыс. фунтов")
        ax.set_xticks(range(12), [x[2:] for x in m.index[:-1]], rotation=35)
        ax.legend(frameon=False)
        ax.grid(axis="y", alpha=.2)
    else:
        sns.heatmap(grid * 100, ax=ax, annot=True, fmt=".0f", cmap="GnBu", vmin=0, vmax=100,
                    cbar=False, annot_kws={"fontsize": 8})
        ax.set_xlabel("Months since first purchase" if lang == "en" else "Месяцы с первой покупки")
        ax.set_ylabel("Cohort" if lang == "en" else "Когорта")
        ax.tick_params(axis="y", labelrotation=0)
    sns.despine(ax=ax)
    fig.tight_layout()
    path = output / f"{kind}_{lang}.png"
    fig.savefig(path, dpi=160)
    plt.close(fig)
    return path


def make(lang):
    en = lang == "en"
    pdf = canvas.Canvas(str(output / f"RetailAnalytics_{lang}.pdf"), pagesize=(595,842))
    pdf.setTitle("RetailAnalytics | Online Retail")
    def text(x, y, value, size=11, font="Body", color=ink):
        pdf.setFillColor(color)
        pdf.setFont(font, size)
        pdf.drawString(x, y, value)

    def start(page, title):
        nonlocal y
        pdf.setFillColor(navy)
        pdf.rect(0, 743, 595, 99, fill=1, stroke=0)
        text(38, 806, "RETAIL ANALYTICS     /     ONLINE RETAIL                                      2010.12 - 2011.12", 10, "Bold", "#B6E3DF")
        text(38, 765, title, 23, "Bold", "#FFFFFF")
        text(38, 28, "Daqing Chen   /   UCI Machine Learning Repository   /   CC BY 4.0", 9)
        text(535, 28, f"{page} / 4", 10, "Bold", teal)
        y = 709

    def section(title, content):
        nonlocal y
        text(38, y, title, 15, "Bold", teal)
        y -= 23
        for line in simpleSplit(content, "Body", 11.5, 519):
            text(38, y, line, 11.5)
            y -= 16
        y -= 16
        assert y > 45, (title, y)

    def table(rows):
        nonlocal y
        for i, row in enumerate(rows):
            pdf.setFillColor("#E2F2F1" if i==0 else "#F2F6F8" if i%2 else "#FFFFFF")
            pdf.rect(38, y-7, 519, 25, fill=1, stroke=0)
            for x, val in zip([46, 247, 367, 458], row):
                text(x, y, val, 10.5, "Bold" if i==0 else "Body")
            y -= 25
        y -= 17

    def chart(kind):
        nonlocal y
        pdf.drawImage(str(draw_chart(lang,kind)),38,y-220,519,220)
        y -= 241

    y = 0
    start(1, "Sales and customer activity" if en else "Продажи и активность покупателей")
    section("Executive summary" if en else "Резюме",
            "The store recorded £9.77m in net sales. November 2011 led the full months. Two thirds of identified buyers placed multiple orders. Credits include fees and adjustments, so their value cannot measure product returns alone."
            if en else "Чистая выручка составила 9,77 млн фунтов. Среди полных месяцев лидировал ноябрь 2011 года. Почти две трети известных покупателей сделали несколько заказов. В отменах есть комиссии и корректировки, поэтому их сумма включает операции помимо возвратов.")
    section("Business question" if en else "Задача",
            "Which sales patterns should guide stock planning and customer outreach? Compare purchase and credit invoices, then test how exceptional lines affect the rankings."
            if en else "Какие товары стоит учитывать при планировании запасов и с какими покупателями стоит связаться повторно? Для ответа сравним продажи и отмены и проверим влияние крупных операций на рейтинг.")
    table([["Metric","Value","Unit"] if en else ["Показатель","Значение","Единица"],
           *[[a if en else b,v,u if en else w] for a,b,v,u,w in [
           ("Gross sales","Валовая выручка",f"{k['gross']:,.2f}","GBP","фунты"),
           ("Credits","Сумма отмен",f"{k['credits']:,.2f}","GBP","фунты"),
           ("Net sales","Чистая выручка",f"{k['net']:,.2f}","GBP","фунты"),
           ("Orders","Заказы",f"{k['orders']:,}","invoices","счета"),
           ("Identified buyers","Известные покупатели",f"{k['customers']:,}","customers","клиенты"),
           ("Average order","Средний чек",f"{k['aov']:,.2f}","GBP","фунты"),
           ("Units sold","Продано единиц",f"{k['units']:,}","units","единицы"),
           ("Repeat buyers","Повторные покупатели",f"{k['repeat']:.2%}","of known buyers","из известных"),
           ("Cancellation share","Доля счетов отмены",f"{k['cancellation_share']:.2%}","of invoices","от всех счетов")]]])
    section("Dataset" if en else "Данные",
            "UCI Online Retail contains 541,909 lines from a UK online retailer, 1 December 2010 to 9 December 2011. Each row represents an invoice line. The final month covers nine days."
            if en else "В наборе UCI Online Retail 541 909 строк британского интернет-магазина с 1 декабря 2010 года по 9 декабря 2011 года. Каждая строка представляет позицию счёта. Последний месяц охватывает девять дней.")
    section("Method" if en else "Методика",
            "Gross sales sum price × quantity for sales. Net sales subtract absolute credits on their posting date. The average order divides gross by distinct sales invoices. Counts include anonymous sales. Buyer metrics use known IDs only."
            if en else "Валовая выручка равна сумме произведений цены и количества по продажам. Из неё вычитается модуль отмен по дате записи. Средний чек равен валовой выручке на уникальный счёт продажи. Продажи без ID входят в оборот. Для анализа клиентов нужен ID.")
    pdf.showPage()
    start(2,"Sales and data quality" if en else "Продажи и качество данных")
    section("Classification" if en else "Классификация",
            "Positive quantities and prices identify 530,104 sales lines. A C prefix, negative quantity and positive price identify 9,288 credit lines. We set aside 2,515 zero-price and 2 negative-price lines. All dates fall within the stated period."
            if en else "Для 530 104 строк продаж цена и количество положительны. У 9 288 строк отмен есть префикс C, отрицательное количество и положительная цена. Отдельно учтены 2 515 строк с нулевой и 2 с отрицательной ценой. Все даты входят в период наблюдения.")
    section("Missing values and repeated rows" if en else "Пропуски и повторы",
            f"135,080 rows lack a customer ID and 1,454 lack a description. Anonymous sales contribute £{s[s.CustomerID.isna()].amount.sum():,.0f}. We retain 5,268 repeated rows because the source lacks line IDs. Removing repeats reduces net sales by £{k['net']-metrics(d[~d.duplicate])['net']:,.2f}."
            if en else "В 135 080 строках нет ID клиента, в 1 454 нет описания. Продажи без ID дают 1,76 млн фунтов. Сохранили 5 268 повторных строк, поскольку в источнике нет ID позиции. При удалении повторов чистая выручка снижается на 21 741 фунт.")
    chart("sales")
    section("Monthly sales" if en else "Динамика",
            f"November gross sales reached £{m.gross.iloc[-2]:,.0f}, up {m.growth.iloc[-2]:.1%} from October. The store recorded 2,769 orders. December 2011 is excluded from the chart and growth comparison. A single annual cycle limits seasonal inference."
            if en else "В ноябре оборот достиг 1,51 млн фунтов, на 30,7% выше октября. Магазин зарегистрировал 2 769 заказов. Неполный декабрь 2011 года исключён из графика и расчёта роста. Одного годового цикла мало для вывода о сезонности.")
    section("Order value and geography" if en else "Чек и география",
            f"The median order was £{orders.median():,.2f} and the 95th percentile was £{orders.quantile(.95):,.2f}. Large orders pull the mean above the median. UK buyers accounted for 84.6% of gross sales, followed by the Netherlands at £285,446."
            if en else "Медианный чек составил 303,84 фунта, 95-й процентиль достиг 1 585,92 фунта. Крупные заказы повышают средний чек. На Великобританию приходится 84,6% выручки. На втором месте Нидерланды с 285 446 фунтами.")
    pdf.showPage()
    start(3,"Customers and retention" if en else "Покупатели и удержание")
    section("RFM segmentation" if en else "Сегментация RFM",
            "Recency counts days since the last purchase as of 10 December 2011. Frequency counts distinct sales invoices. Monetary value sums gross sales. Percentile ranks yield scores from 1 to 5, with ties sharing a rank. Recent purchases score higher."
            if en else "Давность измеряется в днях с последней покупки на 10 декабря 2011 года. Частота равна числу счетов продажи. Денежная оценка учитывает валовую выручку. Процентильные ранги дают баллы от 1 до 5. Недавние покупки получают более высокий балл.")
    table([["Segment","Buyers","Gross GBP"] if en else ["Сегмент","Клиенты","Оборот"]]+
          [[name if en else label, f"{segments.loc[name,'size']:,}", f"{segments.loc[name,'sum']:,.0f}"]
           for name,label in [("Champions","Лидеры"),("At risk","В зоне риска"),("One-time","Разовые"),("Regular","Остальные")]])
    section("Repeat purchases" if en else "Повторные покупки",
            "2,845 of 4,338 identified buyers ordered again. The 911 buyers scoring at least 4 on all three dimensions generated £5.69m. The at-risk group has recency scores of 1 or 2 and frequency scores of 3 or higher."
            if en else "Из 4 338 известных покупателей 2 845 вернулись за новой покупкой. У 911 лидеров минимум 4 балла по каждому параметру. Они принесли 5,69 млн фунтов. У группы риска давность оценена в 1 или 2 балла, частота в 3 и выше.")
    chart("cohort")
    section("Cohort retention (%)" if en else "Удержание по когортам (%)",
            "Each row groups buyers by their first observed sale month. Cells show the percentage of that group buying in a given month. Blank cells fall beyond November 2011. January's cohort retained 22.1% in month one. Earlier purchase histories are unavailable."
            if en else "Строка объединяет клиентов по месяцу первой наблюдаемой покупки. Ячейки показывают долю группы, купившую в соответствующем месяце. Пустые ячейки выходят за ноябрь 2011 года. В январской когорте через месяц вернулись 22,1%. История до начала периода неизвестна.")
    pdf.showPage()
    start(4,"Products and decisions" if en else "Товары и решения")
    section("ABC analysis" if en else "ABC-анализ",
            "Codes are ranked by gross sales. The first 804 codes account for 80% of gross sales. Group B covers the next 15%, group C the remaining 5%. Each code that crosses a threshold stays in the preceding group. This ranking includes service charges."
            if en else "Коды ранжированы по валовой выручке. Первые 804 кода дают 80% оборота. Группа B охватывает следующие 15%, группа C оставшиеся 5%. Код, пересекающий порог, остаётся в предыдущей группе. Рейтинг включает услуги.")
    table([["Code","Units","Gross GBP","Net GBP"] if en else ["Код","Штук","Валовая","Чистая"]]+
          [[code,f"{p.loc[code,'units']:,}",f"{p.loc[code,'revenue']:,.0f}",f"{net[code]:,.0f}"] for code in p.index[:5]])
    section("Returns and cancellations" if en else "Возвраты и отмены",
            "3,836 credit invoices represent 16.12% of sales and credit invoices together. This ratio cannot establish how many original orders were returned. AMAZONFEE alone accounts for £235,282 of credits. Code 23843 has a sale and credit of £168,470 each."
            if en else "3 836 счетов отмены составляют 16,12% всех счетов продаж и отмен. По этой доле нельзя определить число возвращённых заказов. На AMAZONFEE приходится 235 282 фунта отмен. По коду 23843 продажа и отмена на 168 470 фунтов взаимно компенсируются.")
    section("Recommendations" if en else "Рекомендации",
            "Separate postage (DOT) and fees before setting stock targets. Review code 22423 first: its net sales reached £164,762. Test a reminder for the 765 at-risk customers against a random holdout. Measure repeat purchases over 30 days. Reconcile credits with original invoices before setting return targets."
            if en else "Перед закупкой отделите доставку DOT и комиссии. Начните с кода 22423, по которому чистая выручка достигла 164 762 фунтов. Для 765 клиентов группы риска проверьте эффект напоминания на случайной контрольной группе. Сравните повторные покупки за 30 дней. Для оценки возвратов свяжите отмены с исходными счетами.")
    section("Limits and conclusion" if en else "Ограничения и вывод",
            "No cost, traffic or acquisition data is available. The analysis supports sales planning and a retention experiment. It cannot establish profit or the causal effect of a campaign. Track net sales by code alongside gross revenue to identify reversals."
            if en else "Нет данных о себестоимости, посещениях и привлечении клиентов. Анализ помогает спланировать продажи и эксперимент по удержанию. Прибыль и эффект кампании по этим данным определить нельзя. Сопоставляйте валовую и чистую выручку по кодам, чтобы замечать крупные отмены.")
    pdf.save()


if __name__ == "__main__":
    for lang in ("en", "ru"):
        make(lang)
