"""Reproducible cleaning pipeline for the Olist Brazilian E-Commerce dataset.

Reads  : data/raw/*.csv            (never modified)
Writes : data/processed/*.csv      (cleaned dimension + fact tables)
         data/processed/cleaning_log.json (before/after counts used by the report)

Run from the project root:  python3 python/01_clean_data.py
"""
import os
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = Path(os.environ.get("OLIST_RAW", ROOT / "data" / "raw"))
OUT = Path(os.environ.get("OLIST_PROCESSED", ROOT / "data" / "processed"))
OUT.mkdir(parents=True, exist_ok=True)

log = {}

# ------------------------------------------------------------------ load raw
orders = pd.read_csv(RAW / "olist_orders_dataset.csv")
items = pd.read_csv(RAW / "olist_order_items_dataset.csv")
cust = pd.read_csv(RAW / "olist_customers_dataset.csv")
prod = pd.read_csv(RAW / "olist_products_dataset.csv")
pay = pd.read_csv(RAW / "olist_order_payments_dataset.csv")
rev = pd.read_csv(RAW / "olist_order_reviews_dataset.csv")
sell = pd.read_csv(RAW / "olist_sellers_dataset.csv")
trans = pd.read_csv(RAW / "product_category_name_translation.csv")

log["raw_rows"] = {k: len(v) for k, v in dict(orders=orders, items=items, customers=cust, products=prod,
                                                payments=pay, reviews=rev, sellers=sell).items()}

# ------------------------------------------------------------------ orders
date_cols = ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
             "order_delivered_customer_date", "order_estimated_delivery_date"]
log["orders_null_before"] = orders[date_cols].isna().sum().to_dict()
for c in date_cols:
    orders[c] = pd.to_datetime(orders[c], errors="coerce")
log["orders_unparseable_dates"] = int(sum(orders[c].isna().sum() for c in date_cols) - sum(log["orders_null_before"].values()))

# impossible / illogical timestamp sequences
log["approved_before_purchase"] = int((orders.order_approved_at < orders.order_purchase_timestamp).sum())
log["carrier_before_approved"] = int((orders.order_delivered_carrier_date < orders.order_approved_at).sum())
log["delivered_before_carrier"] = int((orders.order_delivered_customer_date < orders.order_delivered_carrier_date).sum())
log["delivered_before_purchase"] = int((orders.order_delivered_customer_date < orders.order_purchase_timestamp).sum())

orders["purchase_date"] = orders.order_purchase_timestamp.dt.normalize()
orders["purchase_month"] = orders.order_purchase_timestamp.dt.to_period("M").astype(str)
orders["purchase_year"] = orders.order_purchase_timestamp.dt.year
orders["purchase_dow"] = orders.order_purchase_timestamp.dt.day_name()
orders["purchase_hour"] = orders.order_purchase_timestamp.dt.hour
orders["delivery_days"] = (orders.order_delivered_customer_date - orders.order_purchase_timestamp).dt.total_seconds() / 86400
orders["delay_days"] = (orders.order_delivered_customer_date - orders.order_estimated_delivery_date).dt.total_seconds() / 86400
orders["is_late"] = np.where(orders.delay_days.notna(), (orders.delay_days > 0).astype(int), np.nan)
orders["dq_delivered_missing_date"] = ((orders.order_status == "delivered") & orders.order_delivered_customer_date.isna()).astype(int)
orders["is_valid_sale"] = (~orders.order_status.isin(["canceled", "unavailable"])).astype(int)
log["delivered_missing_delivery_date"] = int(orders.dq_delivered_missing_date.sum())
log["status_counts"] = orders.order_status.value_counts().to_dict()
log["orders_by_month"] = orders.purchase_month.value_counts().sort_index().to_dict()

# Analysis window: first/last months are partial/sparse in the raw data
monthly = orders.groupby("purchase_month").size()
log["analysis_window"] = {"start": "2017-01", "end": "2018-08"}
orders["in_analysis_window"] = orders.purchase_month.between("2017-01", "2018-08").astype(int)
log["orders_outside_window"] = int((orders.in_analysis_window == 0).sum())

# ------------------------------------------------------------------ customers
cust["customer_city"] = cust.customer_city.str.strip().str.lower()
cust["customer_state"] = cust.customer_state.str.strip().str.upper()
log["customers"] = {"customer_id_unique": int(cust.customer_id.nunique()),
                    "customer_unique_id_unique": int(cust.customer_unique_id.nunique()),
                    "zip_prefix_leading_zero_risk": int((cust.customer_zip_code_prefix < 10000).sum())}
cust["customer_zip_code_prefix"] = cust.customer_zip_code_prefix.astype(str).str.zfill(5)

# ------------------------------------------------------------------ sellers
sell["seller_city"] = sell.seller_city.str.strip().str.lower()
sell["seller_state"] = sell.seller_state.str.strip().str.upper()
sell["seller_zip_code_prefix"] = sell.seller_zip_code_prefix.astype(str).str.zfill(5)

# ------------------------------------------------------------------ products
prod = prod.rename(columns={"product_name_lenght": "product_name_length",
                            "product_description_lenght": "product_description_length"})
log["products_null_before"] = prod.isna().sum()[prod.isna().sum() > 0].to_dict()
missing_trans = sorted(set(prod.product_category_name.dropna()) - set(trans.product_category_name))
log["categories_without_translation"] = missing_trans
manual = {"pc_gamer": "pc_gamer",
          "portateis_cozinha_e_preparadores_de_alimentos": "portable_kitchen_food_preparers"}
assert set(missing_trans) <= set(manual), f"unexpected untranslated categories: {missing_trans}"
tmap = dict(zip(trans.product_category_name, trans.product_category_name_english)) | manual
prod["category_en"] = prod.product_category_name.map(tmap).fillna("unknown")
log["products_unknown_category"] = int((prod.category_en == "unknown").sum())
prod["volume_cm3"] = prod.product_length_cm * prod.product_height_cm * prod.product_width_cm

# ------------------------------------------------------------------ payments
log["payments"] = {"value_le_0": int((pay.payment_value <= 0).sum()),
                   "not_defined_type": int((pay.payment_type == "not_defined").sum()),
                   "installments_0": int((pay.payment_installments == 0).sum())}
pay_valid = pay[pay.payment_type != "not_defined"].copy()
# order-level payment summary: main method = method carrying the largest value
pay_sorted = pay.sort_values(["order_id", "payment_value", "payment_sequential"], ascending=[True, False, True])
main_pay = pay_sorted.drop_duplicates("order_id")[["order_id", "payment_type"]].rename(columns={"payment_type": "main_payment_type"})
pay_order = (pay.groupby("order_id")
             .agg(payment_value=("payment_value", "sum"), payment_count=("payment_sequential", "count"),
                  max_installments=("payment_installments", "max"))
             .reset_index().merge(main_pay, on="order_id"))

# ------------------------------------------------------------------ reviews
log["reviews"] = {"rows_before": len(rev), "dup_review_id": int(rev.review_id.duplicated().sum()),
                  "orders_with_multiple_reviews": int(rev.order_id.duplicated().sum()),
                  "score_out_of_range": int((~rev.review_score.between(1, 5)).sum())}
rev["review_creation_date"] = pd.to_datetime(rev.review_creation_date, errors="coerce")
rev["review_answer_timestamp"] = pd.to_datetime(rev.review_answer_timestamp, errors="coerce")
rev["has_comment"] = rev.review_comment_message.notna().astype(int)
rev = (rev.sort_values(["order_id", "review_answer_timestamp"])
       .drop_duplicates("order_id", keep="last")
       [["review_id", "order_id", "review_score", "has_comment", "review_creation_date", "review_answer_timestamp"]])
log["reviews"]["rows_after"] = len(rev)

# ------------------------------------------------------------------ items
items["shipping_limit_date"] = pd.to_datetime(items.shipping_limit_date, errors="coerce")
items["item_total"] = items.price + items.freight_value
q1, q3 = items.price.quantile([.25, .75])
iqr_cap = q3 + 3 * (q3 - q1)
items["price_outlier_flag"] = (items.price > iqr_cap).astype(int)
log["items"] = {"price_le_0": int((items.price <= 0).sum()), "freight_lt_0": int((items.freight_value < 0).sum()),
                "freight_eq_0": int((items.freight_value == 0).sum()), "extreme_price_threshold_Q3+3IQR": float(iqr_cap),
                "extreme_price_rows": int(items.price_outlier_flag.sum()), "max_price": float(items.price.max())}
log["orders_without_items"] = int((~orders.order_id.isin(items.order_id)).sum())
log["orders_without_items_status"] = orders[~orders.order_id.isin(items.order_id)].order_status.value_counts().to_dict()

# ------------------------------------------------------------------ order-level fact
order_items_agg = (items.groupby("order_id")
                   .agg(n_items=("order_item_id", "count"), items_value=("price", "sum"),
                        freight_value=("freight_value", "sum"), n_sellers=("seller_id", "nunique"),
                        n_products=("product_id", "nunique")).reset_index())
fact_orders = (orders.merge(cust[["customer_id", "customer_unique_id", "customer_city", "customer_state"]], on="customer_id", how="left")
               .merge(order_items_agg, on="order_id", how="left")
               .merge(pay_order, on="order_id", how="left")
               .merge(rev[["order_id", "review_score"]], on="order_id", how="left"))
fact_orders["order_total"] = fact_orders.items_value + fact_orders.freight_value
log["fact_orders_rows"] = len(fact_orders)

# ------------------------------------------------------------------ item-level fact (denormalised)
fact_items = (items.merge(orders[["order_id", "customer_id", "order_status", "order_purchase_timestamp", "purchase_date",
                                  "purchase_month", "purchase_year", "delivery_days", "delay_days", "is_late",
                                  "is_valid_sale", "in_analysis_window"]], on="order_id", how="left")
              .merge(cust[["customer_id", "customer_unique_id", "customer_city", "customer_state"]], on="customer_id", how="left")
              .merge(prod[["product_id", "category_en"]], on="product_id", how="left")
              .merge(sell[["seller_id", "seller_city", "seller_state"]], on="seller_id", how="left")
              .merge(rev[["order_id", "review_score"]], on="order_id", how="left")
              .merge(main_pay, on="order_id", how="left"))
fact_items["category_en"] = fact_items.category_en.fillna("unknown")
assert len(fact_items) == len(items), "join fan-out detected"
assert fact_orders.order_id.is_unique

# ------------------------------------------------------------------ save
fact_orders.to_csv(OUT / "fact_orders.csv", index=False)
fact_items.to_csv(OUT / "fact_order_items.csv", index=False)
cust.to_csv(OUT / "dim_customers.csv", index=False)
prod.to_csv(OUT / "dim_products.csv", index=False)
sell.to_csv(OUT / "dim_sellers.csv", index=False)
pay.to_csv(OUT / "fact_payments.csv", index=False)
rev.to_csv(OUT / "fact_reviews.csv", index=False)
log["processed_rows"] = {"fact_orders": len(fact_orders), "fact_order_items": len(fact_items),
                         "dim_customers": len(cust), "dim_products": len(prod), "dim_sellers": len(sell),
                         "fact_payments": len(pay), "fact_reviews": len(rev)}
(OUT / "cleaning_log.json").write_text(json.dumps(log, indent=2, default=str))
print(json.dumps({k: v for k, v in log.items() if k != "orders_by_month"}, indent=2, default=str))
print("orders_by_month:", log["orders_by_month"])
