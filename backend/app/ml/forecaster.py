import pandas as pd
import numpy as np
from prophet import Prophet
import joblib
import os
import sys
import logging

# Configure logging
logging.getLogger('cmdstanpy').setLevel(logging.WARNING)
logging.getLogger('prophet').setLevel(logging.WARNING)

# Allow imports if running as script
if os.getcwd() not in sys.path:
    sys.path.append(os.getcwd())

from backend.app.db.database import SessionLocal
# from backend.app.db.models import Sale, Product # Moved inside methods

class DemandForecaster:
    def __init__(self, model_path='data/forecast_models.pkl'):
        self.model_path = model_path
        self.models = {}
        
    def fetch_data_from_db(self):
        """Fetches sales data from the database."""
        session = SessionLocal()
        try:
            from backend.app.db.models import Sale, Product
            # Query all sales joined with Product for price
            sales_query = session.query(Sale.date, Sale.product_id, Sale.qty, Product.price)\
                .join(Product, Sale.product_id == Product.id).statement
            
            df = pd.read_sql(sales_query, session.bind)
            return df
        except Exception as e:
            print(f"Error fetching data from DB: {e}")
            return pd.DataFrame()
        finally:
            session.close()

    def train(self):
        print("🔮 Cerebro Engine: Initializing Prophet training...")
        df = self.fetch_data_from_db()
        
        if df.empty:
            print("⚠️ No data available for training.")
            return 0.0

        # Pre-processing
        df['ds'] = pd.to_datetime(df['date'])
        df['y'] = df['qty']
        
        # Handle unit_price (fill missing with mean if needed)
        if 'price' in df.columns:
            df['unit_price'] = df['price']
        else:
            df['unit_price'] = 0

        product_ids = df['product_id'].unique()
        print(f"📊 Creating models for {len(product_ids)} products...")
        
        trained_count = 0
        total_mae = 0
        
        for pid in product_ids:
            p_df = df[df['product_id'] == pid].copy()
            
            if len(p_df) < 5: 
                # Prophet needs at least 2 rows, but lets say 5 for stability
                continue
                
            # Configure Prophet
            # We enable daily_seasonality if enough data, otherwise auto
            model = Prophet(
                daily_seasonality=False,
                weekly_seasonality=True,
                yearly_seasonality=True,
                changepoint_prior_scale=0.05
            )
            model.add_regressor('unit_price')
            
            try:
                model.fit(p_df[['ds', 'y', 'unit_price']])
                self.models[pid] = model
                trained_count += 1
                
                # Simple in-sample MAE for reporting
                forecast = model.predict(p_df[['ds', 'y', 'unit_price']])
                mae = np.mean(np.abs(p_df['y'] - forecast['yhat']))
                total_mae += mae
                
            except Exception as e:
                print(f"❌ Failed to train product {pid}: {e}")

        # Save models
        if self.models:
            os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
            joblib.dump(self.models, self.model_path)
            avg_mae = total_mae / trained_count if trained_count > 0 else 0
            print(f"✅ Trained {trained_count} models. Avg MAE: {avg_mae:.2f}")
            return avg_mae
        else:
            print("⚠️ No models could be trained.")
            return 0.0

    def predict(self, date, product_id, price):
        """
        Predicts demand using the specific Prophet model for the product.
        """
        # Load models if empty
        if not self.models:
            if os.path.exists(self.model_path):
                try:
                    self.models = joblib.load(self.model_path)
                except:
                    return 0
            else:
                return 0

        model = self.models.get(product_id)
        if not model:
            # Fallback for new products: Return 0 or global average
            return 0
            
        future = pd.DataFrame({
            'ds': [pd.to_datetime(date)],
            'unit_price': [price]
        })
        
        try:
            forecast = model.predict(future)
            # Prophet returns float, can be negative
            prediction = max(0, forecast.iloc[0]['yhat'])
            
            return {
                "prediction": int(round(prediction)),
                "lower": int(max(0, forecast.iloc[0]['yhat_lower'])),
                "upper": int(max(0, forecast.iloc[0]['yhat_upper']))
            }
        except Exception as e:
            print(f"Prediction error: {e}")
            return 0

if __name__ == "__main__":
    forecaster = DemandForecaster()
    forecaster.train()
