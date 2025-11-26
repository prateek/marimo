# /// script
# requires-python = ">=3.9"
# dependencies = [
#     "marimo",
#     "numpy",
#     "pandas",
# ]
# ///

"""
Example usage of the TimeSeriesWidget for rendering Grafana-compatible time series data.
"""

import marimo

__generated_with = "0.15.5"
app = marimo.App(width="full")


@app.cell
def _():
    import marimo as mo
    import numpy as np
    import pandas as pd
    from datetime import datetime, timedelta
    from marimo._plugins.ui._impl.timeseries import TimeSeriesWidget
    return TimeSeriesWidget, datetime, mo, np, pd, timedelta


@app.cell
def _(datetime, np, pd, timedelta):
    # Generate sample time series data
    # Create time range: last 24 hours with 1 hour intervals
    now = datetime.now()
    times = [(now - timedelta(hours=24-i)).timestamp() * 1000 for i in range(24)]
    
    # Generate multiple series
    np.random.seed(42)
    temperature = 20 + 5 * np.sin(np.linspace(0, 4*np.pi, 24)) + np.random.normal(0, 1, 24)
    humidity = 50 + 10 * np.cos(np.linspace(0, 4*np.pi, 24)) + np.random.normal(0, 2, 24)
    pressure = 1013 + 5 * np.sin(np.linspace(0, 2*np.pi, 24)) + np.random.normal(0, 0.5, 24)
    
    # Create Grafana-compatible data frame format
    data = {
        "series": [
            {
                "name": "Temperature",
                "fields": [
                    {"name": "Time", "type": "time", "values": times},
                    {"name": "Value", "type": "number", "values": temperature.tolist()}
                ],
                "color": "#E24D42"
            },
            {
                "name": "Humidity",
                "fields": [
                    {"name": "Time", "type": "time", "values": times},
                    {"name": "Value", "type": "number", "values": humidity.tolist()}
                ],
                "color": "#1F78C1"
            },
            {
                "name": "Pressure",
                "fields": [
                    {"name": "Time", "type": "time", "values": times},
                    {"name": "Value", "type": "number", "values": pressure.tolist()}
                ],
                "color": "#7EB26D"
            }
        ]
    }
    return data, humidity, now, pressure, temperature, times


@app.cell
def _(TimeSeriesWidget, data, mo):
    # Create the time series widget with default settings
    widget = mo.ui.anywidget(TimeSeriesWidget(
        data=data,
        width=1000,
        height=400,
        line_interpolation="smooth",
        line_width=2,
        fill_opacity=0.2,
        show_points="auto",
        tooltip_mode="multi"
    ))
    widget
    return (widget,)


@app.cell
def _(TimeSeriesWidget, data, mo):
    # Example with customizations: bars, stacking, thresholds
    widget_custom = mo.ui.anywidget(TimeSeriesWidget(
        data=data,
        width=1000,
        height=400,
        draw_style="bars",
        stacking="normal",
        fill_opacity=0.5,
        thresholds=[
            {"value": 25, "color": "#E24D42"},
            {"value": 15, "color": "#1F78C1"}
        ],
        y_axis_label="Value",
        x_axis_label="Time",
        legend_display_mode="table"
    ))
    widget_custom
    return (widget_custom,)


@app.cell
def _(TimeSeriesWidget, data, mo):
    # Example with step interpolation and points
    widget_steps = mo.ui.anywidget(TimeSeriesWidget(
        data=data,
        width=1000,
        height=400,
        line_interpolation="stepAfter",
        show_points="always",
        point_size=8,
        line_width=3,
        fill_opacity=0.3
    ))
    widget_steps
    return (widget_steps,)


@app.cell
def _(TimeSeriesWidget, data, mo):
    # Example with minimal styling - points only
    widget_points = mo.ui.anywidget(TimeSeriesWidget(
        data=data,
        width=1000,
        height=400,
        draw_style="points",
        point_size=10,
        legend_placement="right"
    ))
    widget_points
    return (widget_points,)


@app.cell
def _(TimeSeriesWidget, mo, np, pd):
    # Example using pandas DataFrame directly (auto-converted)
    # Create a simple DataFrame
    dates = pd.date_range(start='2024-01-01', periods=100, freq='H')
    df = pd.DataFrame({
        'time': dates,
        'sensor_a': 20 + 5 * pd.Series(range(100)).apply(lambda x: np.sin(x/10)),
        'sensor_b': 30 + 3 * pd.Series(range(100)).apply(lambda x: np.cos(x/10))
    })
    
    # Widget will auto-convert the DataFrame
    widget_df = mo.ui.anywidget(TimeSeriesWidget(
        data=df,
        width=1000,
        height=400,
        line_interpolation="smooth"
    ))
    widget_df
    return (dates, df, widget_df)


if __name__ == "__main__":
    app.run()
