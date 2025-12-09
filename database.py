import duckdb
import os

DB_PATH = "nyc_311.duckdb"
CSV_PATH = "nyc_311.csv"  

def get_connection():
    """Returns a connection to the persistent DuckDB database."""
    conn = duckdb.connect(DB_PATH)
    return conn

def initialize_db():
    """
    Initializes the database by loading the CSV if the table doesn't exist.
    """
    conn = get_connection()
    
    # Check if table exists
    tables = conn.execute("SHOW TABLES").fetchall()
    if ('nyc_311',) not in tables:
        if not os.path.exists(CSV_PATH):
            print(f"Error: {CSV_PATH} not found. Please download the dataset.")
            return
            
        print("Loading data into DuckDB... this might take a moment.")
        # Auto-detect schema and load.
        query = f"""
            CREATE TABLE nyc_311 AS 
            SELECT * FROM read_csv_auto('{CSV_PATH}', normalize_names=True);
        """
        conn.execute(query)
        print("Data loaded successfully.")
    
    conn.close()

if __name__ == "__main__":
    initialize_db()