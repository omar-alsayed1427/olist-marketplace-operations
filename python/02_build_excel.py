"""Builds excel/Data_Analysis_Project.xlsx with live formulas.

Sheets: Raw_Data, Cleaned_Data, Calculations, PivotTables, Excel_Dashboard
Every formula is written together with its pandas-computed cached value, and the expected
values are exported to excel_expected.json so validate_excel.py can recalculate the file in
LibreOffice and compare.

NOTE: XlsxWriter cannot create native PivotTables. The 'PivotTables' sheet therefore holds
pivot-style summary tables built with SUMIFS/COUNTIFS (excel/README.md explains how to insert
native PivotTables in ~2 minutes).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import xlsxwriter
from xlsxwriter.utility import xl_col_to_name

ROOT = Path(__file__).resolve().parents[1]
RAW, PROC = ROOT / "data" / "raw", ROOT / "data" / "processed"
OUT = ROOT / "excel" / "Data_Analysis_Project.xlsx"
EXPECTED = ROOT / "excel" / "_expected_values.json"

# ------------------------------------------------------------------ data
items = pd.read_csv(RAW / "olist_order_items_dataset.csv")
orders = pd.read_csv(RAW / "olist_orders_dataset.csv")
cust = pd.read_csv(RAW / "olist_customers_dataset.csv")
prod = pd.read_csv(RAW / "olist_products_dataset.csv")
sell = pd.read_csv(RAW / "olist_sellers_dataset.csv")

raw = (items.merge(orders[["order_id", "customer_id", "order_status", "order_purchase_timestamp",
                           "order_delivered_customer_date", "order_estimated_delivery_date"]], on="order_id", how="left")
       .merge(cust[["customer_id", "customer_unique_id", "customer_city", "customer_state"]], on="customer_id", how="left")
       .merge(prod[["product_id", "product_category_name"]], on="product_id", how="left")
       .merge(sell[["seller_id", "seller_state"]], on="seller_id", how="left"))
assert len(raw) == len(items)

fi = pd.read_csv(PROC / "fact_order_items.csv", parse_dates=["purchase_date"])
clean_cols = ["order_id", "order_item_id", "product_id", "purchase_date", "purchase_month", "order_status",
              "customer_unique_id", "customer_state", "seller_state", "category_en", "price", "freight_value",
              "delivery_days", "delay_days", "is_late", "is_valid_sale", "in_analysis_window", "review_score",
              "main_payment_type"]
cd = fi[clean_cols].copy()
N = len(cd)
LAST = N + 1  # last data row (1-based)

# column letters in Cleaned_Data
col = {c: xl_col_to_name(i) for i, c in enumerate(clean_cols)}
col["Item_Total"], col["Freight_Pct"], col["In_Scope"] = "T", "U", "V"
rng = lambda name: f"Cleaned_Data!${col[name]}$2:${col[name]}${LAST}"

cd["Item_Total"] = cd.price + cd.freight_value
cd["Freight_Pct"] = np.where(cd.price > 0, cd.freight_value / cd.price, np.nan)
cd["In_Scope"] = cd.is_valid_sale * cd.in_analysis_window
S = cd[cd.In_Scope == 1]
first = S[S.order_item_id == 1]                      # one row per order in scope

expected = {}

# ------------------------------------------------------------------ workbook
wb = xlsxwriter.Workbook(OUT, {"nan_inf_to_errors": True})
BLUE, ORANGE = "#2a78d6", "#eb6834"
f_head = wb.add_format({"bold": True, "bg_color": BLUE, "font_color": "white", "border": 1, "text_wrap": True, "valign": "vcenter"})
f_title = wb.add_format({"bold": True, "font_size": 16, "font_color": "#0b0b0b"})
f_sub = wb.add_format({"italic": True, "font_color": "#52514e"})
f_money = wb.add_format({"num_format": "#,##0.00"})
f_int = wb.add_format({"num_format": "#,##0"})
f_pct = wb.add_format({"num_format": "0.0%"})
f_date = wb.add_format({"num_format": "yyyy-mm-dd"})
f_dec = wb.add_format({"num_format": "0.00"})
f_wrap = wb.add_format({"text_wrap": True, "valign": "top"})
f_bold = wb.add_format({"bold": True})
f_kpi_lbl = wb.add_format({"bold": True, "font_color": "#52514e", "align": "center", "bg_color": "#f1f0ed", "top": 1, "left": 1, "right": 1})
f_kpi_money = wb.add_format({"bold": True, "font_size": 18, "align": "center", "bg_color": "#f1f0ed", "num_format": "R$ #,##0", "bottom": 1, "left": 1, "right": 1})
f_kpi_int = wb.add_format({"bold": True, "font_size": 18, "align": "center", "bg_color": "#f1f0ed", "num_format": "#,##0", "bottom": 1, "left": 1, "right": 1})
f_kpi_pct = wb.add_format({"bold": True, "font_size": 18, "align": "center", "bg_color": "#f1f0ed", "num_format": "0.0%", "bottom": 1, "left": 1, "right": 1})
f_kpi_dec = wb.add_format({"bold": True, "font_size": 18, "align": "center", "bg_color": "#f1f0ed", "num_format": "0.00", "bottom": 1, "left": 1, "right": 1})
f_red = wb.add_format({"font_color": "#c0392b", "bold": True})


def colvals(series):
    return series.astype(object).where(series.notna(), None).tolist()


# ================================================================== Raw_Data
ws = wb.add_worksheet("Raw_Data")
for j, c in enumerate(raw.columns):
    ws.write(0, j, c, f_head)
    ws.write_column(1, j, colvals(raw[c]))
ws.freeze_panes(1, 0); ws.autofilter(0, 0, len(raw), len(raw.columns) - 1)
ws.set_column(0, len(raw.columns) - 1, 18)
ws.set_row(0, 30)

# ================================================================== Cleaned_Data
ws = wb.add_worksheet("Cleaned_Data")
heads = clean_cols + ["Item_Total", "Freight_Pct", "In_Scope"]
for j, c in enumerate(heads):
    ws.write(0, j, c, f_head)
for j, c in enumerate(clean_cols):
    if c == "purchase_date":
        ws.write_column(1, j, [d.to_pydatetime() for d in cd[c]], f_date)
    else:
        ws.write_column(1, j, colvals(cd[c]))
price, fr, vs, iw = cd.price.values, cd.freight_value.values, cd.is_valid_sale.values, cd.in_analysis_window.values
for i in range(N):
    r = i + 2
    ws.write_formula(i + 1, 19, f"=K{r}+L{r}", f_money, float(price[i] + fr[i]))
    ws.write_formula(i + 1, 20, f'=IF(K{r}>0,L{r}/K{r},"")', f_pct, float(fr[i] / price[i]) if price[i] > 0 else "")
    ws.write_formula(i + 1, 21, f"=P{r}*Q{r}", None, int(vs[i] * iw[i]))
ws.freeze_panes(1, 0); ws.autofilter(0, 0, N, len(heads) - 1)
ws.set_column(0, 2, 16); ws.set_column(3, 21, 14); ws.set_row(0, 30)
# conditional formatting
ws.conditional_format(f"K2:K{LAST}", {"type": "data_bar", "bar_color": "#9cc2f0", "bar_solid": True})
ws.conditional_format(f"U2:U{LAST}", {"type": "3_color_scale", "min_color": "#ffffff", "mid_color": "#ffe9a8", "max_color": "#eb6834",
                                      "min_type": "num", "min_value": 0, "mid_type": "num", "mid_value": 0.25, "max_type": "num", "max_value": 1})
ws.conditional_format(f"O2:O{LAST}", {"type": "cell", "criteria": "==", "value": 1, "format": f_red})
ws.conditional_format(f"R2:R{LAST}", {"type": "cell", "criteria": "<=", "value": 2, "format": f_red})

# ================================================================== Calculations
wc = wb.add_worksheet("Calculations")
wc.write("A1", "KPI calculations (live formulas on Cleaned_Data)", f_title)
wc.write("A2", "Scope: valid orders (not canceled/unavailable), purchases Jan-2017 to Aug-2018 (Cleaned_Data[In_Scope] = 1). Revenue = item price excluding freight. Orders = rows with order_item_id = 1.", f_sub)
for j, h in enumerate(["KPI", "Value", "Formula", "Purpose", "Input columns"]):
    wc.write(3, j, h, f_head)

K, L, B, V, O, R_, E, J, H, S_, C = (rng(x) for x in ["price", "freight_value", "order_item_id", "In_Scope", "is_late", "review_score",
                                                    "purchase_month", "category_en", "customer_state", "main_payment_type", "product_id"])
rev_tot = float(S.price.sum()); frt_tot = float(S.freight_value.sum())
n_orders = int(len(first)); n_items = int(len(S))
late_den = int(first.is_late.notna().sum()); late_num = int((first.is_late == 1).sum())
kpis = [
    ("Total Revenue (R$)", f"=SUMIFS({K},{V},1)", rev_tot, f_money, "SUMIFS(price, In_Scope, 1)", "Product revenue in scope", "price, In_Scope"),
    ("Total Freight (R$)", f"=SUMIFS({L},{V},1)", frt_tot, f_money, "SUMIFS(freight_value, In_Scope, 1)", "Shipping charged to customers", "freight_value, In_Scope"),
    ("Items Sold", f"=COUNTIFS({V},1)", n_items, f_int, "COUNTIFS(In_Scope, 1)", "Volume of items", "In_Scope"),
    ("Total Orders", f"=COUNTIFS({V},1,{B},1)", n_orders, f_int, "COUNTIFS(In_Scope, 1, order_item_id, 1)", "Every order has an item #1, so counting item #1 counts orders", "In_Scope, order_item_id"),
    ("Average Order Value (R$)", "=B5/B8", rev_tot / n_orders, f_money, "Revenue / Orders", "Typical basket size", "Total Revenue, Total Orders"),
    ("Freight as % of Revenue", "=B6/B5", frt_tot / rev_tot, f_pct, "Freight / Revenue", "Revenue-quality proxy (no cost data available)", "Total Freight, Total Revenue"),
    ("Late Delivery Rate (orders)", f'=COUNTIFS({V},1,{B},1,{O},1)/COUNTIFS({V},1,{B},1,{O},">=0")', late_num / late_den, f_pct,
     "Late orders / orders with a delivery date", "Operational performance", "In_Scope, order_item_id, is_late"),
    ("Average Review Score (orders)", f"=AVERAGEIFS({R_},{V},1,{B},1)", float(first.review_score.mean()), f_dec,
     "AVERAGEIFS(review_score, In_Scope, 1, order_item_id, 1)", "Customer satisfaction", "review_score, In_Scope, order_item_id"),
]
for i, (name, fml, val, fmt, ftxt, purpose, inputs) in enumerate(kpis):
    r = 4 + i
    wc.write(r, 0, name, f_bold)
    wc.write_formula(r, 1, fml, fmt, val)
    wc.write(r, 2, ftxt, f_wrap); wc.write(r, 3, purpose, f_wrap); wc.write(r, 4, inputs, f_wrap)
    expected[f"Calculations!B{r+1}"] = val
wc.set_column("A:A", 32); wc.set_column("B:B", 18); wc.set_column("C:C", 46); wc.set_column("D:D", 46); wc.set_column("E:E", 36)
wc.write("A14", "Calculated columns on Cleaned_Data", f_bold)
for j, h in enumerate(["Column", "Formula", "Purpose"]):
    wc.write(14, j, h, f_head)
for i, row in enumerate([("Item_Total (T)", "=K2+L2", "Item value including freight"),
                         ("Freight_Pct (U)", '=IF(K2>0,L2/K2,"")', "Freight burden per item (colour scale: orange = heavy)"),
                         ("In_Scope (V)", "=P2*Q2", "1 = valid sale inside the analysis window (is_valid_sale x in_analysis_window)")]):
    for j, v in enumerate(row):
        wc.write(15 + i, j, v, f_wrap)

# ================================================================== PivotTables
wp = wb.add_worksheet("PivotTables")
wp.write("A1", "Pivot-style summary tables (SUMIFS / COUNTIFS formulas)", f_title)
wp.write("A2", "Native PivotTables cannot be generated by the library used; these tables return the same results and update live. See excel/README.md to add native PivotTables.", f_sub)

# ---- T1 monthly
months = sorted(S.purchase_month.unique())
wp.write("A4", "1. Monthly revenue and orders", f_bold)
for j, h in enumerate(["Month", "Revenue (R$)", "Orders", "AOV (R$)", "MoM growth"]):
    wp.write(4, j, h, f_head)
rev_m = S.groupby("purchase_month").price.sum(); ord_m = first.groupby("purchase_month").size()
for i, m in enumerate(months):
    r = 5 + i; xr = r + 1
    wp.write(r, 0, m)
    wp.write_formula(r, 1, f"=SUMIFS({K},{E},A{xr},{V},1)", f_money, float(rev_m[m]))
    wp.write_formula(r, 2, f"=COUNTIFS({E},A{xr},{V},1,{B},1)", f_int, int(ord_m[m]))
    wp.write_formula(r, 3, f"=B{xr}/C{xr}", f_money, float(rev_m[m] / ord_m[m]))
    expected[f"PivotTables!B{xr}"] = float(rev_m[m]); expected[f"PivotTables!C{xr}"] = int(ord_m[m])
    if i:
        wp.write_formula(r, 4, f"=B{xr}/B{xr-1}-1", f_pct, float(rev_m[m] / rev_m[months[i-1]] - 1))
        expected[f"PivotTables!E{xr}"] = float(rev_m[m] / rev_m[months[i-1]] - 1)
M0, M1 = 6, 5 + len(months)          # 1-based first/last data rows of T1
wp.conditional_format(f"E7:E{M1}", {"type": "cell", "criteria": "<", "value": 0, "format": f_red})

# ---- T2 categories (top 10 by revenue)
catr = S.groupby("category_en").agg(rev=("price", "sum"), n=("price", "size"), fr=("freight_value", "sum")).sort_values("rev", ascending=False).head(10)
c0 = 5 + len(months) + 3        # 0-based header row
wp.write(c0 - 1, 0, "2. Top 10 categories by revenue (with freight burden)", f_bold)
for j, h in enumerate(["Category", "Revenue (R$)", "Items", "Freight (R$)", "Freight % of price", "Avg price (R$)"]):
    wp.write(c0, j, h, f_head)
for i, (cname, rr) in enumerate(catr.iterrows()):
    r = c0 + 1 + i; xr = r + 1
    wp.write(r, 0, cname)
    wp.write_formula(r, 1, f"=SUMIFS({K},{J},A{xr},{V},1)", f_money, float(rr.rev))
    wp.write_formula(r, 2, f"=COUNTIFS({J},A{xr},{V},1)", f_int, int(rr.n))
    wp.write_formula(r, 3, f"=SUMIFS({L},{J},A{xr},{V},1)", f_money, float(rr.fr))
    wp.write_formula(r, 4, f"=D{xr}/B{xr}", f_pct, float(rr.fr / rr.rev))
    wp.write_formula(r, 5, f"=B{xr}/C{xr}", f_money, float(rr.rev / rr.n))
    expected[f"PivotTables!B{xr}"] = float(rr.rev); expected[f"PivotTables!C{xr}"] = int(rr.n); expected[f"PivotTables!E{xr}"] = float(rr.fr / rr.rev)
T2 = (c0 + 2, c0 + 11)   # 1-based first/last data rows

# ---- T3 states (top 10)
sr = S.groupby("customer_state").price.sum().sort_values(ascending=False).head(10)
so = first.groupby("customer_state").size()
s0 = c0 + 14
wp.write(s0 - 1, 0, "3. Top 10 customer states by revenue", f_bold)
for j, h in enumerate(["State", "Revenue (R$)", "Orders", "Share of revenue"]):
    wp.write(s0, j, h, f_head)
for i, (st, v) in enumerate(sr.items()):
    r = s0 + 1 + i; xr = r + 1
    wp.write(r, 0, st)
    wp.write_formula(r, 1, f"=SUMIFS({K},{H},A{xr},{V},1)", f_money, float(v))
    wp.write_formula(r, 2, f"=COUNTIFS({H},A{xr},{V},1,{B},1)", f_int, int(so[st]))
    wp.write_formula(r, 3, f"=B{xr}/Calculations!$B$5", f_pct, float(v / rev_tot))
    expected[f"PivotTables!B{xr}"] = float(v); expected[f"PivotTables!C{xr}"] = int(so[st]); expected[f"PivotTables!D{xr}"] = float(v / rev_tot)
T3 = (s0 + 2, s0 + 11)

# ---- T4 payment types
pt = first.groupby("main_payment_type").size().sort_values(ascending=False)
p0 = s0 + 14
wp.write(p0 - 1, 0, "4. Main payment method (share of orders)", f_bold)
for j, h in enumerate(["Payment type", "Orders", "Share of orders"]):
    wp.write(p0, j, h, f_head)
pt_total = int(pt.sum())
for i, (ptype, n) in enumerate(pt.items()):
    r = p0 + 1 + i; xr = r + 1
    wp.write(r, 0, ptype)
    wp.write_formula(r, 1, f"=COUNTIFS({S_},A{xr},{V},1,{B},1)", f_int, int(n))
    wp.write_formula(r, 2, f"=B{xr}/SUM($B${p0+2}:$B${p0+1+len(pt)})", f_pct, float(n / pt_total))
    expected[f"PivotTables!B{xr}"] = int(n); expected[f"PivotTables!C{xr}"] = float(n / pt_total)
T4 = (p0 + 2, p0 + 1 + len(pt))

# ---- T5 top 10 products
pr = S.groupby("product_id").agg(rev=("price", "sum"), n=("price", "size"), category=("category_en", "first")).sort_values("rev", ascending=False).head(10)
q0 = p0 + len(pt) + 4
wp.write(q0 - 1, 0, "5. Top 10 products by revenue", f_bold)
for j, h in enumerate(["Product ID", "Category", "Revenue (R$)", "Items"]):
    wp.write(q0, j, h, f_head)
for i, (pid, rr) in enumerate(pr.iterrows()):
    r = q0 + 1 + i; xr = r + 1
    wp.write(r, 0, pid); wp.write(r, 1, rr.category)
    wp.write_formula(r, 2, f"=SUMIFS({K},{C},A{xr},{V},1)", f_money, float(rr.rev))
    wp.write_formula(r, 3, f"=COUNTIFS({C},A{xr},{V},1)", f_int, int(rr.n))
    expected[f"PivotTables!C{xr}"] = float(rr.rev); expected[f"PivotTables!D{xr}"] = int(rr.n)
T5 = (q0 + 2, q0 + 11)

# ---- T6 review score distribution
rv = first.groupby("review_score").size().sort_index(ascending=False)
v0 = q0 + 14
wp.write(v0 - 1, 0, "6. Review score distribution (orders)", f_bold)
for j, h in enumerate(["Review score", "Orders", "Share of orders"]):
    wp.write(v0, j, h, f_head)
rv_total = int(rv.sum())
for i, (sc, n) in enumerate(rv.items()):
    r = v0 + 1 + i; xr = r + 1
    wp.write(r, 0, int(sc))
    wp.write_formula(r, 1, f"=COUNTIFS({R_},A{xr},{V},1,{B},1)", f_int, int(n))
    wp.write_formula(r, 2, f"=B{xr}/SUM($B${v0+2}:$B${v0+6})", f_pct, float(n / rv_total))
    expected[f"PivotTables!B{xr}"] = int(n); expected[f"PivotTables!C{xr}"] = float(n / rv_total)
T6 = (v0 + 2, v0 + 6)
wp.set_column("A:A", 34); wp.set_column("B:F", 17)

# ================================================================== Excel_Dashboard
wd = wb.add_worksheet("Excel_Dashboard")
wd.hide_gridlines(2)
wd.write("B1", "Olist E-Commerce - Executive Dashboard", f_title)
wd.write("B2", "Valid orders, Jan-2017 to Aug-2018. Revenue = item value excl. freight. Currency assumed BRL. All tiles and charts are linked to formulas.", f_sub)
tiles = [("Total Revenue", "B5", f_kpi_money), ("Total Orders", "B8", f_kpi_int), ("Avg Order Value", "B9", f_kpi_money),
         ("Freight % of Revenue", "B10", f_kpi_pct), ("Late Delivery Rate", "B11", f_kpi_pct), ("Avg Review Score", "B12", f_kpi_dec)]
vals = {"B5": rev_tot, "B8": n_orders, "B9": rev_tot / n_orders, "B10": frt_tot / rev_tot, "B11": late_num / late_den, "B12": float(first.review_score.mean())}
for i, (lbl, ref, fmt) in enumerate(tiles):
    c0_ = 1 + i * 3
    wd.merge_range(3, c0_, 3, c0_ + 1, lbl, f_kpi_lbl)
    wd.merge_range(4, c0_, 4, c0_ + 1, "", fmt)
    wd.write_formula(4, c0_, f"=Calculations!{ref}", fmt, vals[ref])
    expected[f"Excel_Dashboard!{xl_col_to_name(c0_)}5"] = vals[ref]
wd.set_row(4, 34); wd.set_column("A:A", 2); wd.set_column("B:S", 11)


def style(ch, title, xt, yt, legend=False):
    ch.set_title({"name": title, "name_font": {"size": 12, "bold": True}})
    ch.set_x_axis({"name": xt, "num_font": {"size": 9}, "major_gridlines": {"visible": False}})
    ch.set_y_axis({"name": yt, "num_font": {"size": 9}, "major_gridlines": {"visible": True, "line": {"color": "#e5e4e0"}}})
    ch.set_legend({"none": True} if not legend else {"position": "bottom"})
    ch.set_size({"width": 560, "height": 300})


# chart 1: monthly revenue (line)
c1 = wb.add_chart({"type": "line"})
c1.add_series({"name": "Revenue", "categories": f"=PivotTables!$A${M0}:$A${M1}", "values": f"=PivotTables!$B${M0}:$B${M1}",
               "line": {"color": BLUE, "width": 2.25}, "marker": {"type": "circle", "size": 5, "fill": {"color": BLUE}, "border": {"color": BLUE}}})
style(c1, "Monthly revenue (R$)", "Purchase month", "Revenue (R$)"); c1.set_x_axis({"name": "Purchase month", "num_font": {"rotation": -45, "size": 8}})
c1.set_y_axis({"name": "Revenue (R$)", "num_format": "#,##0", "major_gridlines": {"visible": True, "line": {"color": "#e5e4e0"}}})
wd.insert_chart("B7", c1)
# chart 2: top categories (bar)
c2 = wb.add_chart({"type": "bar"})
c2.add_series({"name": "Revenue", "categories": f"=PivotTables!$A${T2[0]}:$A${T2[1]}", "values": f"=PivotTables!$B${T2[0]}:$B${T2[1]}", "fill": {"color": BLUE}, "gap": 60})
style(c2, "Top 10 categories by revenue", "Revenue (R$)", "Category"); c2.set_y_axis({"reverse": True, "name": "Category", "num_font": {"size": 9}})
c2.set_x_axis({"name": "Revenue (R$)", "num_format": "#,##0", "major_gridlines": {"visible": True, "line": {"color": "#e5e4e0"}}})
wd.insert_chart("K7", c2)
# chart 3: states
c3 = wb.add_chart({"type": "column"})
c3.add_series({"name": "Revenue", "categories": f"=PivotTables!$A${T3[0]}:$A${T3[1]}", "values": f"=PivotTables!$B${T3[0]}:$B${T3[1]}", "fill": {"color": BLUE}, "gap": 60,
               "data_labels": {"value": False}})
style(c3, "Regional performance: top 10 states", "Customer state", "Revenue (R$)"); c3.set_y_axis({"name": "Revenue (R$)", "num_format": "#,##0", "major_gridlines": {"visible": True, "line": {"color": "#e5e4e0"}}})
wd.insert_chart("B23", c3)
# chart 4: freight % by category (profitability proxy)
c4 = wb.add_chart({"type": "bar"})
c4.add_series({"name": "Freight % of price", "categories": f"=PivotTables!$A${T2[0]}:$A${T2[1]}", "values": f"=PivotTables!$E${T2[0]}:$E${T2[1]}", "fill": {"color": ORANGE}, "gap": 60})
style(c4, "Revenue quality: freight as % of price (top-10 categories)", "Freight % of price", "Category"); c4.set_y_axis({"reverse": True, "name": "Category", "num_font": {"size": 9}})
c4.set_x_axis({"name": "Freight % of price", "num_format": "0%", "major_gridlines": {"visible": True, "line": {"color": "#e5e4e0"}}})
wd.insert_chart("K23", c4)
# chart 5: top products
c5 = wb.add_chart({"type": "column"})
c5.add_series({"name": "Revenue", "categories": f"=PivotTables!$A${T5[0]}:$A${T5[1]}", "values": f"=PivotTables!$C${T5[0]}:$C${T5[1]}", "fill": {"color": BLUE}, "gap": 60})
style(c5, "Top 10 products by revenue", "Product ID", "Revenue (R$)"); c5.set_x_axis({"name": "Product ID", "num_font": {"rotation": -60, "size": 7}})
c5.set_y_axis({"name": "Revenue (R$)", "num_format": "#,##0", "major_gridlines": {"visible": True, "line": {"color": "#e5e4e0"}}})
wd.insert_chart("B39", c5)
# chart 6: review scores
c6 = wb.add_chart({"type": "column"})
c6.add_series({"name": "Share of orders", "categories": f"=PivotTables!$A${T6[0]}:$A${T6[1]}", "values": f"=PivotTables!$C${T6[0]}:$C${T6[1]}", "fill": {"color": BLUE}, "gap": 60})
style(c6, "Customer satisfaction: review score distribution", "Review score (5 = best)", "Share of orders"); c6.set_y_axis({"name": "Share of orders", "num_format": "0%", "major_gridlines": {"visible": True, "line": {"color": "#e5e4e0"}}})
wd.insert_chart("K39", c6)

wb.close()
EXPECTED.write_text(json.dumps(expected, indent=1))
print(f"workbook written: {OUT} ({OUT.stat().st_size/1e6:.1f} MB); {len(expected)} formula cells have expected values")
