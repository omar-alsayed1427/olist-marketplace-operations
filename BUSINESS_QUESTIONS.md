# Questions about orders and delivery

## Before joining the files

| Question | Finding |
| --- | --- |
| Could duplicate parent keys multiply rows across the seven key checks? | Each populated parent key was unique. |
| Do items, reviews and payments point to known orders? | All populated order IDs matched. |
| Which products would an inner translation join drop? | 610 products have no category and 13 have a category without a translation. |
| Does the payment join change raw item sales? | Direct joining adds R$617,606.61. Grouping payments first preserves 112,650 items and R$13,591,643.70 in sales. |

[Table inventory](data_quality/data_inventory.csv) · [Join definitions](data_quality/relationships.csv) · [Key results](data_quality/join_checks.csv) · [Payment test](data_quality/payment_fanout.py)

## Sales and delivery

The table follows the query IDs in the [saved results](sql/query_results.json). Open a query file and search for its ID to see the calculation.

| ID | Question | Query | Result rows |
| --- | --- | --- | ---: |
| Q01 | How many records does each cleaned table hold (data sanity check)? | [SQL](sql/exploratory_analysis.sql) | 6 |
| Q02 | What share of all orders ends in each order status? | [SQL](sql/exploratory_analysis.sql) | 8 |
| Q03 | What are the headline KPIs (revenue, freight, orders, items, customers, AOV)? | [SQL](sql/exploratory_analysis.sql) | 1 |
| Q04 | How do revenue and orders evolve month by month? | [SQL](sql/exploratory_analysis.sql) | 20 |
| Q05 | Which 10 product categories generate the most revenue? | [SQL](sql/exploratory_analysis.sql) | 10 |
| Q06 | Which 10 customer states generate the most revenue? | [SQL](sql/exploratory_analysis.sql) | 10 |
| Q07 | How do customers pay (payment-method mix by orders and value)? | [SQL](sql/exploratory_analysis.sql) | 4 |
| Q08 | How satisfied are customers (distribution of review scores)? | [SQL](sql/exploratory_analysis.sql) | 5 |
| Q09 | Which sizeable categories (100+ items) have the highest average selling price? | [SQL](sql/business_analysis.sql) | 10 |
| Q10 | Which states have the highest average order value (states with 500+ orders)? | [SQL](sql/business_analysis.sql) | 17 |
| Q11 | In which categories does freight eat the largest share of the item price? | [SQL](sql/business_analysis.sql) | 10 |
| Q12 | Which states have the slowest deliveries and highest late rates? | [SQL](sql/business_analysis.sql) | 10 |
| Q13 | How much does late delivery hurt the review score? | [SQL](sql/business_analysis.sql) | 2 |
| Q14 | How concentrated is revenue among the top 10 sellers? | [SQL](sql/business_analysis.sql) | 10 |
| Q15 | Which order-value bands drive volume vs. revenue? | [SQL](sql/business_analysis.sql) | 5 |
| Q16 | How are credit-card orders split by number of installments, and does AOV rise with installments? | [SQL](sql/business_analysis.sql) | 5 |
| Q17 | On which weekday do customers order most? | [SQL](sql/business_analysis.sql) | 7 |
| Q18 | What share of customers buy more than once, and how much revenue do they bring? | [SQL](sql/business_analysis.sql) | 2 |
| Q19 | What is the month-over-month revenue growth? | [SQL](sql/business_analysis.sql) | 20 |
| Q20 | What are cumulative revenue and the 3-month moving average (to smooth seasonality)? | [SQL](sql/business_analysis.sql) | 20 |
| Q21 | What are the top 3 categories by revenue in each year, and how did the ranking change? | [SQL](sql/business_analysis.sql) | 6 |
| Q22 | How many categories make up 80% of revenue (Pareto analysis)? | [SQL](sql/business_analysis.sql) | 1 |
| Q23 | How do seller revenue quartiles compare on review score and late rate (sellers with 30+ orders)? | [SQL](sql/business_analysis.sql) | 4 |
| Q24 | Which first-purchase quarter cohorts came back to buy again? | [SQL](sql/business_analysis.sql) | 7 |
| Q25 | Do same-state shipments cost less and arrive faster than cross-state shipments? | [SQL](sql/business_analysis.sql) | 2 |
| Q26 | How does the size of the delivery delay change the review score? | [SQL](sql/business_analysis.sql) | 6 |
| Q27 | Which states grew fastest comparing Jan-Aug 2017 with Jan-Aug 2018 (like-for-like months)? | [SQL](sql/business_analysis.sql) | 10 |

## Which delivery routes need attention first?

SP to SP had the largest number of late orders (1,911 of 30,586). SP to RJ had fewer deliveries but a much higher late rate (1,264 of 8,111, or 15.58%). Together these routes accounted for 40.59% of late orders. Start a volume review in SP and check promise dates and carrier performance on the RJ route. Each delivered order counts once. Orders from several origin states form a separate group. The comparison covers delivered orders with a recorded promise date.

[SQL](sql/route_priorities.sql) · [All routes](reports/route_priorities.csv)
