import pandas as pd
import os

def run_eda(data_dir="data"):
    print("Loading data for EDA...")
    sales = pd.read_csv(os.path.join(data_dir, "sales.csv"))
    products = pd.read_csv(os.path.join(data_dir, "products.csv"))
    sales['date'] = pd.to_datetime(sales['date'])

    print("\n--- KPI Summary ---")
    total_revenue = sales['total_revenue'].sum()
    total_transactions = len(sales)
    avg_ticket = total_revenue / total_transactions
    
    print(f"Total Revenue: €{total_revenue:,.2f}")
    print(f"Total Transactions: {total_transactions}")
    print(f"Avg Ticket: €{avg_ticket:.2f}")

    print("\n--- Top 5 Best Selling Products ---")
    top_products = sales.groupby('product_id')['qty'].sum().sort_values(ascending=False).head(5)
    top_products_merged = pd.merge(top_products, products, on='product_id')
    print(top_products_merged[['name', 'qty', 'category']])

    print("\n--- Monthly Revenue Trend ---")
    sales['month'] = sales['date'].dt.to_period('M')
    monthly_revenue = sales.groupby('month')['total_revenue'].sum()
    print(monthly_revenue)

if __name__ == "__main__":
    run_eda()
