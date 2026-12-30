-- Monthly growth excludes the partial month.
WITH periods AS (
    SELECT *, lag(gross) OVER (ORDER BY month) AS previous
    FROM retail.monthly
)
SELECT month, gross, net, orders,
       CASE WHEN month < DATE '2011-12-01'
            THEN round(100 * (gross / nullif(previous,0) - 1),2) END AS growth_pct
FROM periods ORDER BY month;

-- Products with at least 100 orders, ranked by gross revenue.
WITH totals AS (
    SELECT code, sum(amount) AS gross, sum(quantity) AS units
    FROM retail.line WHERE kind='sale'
    GROUP BY code HAVING count(DISTINCT invoice) >= 100
)
SELECT code, units, gross, rank() OVER (ORDER BY gross DESC) AS position
FROM totals ORDER BY position, code;

-- First observed purchase and mean basket per customer.
WITH baskets AS (
    SELECT customer_id, invoice, min(occurred) AS first_line, sum(amount) AS basket
    FROM retail.line WHERE kind='sale' AND customer_id IS NOT NULL GROUP BY 1,2
), numbered AS (
    SELECT *, row_number() OVER (PARTITION BY customer_id ORDER BY first_line, invoice) AS seq
    FROM baskets
)
SELECT c.id, min(first_line) AS first_order, max(first_line) AS latest_order,
       count(*) AS orders, round(avg(basket),2) AS mean_basket
FROM retail.customer c INNER JOIN numbered n ON n.customer_id=c.id
GROUP BY c.id HAVING max(seq)>1 ORDER BY orders DESC;

-- Include products without a positive sale.
SELECT p.code, coalesce(sum(l.amount),0) AS gross
FROM retail.product p LEFT JOIN retail.line l ON l.code=p.code AND l.kind='sale'
GROUP BY p.code ORDER BY gross DESC;

-- Teaching example. Preserve all countries with cancellations.
SELECT c.country, coalesce(s.gross,0) AS gross, c.credits
FROM (SELECT country, sum(amount) AS gross FROM retail.line WHERE kind='sale' GROUP BY country) s
RIGHT JOIN (SELECT country, -sum(amount) AS credits FROM retail.line WHERE kind='cancel' GROUP BY country) c
USING (country) ORDER BY credits DESC;

-- Compare both sides by code, including codes with only credits.
SELECT code, coalesce(s.gross,0) AS gross, coalesce(c.credits,0) AS credits,
       coalesce(s.gross,0)-coalesce(c.credits,0) AS net
FROM (SELECT code, sum(amount) AS gross FROM retail.line WHERE kind='sale' GROUP BY code) s
FULL OUTER JOIN (SELECT code, -sum(amount) AS credits FROM retail.line WHERE kind='cancel' GROUP BY code) c
USING (code) ORDER BY credits DESC;
