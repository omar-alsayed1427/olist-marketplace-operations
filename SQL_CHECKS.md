# SQL checks

The SQL files ran in SQLite on 28 November 2026 using a fresh database. The database integrity check returned **ok**.

The schema and cleaning files loaded eight source tables. Eight exploratory queries and 19 business queries ran. All seven SQL and pandas checks passed.

- fact_orders rows: sql=99441 pandas=99441
- fact_order_items rows: sql=112650 pandas=112650
- sum(price) all items: sql=13591643.7 pandas=13591643.7
- valid+window revenue: sql=13449529.68 pandas=13449529.68
- fact_reviews rows: sql=98673 pandas=98673
- unknown-category products: sql=610 pandas=610
- late orders (delivered): sql=7827 pandas=7827

[Saved results for all 27 queries](sql/query_results.json)

## Follow-up decision query

[SQL](sql/route_priorities.sql) · [All routes](reports/route_priorities.csv)

This additional query ran against the rebuilt database. All route delivery and late counts matched a separate pandas grouping.
