from datetime import datetime
import pandas as pd
import io
import re
from sqlalchemy.orm import Session
# from backend.app.db.models import Sale # Moved inside

class IngestionService:
    @staticmethod
    def process_file(file_content: bytes, filename: str, db: Session, mapping: dict = None) -> dict:
        """
        Main entry point. Detects type, cleans, and inserts.
        """
        # 1. Read File
        df = IngestionService._read_to_df(file_content, filename)
        
        # 3. Validate & Clean (We handle normalization inside now)
        try:
             df = IngestionService._clean_data(df, mapping)
             print(f"DEBUG: Cleaned Columns: {df.columns.tolist()}")
        except Exception as e:
             import traceback
             traceback.print_exc()
             raise ValueError(f"Data Cleaning Failed: {str(e)}")
             
        # 4. Bulk Insert
        return IngestionService._bulk_insert(df, db)

    @staticmethod
    def _read_to_df(content: bytes, filename: str) -> pd.DataFrame:
        print(f"DEBUG: Reading file {filename}")
        if filename.endswith('.csv'):
            try:
                # Try default utf-8
                return pd.read_csv(io.BytesIO(content))
            except:
                # Try latin1
                print("DEBUG: UTF-8 failed, trying latin1")
                return pd.read_csv(io.BytesIO(content), sep=None, engine='python', encoding='latin1')
        elif filename.endswith('.xlsx') or filename.endswith('.xls'):
            return pd.read_excel(io.BytesIO(content))
        elif filename.endswith('.json'):
            return pd.read_json(io.BytesIO(content))
        else:
            # Fallback to CSV for txt
            try:
                 return pd.read_csv(io.BytesIO(content), sep=None, engine='python')
            except:
                 raise ValueError("Unsupported file format. Use CSV, Excel, or JSON.")

    @staticmethod
    def _clean_data(df: pd.DataFrame, explicit_mapping: dict = None) -> pd.DataFrame:
        print(f"DEBUG: Entering clean_data. Cols: {df.columns.tolist()}")
        print(f"DEBUG: Explicit Mapping: {explicit_mapping}")
        
        # 1. Apply Explicit Mapping
        if explicit_mapping:
            # Create a map of { normalized_header_in_df : system_key }
            
            # Helper to normalize string for comparison
            def normalize(s):
                return str(s).lower().strip().replace(' ', '_').replace('.', '').replace('-', '')
            
            # Map existing DF columns to their normalized versions
            df_col_map = {normalize(c): c for c in df.columns}
            
            rename_map = {}
            for system_key, user_header in explicit_mapping.items():
                if user_header:
                    norm_user_header = normalize(user_header)
                    # Find which actual column matches this normalized user header
                    actual_col = df_col_map.get(norm_user_header)
                    if actual_col:
                        rename_map[actual_col] = system_key
                    else:
                        print(f"DEBUG: WARNING - User mapped '{user_header}' -> '{system_key}', but '{user_header}' (norm: {norm_user_header}) not found in DF columns: {list(df_col_map.keys())}")
            
            print(f"DEBUG: Final Rename Map: {rename_map}")
            df = df.rename(columns=rename_map)

        # 2. Safety Check for Required Columns (Pre-Validation)
        # We check this BEFORE trying to process them to avoid KeyErrors
        required = ['date', 'product_id', 'qty', 'revenue']
        # Note: We might still need to auto-map if explicit mapping wasn't complete
        
        # 3. Auto-Map / Renaissance (Fallback)
        column_map = {
            'product': 'product_id', 'id': 'product_id', 'item': 'product_id', 'sku': 'product_id',
            'quantity': 'qty', 'units': 'qty', 'volume': 'qty',
            'sales': 'revenue', 'total': 'revenue', 'price': 'revenue', 'amount': 'revenue',
            'day': 'date', 'time': 'date'
        }
        
        new_cols = []
        for col in df.columns:
            if col in required or col == 'customer_id':
                new_cols.append(col)
                continue
            
            # Fuzzy match only if not already present
            mapped_name = col
            for alias, target in column_map.items():
                 if alias in str(col).lower() and target not in df.columns:
                      # Only if target missing
                      mapped_name = target
                      break
            new_cols.append(mapped_name)
            
        df.columns = new_cols
        # Deduplicate
        df = df.loc[:, ~df.columns.duplicated()]

        # 4. Data Conversion (Safe Mode)
        if 'date' in df.columns:
             df['date'] = pd.to_datetime(df['date'], errors='coerce', dayfirst=True)
             df = df.dropna(subset=['date'])
        
        def clean_currency(val):
            if isinstance(val, str):
                return float(re.sub(r'[€$,]', '', val))
            return val

        if 'revenue' in df.columns:
             try:
                df['revenue'] = df['revenue'].apply(clean_currency).astype(float)
             except Exception as e:
                print(f"Warning converting revenue: {e}")

        if 'qty' in df.columns:
             df['qty'] = pd.to_numeric(df['qty'], errors='coerce').fillna(0).astype(int)

        # 5. Final Validation
        missing = [c for c in required if c not in df.columns]
        if missing:
             raise ValueError(f"Mapping Failed. Missing required columns: {missing}. Available: {df.columns.tolist()}")

        return df

    @staticmethod
    def _resolve_sku_map(df: pd.DataFrame, db: Session) -> dict:
        """
        Resolves a map of { CSV_PRODUCT_ID -> DB_INTEGER_ID }.
        If CSV ID is already an int and exists, uses it.
        If CSV ID is a string (SKU), looks up Product by name.
        If Product doesn't exist, Creates it on the fly.
        """
        from backend.app.db.models import Product
        
        # Get unique identifiers from CSV
        unique_ids = df['product_id'].unique()
        sku_map = {}
        missing_skus = []
        
        # 1. Pre-fetch existing products
        # We fetch all for simplicity in MVP, or filter in production
        all_products = db.query(Product).all()
        # Map Name -> ID and ID -> ID
        db_product_map = {str(p.id): p.id for p in all_products}
        db_name_map = {p.name.lower().strip(): p.id for p in all_products}
        
        for raw_id in unique_ids:
            s_id = str(raw_id).strip()
            
            # Case A: It's already a known Integer ID
            if s_id in db_product_map:
                sku_map[raw_id] = db_product_map[s_id]
                continue
                
            # Case B: It's a String (SKU/Name) -> Lookup by Name
            if s_id.lower() in db_name_map:
                sku_map[raw_id] = db_name_map[s_id.lower()]
                continue
                
            # Case C: It's New -> Needs Creation
            missing_skus.append(raw_id)
            
        # 2. Bulk Create Missing Products
        if missing_skus:
            print(f"DEBUG: Auto-creating {len(missing_skus)} new products from SKUs: {missing_skus[:5]}...")
            new_products = []
            for sku in missing_skus:
                # Heuristic: If SKU looks like string, name=SKU.
                # Price/Cost defaults
                new_p = Product(
                    name=str(sku),
                    category="Uncategorized (Imported)",
                    price=0.0, # Placeholder
                    cost=0.0
                )
                new_products.append(new_p)
                
            db.add_all(new_products)
            db.commit() # Commit to get IDs
            
            # Update map
            for p in new_products:
                # Map the original raw value to the new ID
                # We have to find which raw value triggered this. 
                # Simplification: we iterate missing_skus again assumes order preserved or we use a dict above
                # Better: Just map the name back.
                sku_map[p.name] = p.id # This might be fragile if raw_id != p.name exact string
                
            # Re-map safely (since p.name is str(sku))
            for raw_id in missing_skus:
                 # Check if we can find the newly created product by name
                 created = next((p for p in new_products if p.name == str(raw_id)), None)
                 if created:
                     sku_map[raw_id] = created.id

        return sku_map

    @staticmethod
    def _bulk_insert(df: pd.DataFrame, db: Session) -> dict:
        from backend.app.db.models import Sale
        # Pre-process: Resolve Product IDs
        sku_map = IngestionService._resolve_sku_map(df, db)
        
        # Convert to list of dicts
        records = df.to_dict(orient='records')
        batch_size = 5000
        total_inserted = 0
        
        try:
            for i in range(0, len(records), batch_size):
                batch = records[i:i + batch_size]
                mappings = []
                for row_idx, row in enumerate(batch):
                    try:
                        raw_pid = row['product_id']
                        
                        # Smart Lookup
                        final_pid = sku_map.get(raw_pid)
                        
                        if final_pid is None:
                             # Should not happen if _resolve works, but safety net
                             # Fallback to int conversion (legacy)
                             try:
                                 final_pid = int(float(raw_pid))
                             except:
                                 raise ValueError(f"SKU Resolution Failed for '{raw_pid}'")

                        mappings.append({
                            'date': row['date'],
                            'product_id': final_pid,
                            'qty': int(row['qty']),
                            'revenue': float(row['revenue']),
                            'customer_id': str(row.get('customer_id', None)) if pd.notna(row.get('customer_id')) else None
                        })
                    except ValueError as ve:
                        raise ValueError(f"Row {i + row_idx + 1} Error: {str(ve)}")
                    except Exception as e:
                        raise ValueError(f"Row {i + row_idx + 1} Error: {str(e)}")

                db.bulk_insert_mappings(Sale, mappings)
                db.commit()
                total_inserted += len(mappings)
                
        except Exception as e:
            db.rollback()
            # Re-raise as ValueError so main.py returns 400 instead of 500
            raise ValueError(str(e))
            
        return {"rows_processed": len(df), "rows_inserted": total_inserted}
