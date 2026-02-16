from sqlalchemy.orm import Session
from sqlalchemy import func
# from backend.app.db.models import Sale # Moved inside
import pandas as pd
from datetime import datetime


def get_customer_segments():
    """
    Performs RFM Analysis on Sales Data.
    Returns a list of segments and their counts/stats.
    """
    from backend.app.db.database import SessionLocal
    from backend.app.db.models import Sale
    session = SessionLocal()
    
    try:
        # Fetch agg data by customer
        # Note: In a real large DB, we'd do this via SQL Group By
        # For demo with pandas (easier logic):
        query = session.query(Sale.customer_id, Sale.date, Sale.revenue).filter(Sale.customer_id.isnot(None)).statement
        df = pd.read_sql(query, session.bind)
        
        if df.empty:
            return {"segments": [], "total_customers": 0}
            
        df['date'] = pd.to_datetime(df['date'])
        now = datetime.utcnow()
        
        # RFM Calculation
        rfm = df.groupby('customer_id').agg({
            'date': lambda x: (now - x.max()).days, # Recency
            'customer_id': 'count',                 # Frequency
            'revenue': 'sum'                        # Monetary
        }).rename(columns={'date': 'recency', 'customer_id': 'frequency', 'revenue': 'monetary'})
        
        # Segmentation Logic
        def segment_customer(row):
            if row['frequency'] > 10 and row['monetary'] > 1000:
                return 'VIP'
            elif row['recency'] > 90 and row['monetary'] > 500:
                return 'At-Risk'
            elif row['frequency'] == 1:
                return 'New'
            else:
                return 'Loyal'
                
        rfm['segment'] = rfm.apply(segment_customer, axis=1)
        
        # Segment descriptions mapping
        descriptions = {
            'VIP': 'High frequency and high monetary value. Your best customers.',
            'At-Risk': 'Former good customers who haven\'t purchased in over 90 days.',
            'New': 'Customers who have only made one purchase recently.',
            'Loyal': 'Regular customers with consistent purchase history.'
        }
        
        # Aggregation for Dashboard
        segments_summary = rfm.groupby('segment').agg({
            'monetary': ['count', 'sum']
        }).reset_index()
        segments_summary.columns = ['name', 'count', 'value']
        
        # Add descriptions
        summary_list = segments_summary.to_dict(orient='records')
        for item in summary_list:
            item['description'] = descriptions.get(item['name'], 'General customer segment.')
        
        return {
            "segments": summary_list,
            "total_customers": len(rfm),
            "top_customers": rfm.sort_values(by='monetary', ascending=False).head(5).index.tolist()
        }
    except Exception as e:
        print(f"RFM Error: {e}")
        return {"segments": [], "error": str(e)}
    finally:
        session.close()
