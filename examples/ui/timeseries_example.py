"""Example of using the timeseries widget

This example demonstrates the Grafana-style timeseries widget with various configurations.
"""

import marimo

__generated_with = "0.10.16"
app = marimo.App()


@app.cell
def __():
    import marimo as mo
    import pandas as pd
    import numpy as np
    from datetime import datetime, timedelta
    return datetime, mo, np, pd, timedelta


@app.cell
def __(datetime, np, pd, timedelta):
    # Create sample timeseries data
    start_date = datetime(2024, 1, 1)
    dates = [start_date + timedelta(hours=i) for i in range(168)]  # One week of hourly data

    # Generate synthetic sensor data
    temperature = 20 + np.cumsum(np.random.randn(168) * 0.5)
    humidity = 60 + np.cumsum(np.random.randn(168) * 2)
    pressure = 1013 + np.cumsum(np.random.randn(168) * 0.3)

    df = pd.DataFrame({
        'timestamp': dates,
        'temperature': temperature,
        'humidity': humidity,
        'pressure': pressure
    })
    return df, dates, humidity, pressure, start_date, temperature


@app.cell
def __(df, mo):
    # Basic timeseries chart
    mo.md("# Timeseries Widget Examples")
    mo.md("## Basic Timeseries Chart")
    
    basic_chart = mo.ui.timeseries(
        data=df,
        x='timestamp',
        y=['temperature', 'humidity'],
        title='Temperature and Humidity Over Time'
    )
    basic_chart
    return (basic_chart,)


@app.cell
def __(basic_chart, mo):
    # Show the selected data
    mo.md("### Selected Data")
    mo.json(basic_chart.value)
    return


@app.cell
def __(df, mo):
    # Chart with custom styling
    mo.md("## Customized Chart")
    
    styled_chart = mo.ui.timeseries(
        data=df,
        x='timestamp',
        y=['temperature', 'humidity', 'pressure'],
        title='Weather Metrics Dashboard',
        height=500,
        colors=['#ff6b6b', '#4ecdc4', '#45b7d1'],
        line_width=3,
        fill_opacity=0.2,
        show_legend=True,
        show_grid=True,
        enable_zoom=True,
        enable_pan=True,
        y_axis_labels={
            'temperature': 'Temperature (°C)',
            'humidity': 'Humidity (%)',
            'pressure': 'Pressure (hPa)'
        }
    )
    styled_chart
    return (styled_chart,)


@app.cell
def __(df, mo):
    # Chart with points visible
    mo.md("## Chart with Data Points")
    
    points_chart = mo.ui.timeseries(
        data=df,
        x='timestamp',
        y=['temperature'],
        title='Temperature with Visible Data Points',
        height=350,
        show_points=True,
        point_size=4,
        line_width=2,
        colors=['#e74c3c']
    )
    points_chart
    return (points_chart,)


@app.cell
def __(datetime, mo, np, pd, timedelta):
    # High-frequency data example
    mo.md("## High-Frequency Data")
    
    # Create minute-level data for one day
    start = datetime(2024, 1, 1)
    minutes = [start + timedelta(minutes=i) for i in range(1440)]  # 1 day
    
    # Simulate stock-like data
    value = 100
    values = []
    for _ in range(1440):
        value += np.random.randn() * 0.5
        values.append(value)
    
    hf_df = pd.DataFrame({
        'time': minutes,
        'value': values
    })
    
    hf_chart = mo.ui.timeseries(
        data=hf_df,
        x='time',
        y=['value'],
        title='High-Frequency Time Series (Minute-level)',
        height=400,
        colors=['#9b59b6'],
        line_width=1,
        show_grid=True,
        enable_zoom=True
    )
    hf_chart
    return hf_chart, hf_df, minutes, start, value, values


@app.cell
def __(mo):
    mo.md("""
    ## Features
    
    This timeseries widget provides:
    
    - **Interactive Zooming**: Click and drag to zoom into a time range
    - **Panning**: Pan across the data after zooming
    - **Tooltips**: Hover over data points to see values
    - **Legend**: Click legend items to toggle series visibility
    - **Multiple Series**: Display multiple metrics on the same chart
    - **Custom Styling**: Configure colors, line widths, and fill opacity
    - **Time Formatting**: Automatic time format based on the data range
    - **Responsive**: Automatically resizes to fit the container
    - **Selection**: Get selected time ranges and data points in Python
    """)
    return


if __name__ == "__main__":
    app.run()
