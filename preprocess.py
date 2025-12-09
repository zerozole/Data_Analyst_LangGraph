import duckdb

DB_PATH = "nyc_311.duckdb"

def preprocess_data():
    conn = duckdb.connect(DB_PATH)
    print(f"Connected to {DB_PATH}")

    print("\nStarting preprocessing steps...")

    # 1. Compute 'days_to_close'
    # Since 'created_date' and 'closed_date' are already TIMESTAMPs, we can do math directly.
    try:
        # Check if column exists first to avoid errors on re-runs
        cols = [c[0] for c in conn.execute("DESCRIBE nyc_311").fetchall()]
        
        if 'days_to_close' not in cols:
            conn.execute("ALTER TABLE nyc_311 ADD COLUMN days_to_close DOUBLE;")
            
        print("Calculating days_to_close...")
        conn.execute("""
            UPDATE nyc_311 
            SET days_to_close = date_diff('hour', created_date, closed_date) / 24.0
            WHERE closed_date IS NOT NULL AND created_date IS NOT NULL;
        """)
        print(" Calculated 'days_to_close' for all rows.")
    except Exception as e:
        print(f" Feature engineering error: {e}")

    # 2. Clean Zip Codes (Keep only first 5 chars)
    # Target column: 'incident_zip'
    try:
        if 'clean_zip' not in cols:
            conn.execute("ALTER TABLE nyc_311 ADD COLUMN clean_zip VARCHAR;")
            
        print("Standardizing Zip Codes...")
        # We cast to VARCHAR first just in case DuckDB loaded it as an INTEGER
        conn.execute("""
            UPDATE nyc_311 
            SET clean_zip = substring(CAST(incident_zip AS VARCHAR), 1, 5);
        """)
        print(" Standardized Zip Codes (clean_zip).")
    except Exception as e:
        print(f" Zip cleaning error: {e}")

    # 3. Create Indexes for Speed
    # Target columns: 'complaint_type', 'created_date', 'clean_zip'
    print("Creating indices...")
    try:
        conn.execute("CREATE INDEX IF NOT EXISTS idx_complaint ON nyc_311 (complaint_type);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_created ON nyc_311 (created_date);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_zip ON nyc_311 (clean_zip);")
        print(" Indices created.")
    except Exception as e:
         print(f" Index error: {e}")

    conn.close()
    print("\nPreprocessing complete!")

if __name__ == "__main__":
    preprocess_data()