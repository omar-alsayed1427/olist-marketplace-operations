"""Check the raw Olist joins before aggregating order items."""
import argparse
from pathlib import Path

import pandas as pd


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("raw_folder", type=Path)
    args = parser.parse_args()
    audit = Path(__file__).resolve().parent
    tables = pd.read_csv(audit / "data_inventory.csv").set_index("Table")
    joins = pd.read_csv(audit / "relationships.csv")
    rows = []
    for _, join in joins.iterrows():
        parent, child = join["Parent Table"], join["Child Table"]
        pk, fk = join["Parent Key"], join["Child Key"]
        parent_keys = pd.read_csv(args.raw_folder / tables.loc[parent, "File"], usecols=[pk])[pk]
        child_keys = pd.read_csv(args.raw_folder / tables.loc[child, "File"], usecols=[fk])[fk]
        supplied = child_keys.dropna()
        rows.append({
            "parent": parent, "child": child, "child_key": fk,
            "duplicate_parent_keys": int(parent_keys.dropna().duplicated().sum()),
            "missing_child_keys": int(child_keys.isna().sum()),
            "unmatched_nonnull_keys": int((~supplied.isin(parent_keys)).sum()),
        })
    result = pd.DataFrame(rows)
    result.to_csv(audit / "join_checks.csv", index=False)
    print(result.to_string(index=False))


if __name__ == "__main__":
    main()
