-- Place Laurier - EDA queries (PostgreSQL, schema laurier_raw). Sprint 1, 420-977-VA.
-- AI-assisted (Claude). Every query rebuilds the cleaned lines in SQL (see shared CTE) so results match the pandas fact table.
-- Run on Neon with psql / pgAdmin, or through src/sql_utils.run_sql() (falls back to a local SQLite mirror).


-- ======================================================================
-- Q1 - Monthly GMV, orders and AOV (non-canceled orders)
-- ======================================================================
WITH ord AS (SELECT DISTINCT * FROM laurier_raw.orders),                        -- drop exact duplicate orders
itm AS (SELECT DISTINCT * FROM laurier_raw.order_items),                         -- drop exact duplicate lines
line AS (                                                                        -- cleaned order lines
  SELECT i.order_id, i.seller_id,
         CASE WHEN p.category = 'Maison et jardin' THEN 'Maison & Jardin'
              WHEN p.category IN ('Electronique', 'ÉLECTRONIQUE') THEN 'Électronique'
              ELSE p.category END AS category,                                   -- label variants
         CASE WHEN i.quantity = 0 THEN 1 ELSE i.quantity END AS qty,             -- quantity 0 -> 1 (payments confirm)
         CASE WHEN i.unit_price >= 99999
              THEN ROUND(CAST(p.list_price * 0.975 AS NUMERIC), 2) ELSE i.unit_price END AS price,  -- placeholder price
         ABS(i.freight_value) AS freight                                         -- negative freight
  FROM itm i JOIN laurier_raw.products p ON p.product_id = i.product_id
  WHERE NOT (i.unit_price >= 99999 AND EXISTS (                                  -- placeholder twin of a real line
        SELECT 1 FROM itm j WHERE j.order_id = i.order_id AND j.item_seq = i.item_seq AND j.unit_price < 99999))
),
val AS (SELECT order_id, SUM(price * qty) AS items_value, SUM(freight) AS freight,
               SUM(price * qty + freight) AS order_value FROM line GROUP BY order_id)
SELECT substr(CAST(o.order_purchase_ts AS TEXT), 1, 7) AS month,
       COUNT(*) AS orders, ROUND(SUM(v.order_value), 0) AS gmv, ROUND(AVG(v.order_value), 2) AS aov
FROM ord o JOIN val v ON v.order_id = o.order_id
WHERE o.order_status <> 'canceled'
GROUP BY 1 ORDER BY 1;

-- ======================================================================
-- Q4 - GMV and GMV per active customer by region
-- ======================================================================
WITH ord AS (SELECT DISTINCT * FROM laurier_raw.orders),                        -- drop exact duplicate orders
itm AS (SELECT DISTINCT * FROM laurier_raw.order_items),                         -- drop exact duplicate lines
line AS (                                                                        -- cleaned order lines
  SELECT i.order_id, i.seller_id,
         CASE WHEN p.category = 'Maison et jardin' THEN 'Maison & Jardin'
              WHEN p.category IN ('Electronique', 'ÉLECTRONIQUE') THEN 'Électronique'
              ELSE p.category END AS category,                                   -- label variants
         CASE WHEN i.quantity = 0 THEN 1 ELSE i.quantity END AS qty,             -- quantity 0 -> 1 (payments confirm)
         CASE WHEN i.unit_price >= 99999
              THEN ROUND(CAST(p.list_price * 0.975 AS NUMERIC), 2) ELSE i.unit_price END AS price,  -- placeholder price
         ABS(i.freight_value) AS freight                                         -- negative freight
  FROM itm i JOIN laurier_raw.products p ON p.product_id = i.product_id
  WHERE NOT (i.unit_price >= 99999 AND EXISTS (                                  -- placeholder twin of a real line
        SELECT 1 FROM itm j WHERE j.order_id = i.order_id AND j.item_seq = i.item_seq AND j.unit_price < 99999))
),
val AS (SELECT order_id, SUM(price * qty) AS items_value, SUM(freight) AS freight,
               SUM(price * qty + freight) AS order_value FROM line GROUP BY order_id)
SELECT c.region, COUNT(DISTINCT o.customer_id) AS customers, ROUND(SUM(v.order_value), 0) AS gmv,
       ROUND(SUM(v.order_value) / COUNT(DISTINCT o.customer_id), 0) AS gmv_per_customer
FROM ord o JOIN val v ON v.order_id = o.order_id JOIN laurier_raw.customers c ON c.customer_id = o.customer_id
WHERE o.order_status <> 'canceled'
GROUP BY c.region ORDER BY gmv DESC;

-- ======================================================================
-- Q9 - GMV and freight burden by category
-- ======================================================================
WITH ord AS (SELECT DISTINCT * FROM laurier_raw.orders),                        -- drop exact duplicate orders
itm AS (SELECT DISTINCT * FROM laurier_raw.order_items),                         -- drop exact duplicate lines
line AS (                                                                        -- cleaned order lines
  SELECT i.order_id, i.seller_id,
         CASE WHEN p.category = 'Maison et jardin' THEN 'Maison & Jardin'
              WHEN p.category IN ('Electronique', 'ÉLECTRONIQUE') THEN 'Électronique'
              ELSE p.category END AS category,                                   -- label variants
         CASE WHEN i.quantity = 0 THEN 1 ELSE i.quantity END AS qty,             -- quantity 0 -> 1 (payments confirm)
         CASE WHEN i.unit_price >= 99999
              THEN ROUND(CAST(p.list_price * 0.975 AS NUMERIC), 2) ELSE i.unit_price END AS price,  -- placeholder price
         ABS(i.freight_value) AS freight                                         -- negative freight
  FROM itm i JOIN laurier_raw.products p ON p.product_id = i.product_id
  WHERE NOT (i.unit_price >= 99999 AND EXISTS (                                  -- placeholder twin of a real line
        SELECT 1 FROM itm j WHERE j.order_id = i.order_id AND j.item_seq = i.item_seq AND j.unit_price < 99999))
),
val AS (SELECT order_id, SUM(price * qty) AS items_value, SUM(freight) AS freight,
               SUM(price * qty + freight) AS order_value FROM line GROUP BY order_id)
SELECT l.category, ROUND(SUM(l.price * l.qty + l.freight), 0) AS gmv,
       ROUND(100.0 * SUM(l.freight) / SUM(l.price * l.qty), 1) AS freight_pct_of_item_value
FROM line l JOIN ord o ON o.order_id = l.order_id
WHERE o.order_status <> 'canceled'
GROUP BY l.category ORDER BY gmv DESC;

-- ======================================================================
-- Q10 - Seller concentration: ten largest sellers and cumulative share
-- ======================================================================
WITH ord AS (SELECT DISTINCT * FROM laurier_raw.orders),                        -- drop exact duplicate orders
itm AS (SELECT DISTINCT * FROM laurier_raw.order_items),                         -- drop exact duplicate lines
line AS (                                                                        -- cleaned order lines
  SELECT i.order_id, i.seller_id,
         CASE WHEN p.category = 'Maison et jardin' THEN 'Maison & Jardin'
              WHEN p.category IN ('Electronique', 'ÉLECTRONIQUE') THEN 'Électronique'
              ELSE p.category END AS category,                                   -- label variants
         CASE WHEN i.quantity = 0 THEN 1 ELSE i.quantity END AS qty,             -- quantity 0 -> 1 (payments confirm)
         CASE WHEN i.unit_price >= 99999
              THEN ROUND(CAST(p.list_price * 0.975 AS NUMERIC), 2) ELSE i.unit_price END AS price,  -- placeholder price
         ABS(i.freight_value) AS freight                                         -- negative freight
  FROM itm i JOIN laurier_raw.products p ON p.product_id = i.product_id
  WHERE NOT (i.unit_price >= 99999 AND EXISTS (                                  -- placeholder twin of a real line
        SELECT 1 FROM itm j WHERE j.order_id = i.order_id AND j.item_seq = i.item_seq AND j.unit_price < 99999))
),
val AS (SELECT order_id, SUM(price * qty) AS items_value, SUM(freight) AS freight,
               SUM(price * qty + freight) AS order_value FROM line GROUP BY order_id)
, s AS (SELECT l.seller_id, SUM(l.price * l.qty + l.freight) AS gmv
        FROM line l JOIN ord o ON o.order_id = l.order_id WHERE o.order_status <> 'canceled' GROUP BY l.seller_id)
SELECT seller_id, ROUND(gmv, 0) AS gmv, ROUND(100.0 * gmv / SUM(gmv) OVER (), 2) AS share_pct,
       ROUND(100.0 * SUM(gmv) OVER (ORDER BY gmv DESC) / SUM(gmv) OVER (), 2) AS cumulative_share_pct
FROM s ORDER BY gmv DESC LIMIT 10;

-- ======================================================================
-- Q12 - Delivery time and on-time rate by region
-- ======================================================================
WITH ord AS (SELECT DISTINCT * FROM laurier_raw.orders),                        -- drop exact duplicate orders
itm AS (SELECT DISTINCT * FROM laurier_raw.order_items),                         -- drop exact duplicate lines
line AS (                                                                        -- cleaned order lines
  SELECT i.order_id, i.seller_id,
         CASE WHEN p.category = 'Maison et jardin' THEN 'Maison & Jardin'
              WHEN p.category IN ('Electronique', 'ÉLECTRONIQUE') THEN 'Électronique'
              ELSE p.category END AS category,                                   -- label variants
         CASE WHEN i.quantity = 0 THEN 1 ELSE i.quantity END AS qty,             -- quantity 0 -> 1 (payments confirm)
         CASE WHEN i.unit_price >= 99999
              THEN ROUND(CAST(p.list_price * 0.975 AS NUMERIC), 2) ELSE i.unit_price END AS price,  -- placeholder price
         ABS(i.freight_value) AS freight                                         -- negative freight
  FROM itm i JOIN laurier_raw.products p ON p.product_id = i.product_id
  WHERE NOT (i.unit_price >= 99999 AND EXISTS (                                  -- placeholder twin of a real line
        SELECT 1 FROM itm j WHERE j.order_id = i.order_id AND j.item_seq = i.item_seq AND j.unit_price < 99999))
),
val AS (SELECT order_id, SUM(price * qty) AS items_value, SUM(freight) AS freight,
               SUM(price * qty + freight) AS order_value FROM line GROUP BY order_id)
, d AS (SELECT c.region, o.delivered_ts, o.order_purchase_ts, o.estimated_delivery_date
       FROM ord o JOIN laurier_raw.customers c ON c.customer_id = o.customer_id
       WHERE o.delivered_ts IS NOT NULL AND o.delivered_ts >= o.shipped_ts)       -- impossible timestamps excluded
SELECT region, COUNT(*) AS delivered_orders,
       ROUND(AVG(EXTRACT(EPOCH FROM (CAST(delivered_ts AS timestamp) - CAST(order_purchase_ts AS timestamp))) / 86400.0), 2) AS avg_days,
       ROUND(100.0 * AVG(CASE WHEN substr(CAST(delivered_ts AS TEXT), 1, 10) <= substr(CAST(estimated_delivery_date AS TEXT), 1, 10)
                              THEN 1.0 ELSE 0.0 END), 1) AS on_time_pct
FROM d GROUP BY region ORDER BY on_time_pct;

-- ======================================================================
-- Q14 - Laurier vs seller fulfilment: overall, then within region (Simpson's paradox)
-- ======================================================================
WITH ord AS (SELECT DISTINCT * FROM laurier_raw.orders),                        -- drop exact duplicate orders
itm AS (SELECT DISTINCT * FROM laurier_raw.order_items),                         -- drop exact duplicate lines
line AS (                                                                        -- cleaned order lines
  SELECT i.order_id, i.seller_id,
         CASE WHEN p.category = 'Maison et jardin' THEN 'Maison & Jardin'
              WHEN p.category IN ('Electronique', 'ÉLECTRONIQUE') THEN 'Électronique'
              ELSE p.category END AS category,                                   -- label variants
         CASE WHEN i.quantity = 0 THEN 1 ELSE i.quantity END AS qty,             -- quantity 0 -> 1 (payments confirm)
         CASE WHEN i.unit_price >= 99999
              THEN ROUND(CAST(p.list_price * 0.975 AS NUMERIC), 2) ELSE i.unit_price END AS price,  -- placeholder price
         ABS(i.freight_value) AS freight                                         -- negative freight
  FROM itm i JOIN laurier_raw.products p ON p.product_id = i.product_id
  WHERE NOT (i.unit_price >= 99999 AND EXISTS (                                  -- placeholder twin of a real line
        SELECT 1 FROM itm j WHERE j.order_id = i.order_id AND j.item_seq = i.item_seq AND j.unit_price < 99999))
),
val AS (SELECT order_id, SUM(price * qty) AS items_value, SUM(freight) AS freight,
               SUM(price * qty + freight) AS order_value FROM line GROUP BY order_id)
, d AS (SELECT c.region, o.fulfillment,
       EXTRACT(EPOCH FROM (CAST(o.delivered_ts AS timestamp) - CAST(o.order_purchase_ts AS timestamp))) / 86400.0 AS days
       FROM ord o JOIN laurier_raw.customers c ON c.customer_id = o.customer_id
       WHERE o.delivered_ts IS NOT NULL AND o.delivered_ts >= o.shipped_ts)
SELECT region, fulfillment, n, avg_days FROM (
  SELECT 'ALL' AS region, fulfillment, COUNT(*) AS n, ROUND(AVG(days), 2) AS avg_days FROM d GROUP BY fulfillment
  UNION ALL
  SELECT region, fulfillment, COUNT(*), ROUND(AVG(days), 2) FROM d GROUP BY region, fulfillment) t
ORDER BY CASE WHEN region = 'ALL' THEN 0 ELSE 1 END, region, fulfillment;
