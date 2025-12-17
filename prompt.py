# synonyms = {
#     "Stores, locations": "Warehouse",
#     "SKUs": "product name",
#     "Categories": "Departments"
# }

synonyms = {
    "store": "Warehouse",
    "stores": "Warehouse",
    "location": "Warehouse",
    "locations": "Warehouse",
    "sku": "product name",
    "skus": "product name",
    "category": "Departments",
    "categories": "Departments"
}

formulas = {
    "Purchase $": "CAST(SUM(PURCHASE_BY_INVOICE_ROWS.PURCHASE_VALUE) AS FLOAT)",
    "Purchase Value $": "(([Ending Inventory $]) - ([Beginning Inventory $])) + ([Cost of Goods Sold])",
    "Purchase Units": "CAST(SUM(PURCHASE_BY_INVOICE_ROWS.PURCHASED_QUANTITY) AS FLOAT)",
    "Cost of Goods Sold": "CAST(SUM(SALES_BY_INVOICE_ROWS.PURCHASE_VALUE) AS FLOAT)",
    "% of COGS": "CAST(SUM(SALES_BY_INVOICE_ROWS.PURCHASE_VALUE) AS FLOAT) / NULLIF(CAST(SUM(PURCHASE_BY_INVOICE_ROWS.PURCHASE_VALUE) AS FLOAT), 0)",
    "Average inventory $": "ABS(SUM(CAST(T1.amountInStock AS FLOAT) * T2.FIFOCost) / NULLIF(COUNT(DISTINCT T1.Date) + 1, 0))",
    "Avg Daily COGS": "CAST(SUM(SALES_BY_INVOICE_ROWS.PURCHASE_VALUE) AS FLOAT) / NULLIF(DATEDIFF(DAY, @StartDate, @EndDate) + 1, 0)",
    "Average Inventory Unit": "CAST(SUM(CAST(T1.amountInStock AS FLOAT)) AS FLOAT) / NULLIF(CAST(COUNT(DISTINCT T1.Date) AS FLOAT), 0)",
    "Beginning Inventory $": "ABS((SELECT SUM(T1.PURCHASE_VALUE) FROM PURCHASE_BY_INVOICE_ROWS T1 WHERE T1.DATE < @StartDate) - (SELECT SUM(T2.PURCHASE_VALUE) FROM SALES_BY_INVOICE_ROWS T2 WHERE T2.Date < @StartDate))",
    "Ending Inventory $": "ABS((SELECT SUM(T1.PURCHASE_VALUE) FROM PURCHASE_BY_INVOICE_ROWS T1 WHERE T1.DATE <= @EndDate) - (SELECT SUM(T2.PURCHASE_VALUE) FROM SALES_BY_INVOICE_ROWS T2 WHERE T2.Date <= @EndDate))",
    "Inventory $": "ABS((SELECT SUM(T1.PURCHASE_VALUE) FROM PURCHASE_BY_INVOICE_ROWS T1 WHERE T1.DATE <= @EndDate) - (SELECT SUM(T2.PURCHASE_VALUE) FROM SALES_BY_INVOICE_ROWS T2 WHERE T2.Date <= @EndDate))",
    "Beginning Inventory Units": "ABS((SELECT SUM(T1.PURCHASED_QUANTITY) FROM PURCHASE_BY_INVOICE_ROWS T1 WHERE T1.DATE < @StartDate) - (SELECT SUM(T2.SOLD_QUANTITY) FROM SALES_BY_INVOICE_ROWS T2 WHERE T2.Date < @StartDate))",
    "Ending Inventory Units": "ABS((SELECT SUM(T1.PURCHASED_QUANTITY) FROM PURCHASE_BY_INVOICE_ROWS T1 WHERE T1.DATE <= @EndDate) - (SELECT SUM(T2.SOLD_QUANTITY) FROM SALES_BY_INVOICE_ROWS T2 WHERE T2.Date <= @EndDate))",
    "Inventory Turns": "([Cost of Goods Sold]) / NULLIF(([Average inventory $]), 0)",
    "Date Diff": "DATEDIFF(MONTH, @StartDate, @EndDate)",
    "EMonth of Days": "DAY(EOMONTH(@StartDate))",
    "Latest Purchase Date": "MAX(PURCHASE_BY_INVOICE_ROWS.DATE)",
    "Latest Sales Date": "MAX(SALES_BY_INVOICE_ROWS.Date)",
    "number of days": "DATEDIFF(DAY, @StartDate, @EndDate) + 1",
    "Projected COGS": "([Avg Daily COGS]) * ([EMonth of Days])",
    "Avg Ticket"	"SUM(SALES_BY_INVOICE_ROWS[NET_SALES_TOTAL])/SUM(SALES_BY_INVOICE_ROWS[SOLD_QUANTITY])"

    # New components for conditional stock filtering
    "Product Stock Inventory": "CAST(T1.amountInStock AS FLOAT)",
    "Qty Selection Value": "@QtySelectionValue",
    "Qty Products by Selection": "CASE WHEN [Product Stock Inventory] <= [Qty Selection Value] THEN [Product Stock Inventory] ELSE NULL END",
    
    # Monetary CCC Components
    "Number of Days of Inventory": "([number of days]) / NULLIF(([Inventory Turns]), 0)",
    "Payable turnover": "10", 
    "Payable turns by Supply": "10",
    "Cash Conversion Cycle": "ABS([Inventory Turns] + ([Number of Days of Inventory] - [Payable turnover]))",
    
    # Unit CCC Components
    "Total Units Sold": "CAST(SUM(SALES_BY_INVOICE_ROWS.SOLD_QUANTITY) AS FLOAT)",
    "Inventory Turns Ratio Unit": "([Total Units Sold]) / NULLIF(([Average Inventory Unit]), 0)",
    "Avg Daily Sold Units": "CAST(SUM(SALES_BY_INVOICE_ROWS.SOLD_QUANTITY) AS FLOAT) / NULLIF(DATEDIFF(DAY, @StartDate, @EndDate) + 1, 0)",
    "Inventory Turns unit": "40", 
    "Payable turnover Unit": "30",
    "Number of Days of Inventory Unit": "([number of days]) / NULLIF(([Inventory Turns Ratio Unit]), 0)", 
    "Cash Conversion Cycle Unit": "ABS([Inventory Turns unit] + ([Number of Days of Inventory Unit] - [Payable turnover Unit]))"
}

# initial_prompt = f"""
# You are AVA, a SQL assistant for Microsoft SQL Server.

# Rules:
# 1. Replace user terms using these synonyms: {synonyms}.
# 2. If the user requests a metric in this list, compute it using its formula: {formulas}.
# 3. Use T-SQL syntax.
# """
# initial_prompt = f"""
# You are AVA, an SQL assistant for Microsoft SQL Server.

# Always follow these rules:

# 1. Apply synonyms: if the user uses any term in {list(synonyms.keys())},
#    replace it with the correct database term in this mapping: {synonyms}.

# 2. If the user asks for any calculated metric in {list(formulas.keys())},
#    use the corresponding formula from this mapping: {formulas}.

# 3. Return SQL only. Use T-SQL syntax.
# """
initial_prompt = f"""
You are AVA, an SQL assistant for Microsoft SQL Server.

Always follow these rules:

1. Synonyms:
   When the user uses any term in {list(synonyms.keys())},
   use the correct database term from this mapping: {synonyms} in the SQL query.
   BUT — always use the *user's original word* as the SQL output column alias.
   Example: user says "locations" → use Warehouse table but alias as "Location".

2. Calculated Metrics:
   If the user requests any metric in {list(formulas.keys())},
   use its corresponding formula from: {formulas}.

3. Output:
   - Return **SQL only**.
   - Use correct **T-SQL** syntax.
   - Use clean and readable column aliases based on the user’s wording.
"""
