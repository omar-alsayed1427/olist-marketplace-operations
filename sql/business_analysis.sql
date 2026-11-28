-- =====================================================================
-- business_analysis.sql  |  INTERMEDIATE (Q09-Q18) and ADVANCED (Q19-Q27)
-- Scope: v_sales / v_orders / v_delivered (see data_cleaning.sql)
-- =====================================================================

-- ############################ INTERMEDIATE ############################

-- @Q09 | INTERMEDIATE | D. Product Analysis
-- Question: Which sizeable categories (100+ items) have the highest average selling price?
-- Explanation: HAVING filters grouped results (not rows) so tiny categories do not distort the ranking.
SELECT category_en,
       COUNT(*)              AS items_sold,
       ROUND(AVG(price), 2)  AS avg_price,
       ROUND(SUM(price), 2)  AS revenue
FROM v_sales
GROUP BY category_en
HAVING COUNT(*) >= 100
ORDER BY avg_price DESC
LIMIT 10;

-- @Q10 | INTERMEDIATE | A. Sales Performance
-- Question: Which states have the highest average order value (states with 500+ orders)?
-- Explanation: Order-level AOV from v_orders; HAVING keeps statistically meaningful states only.
SELECT customer_state,
       COUNT(*)                   AS orders,
       ROUND(AVG(items_value), 2) AS avg_order_value
FROM v_orders
GROUP BY customer_state
HAVING COUNT(*) >= 500
ORDER BY avg_order_value DESC;

-- @Q11 | INTERMEDIATE | B. Profitability (revenue quality)
-- Question: In which categories does freight eat the largest share of the item price?
-- Explanation: freight / price ratio per category (200+ items) - a proxy for margin pressure because cost data is not in the dataset.
SELECT category_en,
       COUNT(*)                                        AS items_sold,
       ROUND(AVG(price), 2)                            AS avg_price,
       ROUND(AVG(freight_value), 2)                    AS avg_freight,
       ROUND(100.0 * SUM(freight_value) / SUM(price), 2) AS freight_pct_of_price
FROM v_sales
GROUP BY category_en
HAVING COUNT(*) >= 200
ORDER BY freight_pct_of_price DESC
LIMIT 10;

-- @Q12 | INTERMEDIATE | G. Operational Performance
-- Question: Which states have the slowest deliveries and highest late rates?
-- Explanation: CASE-free aggregate on v_delivered; is_late is a 0/1 flag so AVG x 100 = late %.
SELECT customer_state,
       COUNT(*)                       AS delivered_orders,
       ROUND(AVG(delivery_days), 1)   AS avg_delivery_days,
       ROUND(100.0 * AVG(is_late), 2) AS late_rate_pct
FROM v_delivered
GROUP BY customer_state
HAVING COUNT(*) >= 300
ORDER BY avg_delivery_days DESC
LIMIT 10;

-- @Q13 | INTERMEDIATE | C. Customer Analysis
-- Question: How much does late delivery hurt the review score?
-- Explanation: CASE WHEN splits delivered orders into on-time vs late, then compares average score and share of 1-2 star reviews.
SELECT CASE WHEN is_late = 1 THEN 'Late' ELSE 'On time' END AS delivery_outcome,
       COUNT(*)                                         AS orders,
       ROUND(AVG(review_score), 2)                      AS avg_review_score,
       ROUND(100.0 * AVG(CASE WHEN review_score <= 2 THEN 1.0 ELSE 0 END), 2) AS pct_low_reviews
FROM v_delivered
WHERE review_score IS NOT NULL
GROUP BY delivery_outcome;

-- @Q14 | INTERMEDIATE | A. Sales Performance
-- Question: How concentrated is revenue among the top 10 sellers?
-- Explanation: JOIN to dim_sellers; share computed with a scalar subquery.
SELECT s.seller_id, d.seller_state,
       COUNT(DISTINCT s.order_id) AS orders,
       ROUND(SUM(s.price), 2)     AS revenue,
       ROUND(100.0 * SUM(s.price) / (SELECT SUM(price) FROM v_sales), 2) AS pct_of_total
FROM v_sales s
JOIN dim_sellers d ON d.seller_id = s.seller_id
GROUP BY s.seller_id, d.seller_state
ORDER BY revenue DESC
LIMIT 10;

-- @Q15 | INTERMEDIATE | A. Sales Performance
-- Question: Which order-value bands drive volume vs. revenue?
-- Explanation: CASE WHEN bins orders; window SUM() OVER () gives each band's share of the total.
SELECT band,
       COUNT(*)                                            AS orders,
       ROUND(SUM(items_value), 2)                          AS revenue,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)  AS pct_orders,
       ROUND(100.0 * SUM(items_value) / SUM(SUM(items_value)) OVER (), 2) AS pct_revenue
FROM (SELECT items_value,
             CASE WHEN items_value <  50  THEN '1. < 50'
                  WHEN items_value < 100  THEN '2. 50-99'
                  WHEN items_value < 200  THEN '3. 100-199'
                  WHEN items_value < 500  THEN '4. 200-499'
                  ELSE                         '5. 500+' END AS band
      FROM v_orders)
GROUP BY band
ORDER BY band;

-- @Q16 | INTERMEDIATE | B. Profitability (revenue quality)
-- Question: How are credit-card orders split by number of installments, and does AOV rise with installments?
-- Explanation: Bucketed installments via CASE; compares order count and average payment value.
SELECT CASE WHEN max_installments = 1 THEN '1 (pay in full)'
            WHEN max_installments BETWEEN 2 AND 3 THEN '2-3'
            WHEN max_installments BETWEEN 4 AND 6 THEN '4-6'
            WHEN max_installments BETWEEN 7 AND 10 THEN '7-10'
            ELSE '11+' END AS installment_bucket,
       COUNT(*)                     AS orders,
       ROUND(AVG(payment_value), 2) AS avg_payment_value
FROM v_orders
WHERE main_payment_type = 'credit_card'
  AND max_installments >= 1          -- 2 source rows record 0 installments (invalid); excluded
GROUP BY installment_bucket
ORDER BY MIN(max_installments);

-- @Q17 | INTERMEDIATE | F. Time Analysis
-- Question: On which weekday do customers order most?
-- Explanation: STRFTIME('%w') extracts weekday number (0=Sunday); CASE labels it.
SELECT CASE STRFTIME('%w', purchase_date)
            WHEN '0' THEN 'Sun' WHEN '1' THEN 'Mon' WHEN '2' THEN 'Tue' WHEN '3' THEN 'Wed'
            WHEN '4' THEN 'Thu' WHEN '5' THEN 'Fri' ELSE 'Sat' END AS weekday,
       COUNT(*)                   AS orders,
       ROUND(AVG(items_value), 2) AS avg_order_value
FROM v_orders
GROUP BY STRFTIME('%w', purchase_date)
ORDER BY STRFTIME('%w', purchase_date);

-- @Q18 | INTERMEDIATE | C. Customer Analysis
-- Question: What share of customers buy more than once, and how much revenue do they bring?
-- Explanation: CTE counts valid orders per real person (customer_unique_id, NOT customer_id); outer query segments them.
WITH per_customer AS (
    SELECT customer_unique_id,
           COUNT(*)           AS orders,
           SUM(items_value)   AS revenue
    FROM v_orders
    GROUP BY customer_unique_id
)
SELECT CASE WHEN orders = 1 THEN 'One-time' ELSE 'Repeat (2+)' END AS segment,
       COUNT(*)                                          AS customers,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_customers,
       ROUND(SUM(revenue), 2)                            AS revenue,
       ROUND(100.0 * SUM(revenue) / SUM(SUM(revenue)) OVER (), 2) AS pct_revenue
FROM per_customer
GROUP BY segment;

-- ############################ ADVANCED ############################

-- @Q19 | ADVANCED | F. Time Analysis
-- Question: What is the month-over-month revenue growth?
-- Explanation: CTE aggregates monthly revenue; LAG() window fetches the previous month for the growth %.
WITH monthly AS (
    SELECT purchase_month, SUM(price) AS revenue FROM v_sales GROUP BY purchase_month
)
SELECT purchase_month,
       ROUND(revenue, 2) AS revenue,
       ROUND(LAG(revenue) OVER (ORDER BY purchase_month), 2) AS prev_month_revenue,
       ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY purchase_month))
             / LAG(revenue) OVER (ORDER BY purchase_month), 1) AS mom_growth_pct
FROM monthly
ORDER BY purchase_month;

-- @Q20 | ADVANCED | F. Time Analysis
-- Question: What are cumulative revenue and the 3-month moving average (to smooth seasonality)?
-- Explanation: Running SUM and a ROWS BETWEEN 2 PRECEDING window frame.
WITH monthly AS (
    SELECT purchase_month, SUM(price) AS revenue FROM v_sales GROUP BY purchase_month
)
SELECT purchase_month,
       ROUND(revenue, 2) AS revenue,
       ROUND(SUM(revenue) OVER (ORDER BY purchase_month), 2) AS cumulative_revenue,
       ROUND(AVG(revenue) OVER (ORDER BY purchase_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS moving_avg_3m
FROM monthly
ORDER BY purchase_month;

-- @Q21 | ADVANCED | D. Product Analysis
-- Question: What are the top 3 categories by revenue in each year, and how did the ranking change?
-- Explanation: RANK() OVER (PARTITION BY year) inside a CTE, then filter rank <= 3.
WITH cat_year AS (
    SELECT purchase_year, category_en, SUM(price) AS revenue
    FROM v_sales GROUP BY purchase_year, category_en
), ranked AS (
    SELECT *, RANK() OVER (PARTITION BY purchase_year ORDER BY revenue DESC) AS rnk FROM cat_year
)
SELECT purchase_year, rnk AS rank, category_en, ROUND(revenue, 2) AS revenue
FROM ranked WHERE rnk <= 3
ORDER BY purchase_year, rnk;

-- @Q22 | ADVANCED | D. Product Analysis
-- Question: How many categories make up 80% of revenue (Pareto analysis)?
-- Explanation: Cumulative share via SUM() OVER (ORDER BY revenue DESC); outer query counts rows until 80%.
WITH cat AS (
    SELECT category_en, SUM(price) AS revenue FROM v_sales GROUP BY category_en
), cum AS (
    SELECT category_en, revenue,
           100.0 * SUM(revenue) OVER (ORDER BY revenue DESC) / SUM(revenue) OVER () AS cum_pct,
           ROW_NUMBER() OVER (ORDER BY revenue DESC) AS rn
    FROM cat
)
SELECT (SELECT COUNT(*) FROM cat)                              AS total_categories,
       (SELECT MIN(rn) FROM cum WHERE cum_pct >= 80)           AS categories_for_80pct_revenue,
       ROUND((SELECT cum_pct FROM cum WHERE rn = 10), 2)       AS top10_cum_pct;

-- @Q23 | ADVANCED | G. Operational Performance
-- Question: How do seller revenue quartiles compare on review score and late rate (sellers with 30+ orders)?
-- Explanation: NTILE(4) assigns revenue quartiles; outer query compares service quality across quartiles.
WITH seller_stats AS (
    SELECT s.seller_id,
           COUNT(DISTINCT s.order_id)     AS orders,
           SUM(s.price)                   AS revenue,
           AVG(s.review_score)            AS avg_score,
           AVG(s.is_late)                 AS late_rate
    FROM v_sales s
    WHERE s.delivery_days IS NOT NULL
    GROUP BY s.seller_id
    HAVING COUNT(DISTINCT s.order_id) >= 30
), q AS (
    SELECT *, NTILE(4) OVER (ORDER BY revenue DESC) AS revenue_quartile FROM seller_stats
)
SELECT revenue_quartile,
       COUNT(*)                         AS sellers,
       ROUND(SUM(revenue), 2)           AS revenue,
       ROUND(AVG(avg_score), 2)         AS avg_review_score,
       ROUND(100.0 * AVG(late_rate), 2) AS avg_late_rate_pct
FROM q GROUP BY revenue_quartile ORDER BY revenue_quartile;

-- @Q24 | ADVANCED | C. Customer Analysis
-- Question: Which first-purchase quarter cohorts came back to buy again?
-- Explanation: CTE finds each customer's first order date; a second CTE counts their orders; cohorts are grouped by first-purchase quarter.
WITH first_order AS (
    SELECT customer_unique_id, MIN(purchase_date) AS first_date, COUNT(*) AS orders
    FROM v_orders GROUP BY customer_unique_id
)
SELECT STRFTIME('%Y', first_date) || '-Q' || ((CAST(STRFTIME('%m', first_date) AS INTEGER) + 2) / 3) AS cohort,
       COUNT(*)                                            AS customers,
       SUM(CASE WHEN orders > 1 THEN 1 ELSE 0 END)         AS repeat_customers,
       ROUND(100.0 * SUM(CASE WHEN orders > 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS repeat_rate_pct
FROM first_order
GROUP BY cohort
ORDER BY cohort;

-- @Q25 | ADVANCED | E. Geographic Analysis
-- Question: Do same-state shipments cost less and arrive faster than cross-state shipments?
-- Explanation: JOIN items to sellers' state, CASE flags same-state, then compare freight, delivery time and late rate.
SELECT CASE WHEN customer_state = seller_state THEN 'Same state' ELSE 'Cross-state' END AS route_type,
       COUNT(*)                           AS items,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_items,
       ROUND(AVG(freight_value), 2)       AS avg_freight,
       ROUND(AVG(delivery_days), 1)       AS avg_delivery_days,
       ROUND(100.0 * AVG(is_late), 2)     AS late_rate_pct
FROM v_sales
WHERE delivery_days IS NOT NULL AND seller_state IS NOT NULL
GROUP BY route_type;

-- @Q26 | ADVANCED | C. Customer Analysis
-- Question: How does the size of the delivery delay change the review score?
-- Explanation: CASE buckets delay_days (negative = early); average score per bucket shows the tolerance threshold.
SELECT CASE WHEN delay_days <= -7 THEN '1. 7+ days early'
            WHEN delay_days <=  0 THEN '2. on time / up to 7 early'
            WHEN delay_days <=  3 THEN '3. 0-3 days late'
            WHEN delay_days <=  7 THEN '4. 3-7 days late'
            WHEN delay_days <= 14 THEN '5. 7-14 days late'
            ELSE                       '6. 14+ days late' END AS delay_bucket,
       COUNT(*)                    AS orders,
       ROUND(AVG(review_score), 2) AS avg_review_score
FROM v_delivered
WHERE review_score IS NOT NULL
GROUP BY delay_bucket
ORDER BY delay_bucket;

-- @Q27 | ADVANCED | E. Geographic Analysis
-- Question: Which states grew fastest comparing Jan-Aug 2017 with Jan-Aug 2018 (like-for-like months)?
-- Explanation: Conditional aggregation in a CTE builds both periods side by side; growth % ranks states with meaningful 2017 base.
WITH st AS (
    SELECT customer_state,
           SUM(CASE WHEN purchase_year = 2017 AND purchase_month <= '2017-08' THEN price ELSE 0 END) AS rev_2017,
           SUM(CASE WHEN purchase_year = 2018 THEN price ELSE 0 END)                                AS rev_2018
    FROM v_sales GROUP BY customer_state
)
SELECT customer_state,
       ROUND(rev_2017, 2) AS rev_jan_aug_2017,
       ROUND(rev_2018, 2) AS rev_jan_aug_2018,
       ROUND(100.0 * (rev_2018 - rev_2017) / rev_2017, 1) AS growth_pct
FROM st
WHERE rev_2017 >= 50000
ORDER BY growth_pct DESC
LIMIT 10;
