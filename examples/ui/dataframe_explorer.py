# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "marimo",
#     "pandas==2.2.2",
# ]
# ///

import marimo

__generated_with = "0.15.5"
app = marimo.App(width="full")


@app.cell
def _():
    import marimo as mo
    import pandas as pd
    import numpy as np
    from datetime import datetime, timedelta
    return datetime, mo, np, pd, timedelta


@app.cell(hide_code=True)
def _(mo):
    mo.md(
        """
        # DataFrame Explorer Widget

        The `dataframe_explorer` widget provides an interactive interface for exploring 
        DataFrames, inspired by log exploration tools like Kibana and Datadog.

        ## Features

        - **Field Explorer**: Select which columns to display with visual indicators
        - **Advanced Search**: Search across all fields with query syntax
        - **Column Statistics**: View unique values, data types, and sample data
        - **Interactive Filtering**: Apply filters and see results in real-time
        - **Multiple Views**: Switch between exploration, field management, and statistics
        """
    )
    return


@app.cell(hide_code=True)
def _(datetime, np, pd, timedelta):
    # Create a sample dataset similar to application logs
    np.random.seed(42)
    n_rows = 1000

    base_date = datetime.now() - timedelta(days=30)
    df = pd.DataFrame(
        {
            "timestamp": [
                base_date + timedelta(minutes=i) for i in range(n_rows)
            ],
            "user_id": np.random.choice([f"user_{i}" for i in range(50)], n_rows),
            "action": np.random.choice(
                ["login", "logout", "view_page", "click_button", "submit_form"],
                n_rows,
            ),
            "status": np.random.choice(
                ["success", "error", "warning"], n_rows, p=[0.7, 0.2, 0.1]
            ),
            "response_time_ms": np.random.exponential(100, n_rows).astype(int),
            "ip_address": [
                f"{np.random.randint(1, 255)}.{np.random.randint(1, 255)}.{np.random.randint(1, 255)}.{np.random.randint(1, 255)}"
                for _ in range(n_rows)
            ],
            "user_agent": np.random.choice(
                [
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
                    "Mozilla/5.0 (X11; Linux x86_64)",
                ],
                n_rows,
            ),
            "page_url": np.random.choice(
                ["/home", "/dashboard", "/profile", "/settings", "/api/data"],
                n_rows,
            ),
            "bytes_transferred": np.random.randint(100, 50000, n_rows),
            "is_mobile": np.random.choice([True, False], n_rows, p=[0.4, 0.6]),
        }
    )

    df
    return df, n_rows


@app.cell
def _(mo):
    mo.md("## Basic Usage")
    return


@app.cell
def _(df, mo):
    # Basic explorer with all columns
    explorer_basic = mo.ui.dataframe_explorer(df)
    explorer_basic
    return (explorer_basic,)


@app.cell
def _(mo):
    mo.md("## Pre-selected Columns")
    return


@app.cell
def _(df, mo):
    # Explorer with pre-selected columns
    explorer_selected = mo.ui.dataframe_explorer(
        df,
        selected_columns=["timestamp", "user_id", "action", "status"],
        page_size=25,
    )
    explorer_selected
    return (explorer_selected,)


@app.cell
def _(mo):
    mo.md("## Accessing the Widget Value")
    return


@app.cell
def _(explorer_basic, mo):
    mo.md(
        f"""
        The widget's `.value` contains the current explorer state:

        - **Selected Columns**: {len(explorer_basic.value.get('selected_columns', []))} columns
        - **Search Query**: `{explorer_basic.value.get('search_query', '')}`
        - **Active Filters**: {len(explorer_basic.value.get('filters', []))}
        - **Aggregations**: {len(explorer_basic.value.get('aggregations', []))}
        """
    )
    return


@app.cell
def _(explorer_basic, mo):
    # Show the full value as JSON
    mo.as_html(explorer_basic.value)
    return


@app.cell
def _(mo):
    mo.md(
        """
        ## Use Cases

        The DataFrame Explorer is perfect for:

        1. **Log Analysis**: Explore application logs with filtering and search
        2. **Event Data**: Investigate time-series events and patterns
        3. **Data Profiling**: Understand your data's structure and statistics
        4. **Interactive Debugging**: Quickly filter and search through debug data
        5. **Data Quality Checks**: Identify missing values and data patterns

        ### Tips

        - Use the **Fields** tab to select which columns are most relevant
        - The **Statistics** tab shows an overview of your dataset
        - Search works across all fields, making it easy to find specific records
        - Column statistics show unique values and sample data for quick insights
        """
    )
    return


@app.cell
def _(mo):
    mo.md("## Comparison with Regular DataFrame Widget")
    return


@app.cell
def _(df, mo):
    mo.md(
        """
        The regular `dataframe` widget focuses on transformations,
        while `dataframe_explorer` focuses on exploration and filtering:
        """
    )

    dataframe_regular = mo.ui.dataframe(df.head(50))
    dataframe_regular
    return (dataframe_regular,)


if __name__ == "__main__":
    app.run()
