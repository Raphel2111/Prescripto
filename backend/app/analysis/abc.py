
from backend.app.db.database import SessionLocal
# from backend.app.db.models import Sale, Product # Moved inside
from sqlalchemy import func
import pandas as pd

def perform_abc_analysis():
    from backend.app.db.models import Sale, Product
    session = SessionLocal()
    try:
        # 1. Get total revenue per product
        query = session.query(
            Sale.product_id,
            Product.name,
            func.sum(Sale.revenue).label('total_revenue')
        ).join(Product).group_by(Sale.product_id, Product.name).all()
        
        if not query:
            return []

        df = pd.DataFrame(query, columns=['product_id', 'product_name', 'total_revenue'])
        df['total_revenue'] = df['total_revenue'].astype(float)
        
        # 2. Sort by Revenue Descending
        df = df.sort_values(by='total_revenue', ascending=False)
        
        # 3. Calculate Cumulative Percentage
        total_rev = df['total_revenue'].sum()
        df['cumsum'] = df['total_revenue'].cumsum()
        df['cum_perc'] = 100 * df['cumsum'] / total_rev
        
        # 4. Assign Class
        def get_class(x):
            if x <= 80: return 'A'
            elif x <= 95: return 'B'
            else: return 'C'
            
        df['abc_class'] = df['cum_perc'].apply(get_class)
        
        return df.to_dict(orient='records')
    except Exception as e:
        print(f"ABC Error: {e}")
        return []
    finally:
        session.close()

