# Complete QUESTION_TEMPLATES with date range support
# All templates use start_date and end_date parameters for flexible date range selection
# Templates organized by category: Merchandise and Operations

QUESTION_TEMPLATES = {
    "merchandise": [
        # Velocity & Performance (6 templates)
        {
            "id": "top_velocity_skus",
            "label": "Top Velocity SKUs",
            "description": "Find best-selling items by warehouse and date range",
            "template": "What are the top {limit} velocity SKUs in warehouse {warehouse} from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "limit": {"type": "number", "default": 10, "label": "Number of items"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        {
            "id": "category_sales",
            "label": "Category Sales Performance",
            "description": "Analyze sales performance by product category",
            "template": "Which products in {category} sold the most units from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "category": {"type": "category", "label": "Product Category"},
            }
        },
        {
            "id": "top_receipt_items",
            "label": "Top Items by Last Receipt",
            "description": "Items with recent receipts that sell well",
            "template": "Based on the last receipt date, what {limit} items sell the most?",
            "params": {
                "limit": {"type": "number", "default": 10, "label": "Number of items"},
            }
        },
        {
            "id": "non_beverage_sales",
            "label": "Top Non-Beverage Item",
            "description": "Best performing non-beverage products",
            "template": "Which non-beverage item generated the highest unit sales from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
            }
        },
        {
            "id": "brand_performance",
            "label": "Brand Performance",
            "description": "Analyze specific brand sales",
            "template": "What are the total sales for {brand} from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "brand": {"type": "brand", "label": "Brand"},
            }
        },
        {
            "id": "seasonal_trends",
            "label": "Seasonal Trends",
            "description": "Compare seasonal product performance",
            "template": "What are the top selling categories from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
            }
        },
        
        # Write-offs & Eliminations (5 templates)
        {
            "id": "write_offs",
            "label": "Product Write-offs",
            "description": "Track merchandise written off by warehouse",
            "template": "What merchandise has warehouse {warehouse} written off the most from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        {
            "id": "monthly_writeoffs",
            "label": "Monthly Write-offs Summary",
            "description": "Summary of warehouse write-offs",
            "template": "What has warehouse {warehouse} written off from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        {
            "id": "top_writeoff_skus",
            "label": "Top Write-off SKUs",
            "description": "Items with highest write-offs",
            "template": "What are the top {limit} SKUs that have been written off from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "limit": {"type": "number", "default": 5, "label": "Number of items"},
            }
        },
        {
            "id": "elimination_candidates",
            "label": "Elimination Candidates",
            "description": "Products with low sales to consider removing",
            "template": "Based on sales from {start_date} to {end_date}, what are the top {limit} items to eliminate from warehouse {warehouse}?",
            "params": {
                "limit": {"type": "number", "default": 10, "label": "Number of items"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
            }
        },
        {
            "id": "waste_analysis",
            "label": "Waste Analysis",
            "description": "Analyze product waste patterns",
            "template": "What products have the highest waste rate from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
            }
        },
        
        # Slow Moving & Stock Issues (6 templates)
        {
            "id": "slow_moving",
            "label": "Slow Moving Items",
            "description": "Identify slow-selling products",
            "template": "What are the top {limit} slowest-moving items in {category} from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "limit": {"type": "number", "default": 5, "label": "Number of items"},
                "category": {"type": "category", "label": "Category"},
            }
        },
        {
            "id": "out_of_stock",
            "label": "Out of Stock Velocity Items",
            "description": "Top sellers currently out of stock",
            "template": "What are the top velocity SKUs that warehouse {warehouse} is currently out of stock on?",
            "params": {
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        {
            "id": "negative_onhand",
            "label": "Negative On-Hand Status",
            "description": "Items with negative inventory",
            "template": "What items does warehouse {warehouse} currently show a negative on-hand status?",
            "params": {
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        {
            "id": "not_reordered",
            "label": "Items Not Reordered",
            "description": "Stocked items without recent orders",
            "template": "What items have not been reordered since {last_order_date} that warehouse {warehouse} still has in stock?",
            "params": {
                "last_order_date": {"type": "date", "label": "Date"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        {
            "id": "overstock_items",
            "label": "Overstock Items",
            "description": "Items with excess inventory",
            "template": "What items are overstocked in warehouse {warehouse} as of {check_date}?",
            "params": {
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
                "check_date": {"type": "date", "label": "Check Date"},
            }
        },
        {
            "id": "stock_discrepancies",
            "label": "Stock Discrepancies",
            "description": "Items with inventory discrepancies",
            "template": "What items have stock discrepancies in warehouse {warehouse} from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        
        # Comparisons & Analysis (4 templates)
        {
            "id": "compare_sales",
            "label": "Compare Period Sales",
            "description": "Compare sales across two periods",
            "template": "Compare total units sold of {category} from {period1_start} to {period1_end} vs {period2_start} to {period2_end}",
            "params": {
                "period1_start": {"type": "date", "label": "Period 1 Start"},
                "period1_end": {"type": "date", "label": "Period 1 End"},
                "period2_start": {"type": "date", "label": "Period 2 Start"},
                "period2_end": {"type": "date", "label": "Period 2 End"},
                "category": {"type": "category", "label": "Category"},
            }
        },
        {
            "id": "category_sales_percentage",
            "label": "Category Sales Percentage",
            "description": "Percentage of total sales by category",
            "template": "What percentage of total sales came from {category} from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "category": {"type": "category", "label": "Category"},
            }
        },
        {
            "id": "cross_store_comparison",
            "label": "Cross-Store Performance",
            "description": "Compare warehouse performance",
            "template": "What top {limit} SKUs are other stores selling better than warehouse {warehouse} from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "limit": {"type": "number", "default": 10, "label": "Number of items"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        {
            "id": "warehouse_comparison",
            "label": "Warehouse Sales Comparison",
            "description": "Compare sales across warehouses",
            "template": "Which warehouse has the highest total sales from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
            }
        },
        
        # Basket & Assortment Analysis (3 templates)
        {
            "id": "items_sold_together",
            "label": "Basket Analysis",
            "description": "Items frequently sold together",
            "template": "What items are sold together the most in warehouse {warehouse} from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        {
            "id": "avg_basket_with_item",
            "label": "Average Basket Size with Item",
            "description": "Average transaction size including specific item",
            "template": "What's the average basket size when a customer buys {product} at warehouse {warehouse} from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "product": {"type": "text", "default": "a bottle of water", "label": "Product"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        {
            "id": "assortment_optimization",
            "label": "Assortment Optimization",
            "description": "Optimize product assortment",
            "template": "What is the optimal assortment for warehouse {warehouse} based on sales from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        
        # Inventory Management (3 templates)
        {
            "id": "inventory_registrations",
            "label": "Inventory Registrations",
            "description": "Track inventory registration activity",
            "template": "What are the inventory registrations for warehouse {warehouse} from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        {
            "id": "optimum_days_supply",
            "label": "Optimum Days of Supply",
            "description": "Calculate optimal inventory levels",
            "template": "What is the optimum days of supply for top sellers in warehouse {warehouse}?",
            "params": {
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        {
            "id": "last_order_date",
            "label": "Last Order Date by Brand",
            "description": "Track last order received by brand",
            "template": "When was the last date warehouse {warehouse} received a {brand} order?",
            "params": {
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
                "brand": {"type": "brand", "label": "Brand"},
            }
        }
    ],
    
    "operations": [
        # Cashier & Employee Performance (2 templates)
        {
            "id": "cashier_performance",
            "label": "Cashier Sales Performance",
            "description": "Track cashier sales metrics",
            "template": "Which cashier had the highest total sales from {start_date} to {end_date} at warehouse {warehouse}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        {
            "id": "cashier_transactions",
            "label": "Cashier Transaction Count",
            "description": "Number of transactions per cashier",
            "template": "Which cashier has the highest number of transactions during their shifts at warehouse {warehouse} from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        
        # Transaction Analysis (5 templates)
        {
            "id": "avg_transactions",
            "label": "Average Transactions",
            "description": "Average daily transaction count",
            "template": "What is the average number of transactions warehouse {warehouse} completes from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        {
            "id": "highest_transaction_days",
            "label": "Highest Transaction Days",
            "description": "Days with most transactions",
            "template": "What days have the highest transactions at warehouse {warehouse} from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        {
            "id": "unique_skus_sold",
            "label": "Unique SKUs Sold",
            "description": "Count of unique products sold",
            "template": "How many unique SKUs were sold at warehouse {warehouse} from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        {
            "id": "transaction_trends",
            "label": "Transaction Trends",
            "description": "Analyze transaction patterns over time",
            "template": "What are the transaction trends at warehouse {warehouse} from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        {
            "id": "dowtime_analysis",
            "label": "Downtime Analysis",
            "description": "Track system/register downtime",
            "template": "What is the downtime impact at warehouse {warehouse} from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        
        # Peak Hours & Scheduling (2 templates)
        {
            "id": "busiest_hours",
            "label": "Peak Hours Analysis",
            "description": "Identify busiest times of day",
            "template": "What are the busiest hours of the day for warehouse {warehouse} from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        {
            "id": "double_coverage_schedule",
            "label": "Double Coverage Scheduling",
            "description": "Determine optimal staffing times",
            "template": "Based on transactions from {start_date} to {end_date}, when should warehouse {warehouse} schedule double coverage?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        
        # Shift Performance (1 template)
        {
            "id": "shift_revenue",
            "label": "Shift Performance",
            "description": "Compare revenue by shift",
            "template": "Which shift (morning, mid, evening) generates the most revenue at warehouse {warehouse} from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        
        # Sales & Revenue Metrics (5 templates)
        {
            "id": "avg_sale_per_transaction",
            "label": "Average Sale per Transaction",
            "description": "Calculate average ticket size",
            "template": "What was the average sale per transaction for warehouse {warehouse} from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        {
            "id": "sales_comps",
            "label": "Sales Comparison",
            "description": "Year-over-year or period sales comparison",
            "template": "What were the total sales from {start_date} to {end_date} in warehouse {warehouse}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        {
            "id": "comp_target",
            "label": "Comp Target Calculation",
            "description": "Calculate growth targets",
            "template": "To comp {percentage}% growth, what would the sale target be from {start_date} to {end_date} at warehouse {warehouse}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "percentage": {"type": "number", "default": 10, "label": "Comp Percentage"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        {
            "id": "avg_ticket_comparison",
            "label": "Average Ticket Comparison",
            "description": "Compare ticket sizes across periods",
            "template": "How does the average ticket at warehouse {warehouse} from {current_start} to {current_end} compare to {prior_start} to {prior_end}?",
            "params": {
                "current_start": {"type": "date", "label": "Current Period Start"},
                "current_end": {"type": "date", "label": "Current Period End"},
                "prior_start": {"type": "date", "label": "Prior Period Start"},
                "prior_end": {"type": "date", "label": "Prior Period End"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        {
            "id": "revenue_by_category",
            "label": "Revenue by Category",
            "description": "Sales by product category",
            "template": "What is the revenue breakdown by category at warehouse {warehouse} from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        
        # Labor Efficiency (1 template)
        {
            "id": "sales_per_labor_hour",
            "label": "Sales per Labor Hour",
            "description": "Measure labor productivity",
            "template": "Which location had the highest sales per labor hour from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
            }
        },
        
        # Loyalty Program (3 templates)
        {
            "id": "loyalty_signups",
            "label": "Loyalty Customer Signups",
            "description": "Track new loyalty program members",
            "template": "How many new loyalty customers did warehouse {warehouse} sign up from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        {
            "id": "loyalty_purchase_percentage",
            "label": "Loyalty Purchase Percentage",
            "description": "Percentage of loyalty customers purchasing",
            "template": "What is the percentage of loyalty customers purchasing from {start_date} to {end_date} at warehouse {warehouse}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        {
            "id": "loyalty_comparison",
            "label": "Cross-Store Loyalty Comparison",
            "description": "Compare loyalty program performance",
            "template": "How does warehouse {warehouse} compare to other stores in loyalty purchases from {start_date} to {end_date}?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        
        # Inventory Operations (2 templates)
        {
            "id": "cycle_count_categories",
            "label": "Categories Not Cycle Counted",
            "description": "Track cycle counting progress",
            "template": "What categories has warehouse {warehouse} not cycle counted since {last_count_date}?",
            "params": {
                "last_count_date": {"type": "date", "label": "Last Count Date"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        },
        {
            "id": "fresh_food_optimization",
            "label": "Fresh Food Cooler Optimization",
            "description": "Optimize fresh food inventory",
            "template": "Based on write-offs from {start_date} to {end_date}, how many fresh food items should warehouse {warehouse} keep in the cooler?",
            "params": {
                "start_date": {"type": "date", "label": "Start Date"},
                "end_date": {"type": "date", "label": "End Date"},
                "warehouse": {"type": "warehouse", "label": "Warehouse"},
            }
        }
    ]
}