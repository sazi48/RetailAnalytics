CREATE SCHEMA IF NOT EXISTS retail;
CREATE TABLE IF NOT EXISTS retail.product (
    code text PRIMARY KEY
);
CREATE TABLE IF NOT EXISTS retail.customer (
    id text PRIMARY KEY
);
CREATE TABLE IF NOT EXISTS retail.line (
    line_id integer PRIMARY KEY CHECK (line_id >= 2),
    invoice text NOT NULL,
    code text NOT NULL REFERENCES retail.product(code),
    description text,
    quantity integer NOT NULL,
    occurred timestamp NOT NULL,
    price numeric(14,3) NOT NULL,
    customer_id text REFERENCES retail.customer(id),
    country text NOT NULL,
    duplicate boolean NOT NULL,
    kind text NOT NULL CHECK (kind IN ('sale','cancel','other')),
    amount numeric(18,3) GENERATED ALWAYS AS (quantity * price) STORED,
    CHECK (kind = 'other' OR
           (price > 0 AND ((kind = 'sale' AND quantity > 0 AND left(invoice,1) <> 'C')
                        OR (kind = 'cancel' AND quantity < 0 AND left(invoice,1) = 'C'))))
);
CREATE INDEX IF NOT EXISTS line_customer_date ON retail.line(customer_id, occurred);
CREATE INDEX IF NOT EXISTS line_product ON retail.line(code);
CREATE INDEX IF NOT EXISTS line_date ON retail.line(occurred);
CREATE OR REPLACE VIEW retail.monthly AS
SELECT date_trunc('month', occurred)::date AS month,
       sum(amount) FILTER (WHERE kind='sale') AS gross,
       sum(amount) AS net,
       count(DISTINCT invoice) FILTER (WHERE kind='sale') AS orders
FROM retail.line WHERE kind <> 'other'
GROUP BY 1;
