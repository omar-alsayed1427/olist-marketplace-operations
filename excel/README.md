# Marketplace dashboard in Excel

Open [Marketplace Dashboard.xlsx](Marketplace%20Dashboard.xlsx) and select **Excel_Dashboard**. The six charts cover monthly revenue, product categories, customer states, payments, product ranking and review scores.

The calculation trail runs from **Raw_Data** and **Cleaned_Data** through **Calculations** and **PivotTables** to the dashboard. The PivotTables sheet uses formula-based summaries. The workbook includes the underlying data and opens without a database connection.

Run the [Excel builder](../python/02_build_excel.py) after the cleaning pipeline to generate a fresh copy called `excel/Data_Analysis_Project.xlsx`.
