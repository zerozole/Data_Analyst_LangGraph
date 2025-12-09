import duckdb
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from langchain_core.tools import tool
import os
import asyncio

DB_PATH = "nyc_311.duckdb"

def get_connection():
    return duckdb.connect(DB_PATH, read_only=True)

@tool
async def execute_sql(sql_query: str) -> str:
    """
    Executes a SQL query against the 'nyc_311' DuckDB table.
    Returns the result as a text table.
    """
    def _run_query():
        conn = None
        try:
            conn = get_connection()
            df = conn.execute(sql_query).fetchdf()
            if df.empty: return "No results."
            if len(df) > 50:
                return f"Returned {len(df)} rows. Top 50:\n" + df.head(50).to_markdown(index=False)
            return df.to_markdown(index=False)
        except Exception as e:
            return f"SQL Error: {str(e)}"
        finally:
            if conn: conn.close()
            
    return await asyncio.to_thread(_run_query)

@tool
async def generate_plot(python_code: str) -> str:
    """
    Executes Python code to generate a visualization.
    
    CRITICAL:
    1. The variable `conn` is PRE-DEFINED and connected to the database.
    2. YOU MUST USE `df = conn.execute("...").fetchdf()` to get data.
    3. DO NOT create a new connection or use `duckdb.connect()`.
    4. You MUST save the plot to 'static/latest_plot.png' using `plt.savefig()`.
    """
    def _run_plot():
        conn = None
        try:
            if not os.path.exists("static"): os.makedirs("static")
            
            # Open the connection FOR the agent
            conn = get_connection()
            
            # Strict Sandbox with pre-loaded 'conn'
            exec_globals = {
                "pd": pd,
                "plt": plt,
                "sns": sns,
                "conn": conn, 
                "duckdb": duckdb
            }

            # Execute
            exec(python_code, exec_globals)
            
            if os.path.exists("static/latest_plot.png"):
                return "SUCCESS: Plot saved to static/latest_plot.png"
            else:
                return "ERROR: Code ran but file not found. Did you use plt.savefig('static/latest_plot.png')?"
                
        except Exception as e:
            return f"Plot Error: {str(e)}"
        finally:
            if conn: conn.close()

    return await asyncio.to_thread(_run_plot)