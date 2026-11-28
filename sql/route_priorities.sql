-- Which routes account for the most late orders, and how often are they late?
-- Each delivered order gets one origin. Keep mixed and missing origins visible.
WITH origins AS (
    SELECT order_id,
           CASE WHEN COUNT(seller_state) <> COUNT(*) THEN 'Unknown origin'
                WHEN COUNT(DISTINCT seller_state) > 1 THEN 'Multiple origins'
                ELSE MIN(seller_state) END AS origin
    FROM fact_order_items
    GROUP BY order_id
), routes AS (
    SELECT origin, customer_state AS destination, COUNT(*) AS delivered,
           SUM(is_late) AS late
    FROM v_delivered JOIN origins USING (order_id)
    WHERE order_estimated_delivery_date IS NOT NULL
    GROUP BY origin, customer_state
)
SELECT *, ROUND(100.0 * late / delivered, 2) AS late_pct,
       ROUND(100.0 * late / SUM(late) OVER (), 2) AS share_of_late_pct
FROM routes
ORDER BY late DESC, delivered DESC, origin, destination;
