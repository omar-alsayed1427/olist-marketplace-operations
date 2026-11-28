# Olist marketplace operations

## Which delivery routes need attention first?

SP to SP had the largest number of late orders (1,911 of 30,586). SP to RJ had fewer deliveries but a much higher late rate (1,264 of 8,111, or 15.58%). Together these routes accounted for 40.59% of late orders. Start a volume review in SP and check promise dates and carrier performance on the RJ route. Each delivered order counts once. Orders from several origin states form a separate group. The comparison covers delivered orders with a recorded promise date.

**Next check.** The 15.58% late rate covers the full period. Before changing delivery promises, compare this route with the network month by month. Check both the rate and the number of orders to see whether the gap lasted or came from a few busy months.

[SQL](sql/route_priorities.sql) · [All routes](reports/route_priorities.csv)

![Decision review](images/decision-review.png)

Buyers gave late deliveries an average score of 2.57 out of 5. Orders that arrived on time scored 4.29. The delivery team can use this gap to decide which routes to check first.

![Review scores by delivery delay](images/charts/11_review_by_delay_bucket.png)

The analysis covers January 2017 to August 2018. It counts item sales separately from freight and leaves out canceled and unavailable orders. The data has sales prices but no product costs.

- [Business questions](BUSINESS_QUESTIONS.md)
- [Python analysis and charts](python/Data_Analysis_Project.ipynb)
- [Excel dashboard](excel/Marketplace%20Dashboard.xlsx)
- [Power BI report](powerbi)
- [SQL test results](SQL_CHECKS.md)

## Check the joins before measuring revenue

One order can have several items and several payments. Joining both files directly overstates raw item sales by 4.54%. Grouping payments by order first keeps the original item count and sales total. The audit uses the full raw files. The commercial analysis uses the reporting window described above. [Payment comparison](data_quality/payment_fanout.csv) · [Key checks](data_quality/join_checks.csv)

## How the numbers fit together

Count orders in the order table. Add item prices in the item table. An order can contain several items, so joining reviews directly to item rows would give some orders more weight in the average score.

```mermaid
flowchart LR
    Customer --> Orders
    Orders --> Items["Order items"]
    Product --> Items
    Seller --> Items
```

**Next decision.** Compare promise dates and actual delivery by route. Check routes with many late orders first. Product mix and buyer response rates can also affect review scores. [Operations findings](reports/Executive_Summary.md)

## Run the project


Download the Brazilian E-Commerce Public Dataset by Olist. Put its CSV files in `data/raw`. Keep the original filenames, including `product_category_name_translation.csv`. Run these commands from this folder. [Olist dataset and attribution](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

```sh
python -m pip install -r python/requirements.txt
python data_quality/check_keys.py data/raw
python data_quality/payment_fanout.py data/raw
python python/01_clean_data.py
python sql/run_sql.py
python python/02_build_excel.py
```

Run the notebook with `python/` as its working directory. For Power BI, open the PBIP inside `powerbi`, set **ProcessedFolder** to the full path of `data/processed` and refresh. The workbook generator writes a local Excel file containing the detailed tables. The SQL runner accepts `--output` for a fresh database path.

Olist published the source dataset under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The Olist data extracts, workbook and charts here are cleaned, aggregated or visualized adaptations of that dataset and are shared under the same terms.
