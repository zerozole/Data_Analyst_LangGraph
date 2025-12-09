#  NYC 311 Data Analytics Agent

A local, AI-powered analytics agent capable of querying and visualizing the NYC 311 Service Requests dataset (2010-Present). Built with **LangGraph**, **DuckDB**, and **DeepSeek**.

##  Features
* **Text-to-SQL Engine:** Translates natural language questions into highly optimized DuckDB SQL queries.
* **Self-Correcting Architecture:** Uses a LangGraph `evaluator_node` to automatically detect and fix failed SQL queries without user intervention.
* **Dynamic Visualization:** Generates Bar, Scatter, and Pie charts on demand using Matplotlib.
* **High Performance:** Processes ~250MB+ datasets locally with sub-second response times using DuckDB indexing.
* **Split-View UI:** A modern Gradio interface separating chat history from data visualizations.

##  Tech Stack
* **Framework:** LangChain & LangGraph (Async State Machine)
* **Database:** DuckDB (In-process OLAP database)
* **LLM:** DeepSeek V3 (via OpenAI SDK)
* **Frontend:** Gradio 6.0
* **Visualization:** Matplotlib & Seaborn

##  How to Run

1.  **Clone repo and download the dataset**
    Clone this repository and download the dataset from kaggle. Place it in the same directory as this repo and rename it to nyc_311.csv

2.  **Install Dependencies:**
    ```bash
    uv sync
    ```
3.  **Setup Database:**
    ```bash
    python database.py   # Loads CSV into DuckDB
    python preprocess.py # Cleans data, creates indices, and pre-calculates features
    ```
4.  **Run Agent:**
    ```bash
    uv run app.py
    ```

##  Architecture
<img width="172" height="432" alt="agent_workflow" src="https://github.com/user-attachments/assets/542bc74d-7419-4ab5-bdcf-c3446dcdcdf9" />
