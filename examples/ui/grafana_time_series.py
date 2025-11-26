"""Example: Grafana-compatible time series widget."""

from __future__ import annotations

import pandas as pd

import marimo as mo


@mo.app()
def app() -> mo.ui.stack:
    timestamps = pd.date_range(end=pd.Timestamp.utcnow(), periods=180, freq="min")
    df = pd.DataFrame(
        {
            "timestamp": timestamps,
            "requests": (pd.Series(range(180)) % 50) + 25,
            "errors": (pd.Series(range(180)) % 10),
        }
    )

    chart = mo.ui.grafana_time_series(
        df,
        time_field="timestamp",
        value_fields=["requests", "errors"],
        frame_name="http traffic",
        panel_options={
            "legend": {
                "placement": "right",
                "displayMode": "table",
                "calcs": ["lastNotNull", "min", "max"],
            },
            "tooltip": {"mode": "multi"},
        },
        field_configs={
            "requests": {
                "custom": {
                    "lineWidth": 2,
                    "gradientMode": "opacity",
                },
            },
            "errors": {
                "custom": {
                    "lineStyle": 2,
                    "spanNulls": True,
                    "axisPlacement": "right",
                },
            },
        },
        height=420,
        with_zoom_y=True,
        label="Grafana TimeSeries: HTTP traffic",
    )

    return mo.vstack(
        [
            chart,
            mo.md(
                """
The widget returns a Grafana-style selection payload:
```
{value}
```
"""
            ).batch(value=chart.value),
        ]
    )


if __name__ == "__main__":
    app().run()
