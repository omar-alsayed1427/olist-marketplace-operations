"""Builds data/processed/olist.db, runs every SQL file, validates parity with the
pandas pipeline, and writes results to sql/query_results.json.

Run from project root:  python3 sql/run_sql.py
"""
import os
import json
import re
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, PROC, SQL = Path(os.environ.get("OLIST_RAW", ROOT / "data" / "raw")), Path(os.environ.get("OLIST_PROCESSED", ROOT / "data" / "processed")), ROOT / "sql"
import argparse
parser = argparse.ArgumentParser()
parser.add_argument("--output", type=Path, default=PROC / "olist.db")
DB = parser.parse_args().output
if DB.exists():
    raise FileExistsError(f"Database already exists: {DB}. Choose a fresh output folder for a rebuild.")
con = sqlite3.connect(DB)

def section(number, filename):
    print("\n" + "=" * 74)
    print(f"FILE {number} OF 4  |  {filename}")
    print("-" * 74, flush=True)

# 1. schema
section(1, "schema.sql")
con.executescript((SQL / "schema.sql").read_text())
print("Schema created. Loading the source tables:")

# 2. load raw CSVs 1:1 (strings stay strings, blanks become NULL)
files = {"raw_orders": "olist_orders_dataset.csv", "raw_order_items": "olist_order_items_dataset.csv",
         "raw_customers": "olist_customers_dataset.csv", "raw_products": "olist_products_dataset.csv",
         "raw_payments": "olist_order_payments_dataset.csv", "raw_reviews": "olist_order_reviews_dataset.csv",
         "raw_sellers": "olist_sellers_dataset.csv", "raw_category_translation": "product_category_name_translation.csv"}
for table, f in files.items():
    pd.read_csv(RAW / f).to_sql(table, con, if_exists="append", index=False)
    print(f"loaded {table}: {con.execute(f'select count(*) from {table}').fetchone()[0]:,}")

# 3. cleaning
section(2, "data_cleaning.sql")
con.executescript((SQL / "data_cleaning.sql").read_text())
con.commit()

# 4. parity checks vs pandas pipeline
checks = {}
fo = pd.read_csv(PROC / "fact_orders.csv"); fi = pd.read_csv(PROC / "fact_order_items.csv")
q = lambda s: con.execute(s).fetchone()[0]
checks["fact_orders rows"] = (q("select count(*) from fact_orders"), len(fo))
checks["fact_order_items rows"] = (q("select count(*) from fact_order_items"), len(fi))
checks["sum(price) all items"] = (round(q("select sum(price) from fact_order_items"), 2), round(fi.price.sum(), 2))
checks["valid+window revenue"] = (round(q("select sum(price) from v_sales"), 2),
                                  round(fi[(fi.is_valid_sale == 1) & (fi.in_analysis_window == 1)].price.sum(), 2))
checks["fact_reviews rows"] = (q("select count(*) from fact_reviews"), len(pd.read_csv(PROC / "fact_reviews.csv")))
checks["unknown-category products"] = (q("select count(*) from dim_products where category_en='unknown'"), int(pd.read_csv(PROC / "dim_products.csv").category_en.eq("unknown").sum()))
checks["late orders (delivered)"] = (q("select count(*) from fact_orders where is_late=1"), int((fo.is_late == 1).sum()))
ok = True
for k, (a, b) in checks.items():
    flag = "OK " if a == b else "FAIL"
    ok &= a == b
    print(f"[{flag}] {k}: sql={a} pandas={b}")
assert ok, "SQL and pandas pipelines disagree"

# 5. run documented queries
results = {}
for number, fname in enumerate(["exploratory_analysis.sql", "business_analysis.sql"], start=3):
    section(number, fname)
    text = (SQL / fname).read_text()
    for block in re.split(r"(?m)^-- @", text)[1:]:
        head, *rest = block.split("\n", 1)
        qid, level, area = [x.strip() for x in head.split("|")]
        body = rest[0]
        question = re.search(r"-- Question: (.*)", body).group(1)
        expl = re.search(r"-- Explanation: (.*)", body).group(1)
        sql = "\n".join(l for l in body.splitlines() if not l.startswith("-- Question") and not l.startswith("-- Explanation")
                        and not l.startswith("-- ####")).strip()
        df = pd.read_sql_query(sql, con)
        results[qid] = {"level": level, "area": area, "question": question, "explanation": expl,
                        "file": fname, "sql": sql, "columns": list(df.columns),
                        "rows": json.loads(df.head(30).to_json(orient="records")), "n_rows": len(df)}
        print(f"\n{qid} | {question} ({len(df)} rows)")
        print(df.to_string(index=False))
(SQL / "query_results.json").write_text(json.dumps(results, indent=1))
print("\n" + "=" * 74)
print(f"{len(results)} queries executed OK")
con.close()
