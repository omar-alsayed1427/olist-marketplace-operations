"""Measure how joining individual payment records changes apparent item sales."""
import argparse
from pathlib import Path

import pandas as pd


def compare(items, payments):
    counts = payments.groupby("order_id").size().rename("payment_rows")
    lines = items.join(counts, on="order_id", validate="many_to_one")
    # A left join retains one item row even for an order without a payment.
    copies = lines.payment_rows.fillna(0).clip(lower=1).astype(int)
    return {
        "item_rows": len(lines),
        "rows_after_left_join": int(copies.sum()),
        "item_sales": round(lines.price.sum(), 2),
        "sales_after_left_join": round((lines.price * copies).sum(), 2),
        "extra_sales": round((lines.price * (copies - 1)).sum(), 2),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("raw_folder", type=Path)
    folder = parser.parse_args().raw_folder
    items = pd.read_csv(folder / "olist_order_items_dataset.csv", usecols=["order_id", "price"])
    payments = pd.read_csv(folder / "olist_order_payments_dataset.csv", usecols=["order_id"])
    result = compare(items, payments)
    actual = items.merge(payments, how="left", on="order_id")
    assert len(actual) == result["rows_after_left_join"]
    assert round(actual.price.sum(), 2) == result["sales_after_left_join"]
    payment_counts = payments.groupby("order_id").size().rename("payment_count")
    corrected = items.join(payment_counts, on="order_id", validate="many_to_one")
    result["corrected_rows"] = len(corrected)
    result["corrected_item_sales"] = round(corrected.price.sum(), 2)
    assert result["corrected_rows"] == result["item_rows"]
    assert result["corrected_item_sales"] == result["item_sales"]
    report = pd.DataFrame([result])
    report.to_csv(Path(__file__).with_suffix(".csv"), index=False)
    print(report.to_string(index=False))
