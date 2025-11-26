---
title: Grafana Time Series
---

# `marimo.ui.grafana_time_series`

Render Grafana's high fidelity `TimeSeries` panel inside marimo. This widget
accepts pandas, polars, Arrow, or plain Python data structures and forwards them
to Grafana's uPlot-based renderer, so you can reuse the same field overrides and
panel options that Grafana exposes.

This element emits a selection payload with the current time range and the most
recent legend interaction, letting you react to zoom operations or series
toggles inside your notebook.

## Example

```python
import pandas as pd
import marimo as mo

timestamps = pd.date_range(end=pd.Timestamp.utcnow(), periods=200, freq="min")
df = pd.DataFrame(
    {
        "timestamp": timestamps,
        "cpu_total": (pd.Series(range(200)) % 60) + 10,
        "cpu_user": (pd.Series(range(200)) % 40) + 5,
    }
)

panel_options = {
    "legend": {
        "placement": "bottom",
        "displayMode": "table",
        "calcs": ["lastNotNull", "min", "max"],
    },
    "tooltip": {"mode": "multi"},
}

chart = mo.ui.grafana_time_series(
    df,
    time_field="timestamp",
    value_fields=["cpu_total", "cpu_user"],
    frame_name="cpu",
    panel_options=panel_options,
    field_configs={
        "cpu_total": {"custom": {"lineWidth": 2, "gradientMode": "opacity"}},
        "cpu_user": {"custom": {"lineStyle": 2, "spanNulls": True}},
    },
    label="CPU usage (Grafana TimeSeries)",
)

mo.vstack([chart, chart.value])
```

The widget renders the Grafana chart while `chart.value` mirrors the current
selection:

```python
{
    "timeRange": [1716601973000, 1716605573000],
    "legendEvent": {"field": "cpu_total", "mode": "select"},
}
```

## Parameters

* `data`: Input data. Accepts pandas/polars/Arrow dataframes, a list of
  dictionaries, a dictionary of column arrays, or a single list of numbers.
* `time_field`: Column that represents timestamps. If omitted, the first column
  with datetime-like values is used.
* `value_fields`: Specific numeric columns to plot. Defaults to every column
  except the time field.
* `frame_name`: Optional Grafana frame name used in legends/tooltips.
* `field_configs`: Mapping of column name to Grafana `GraphFieldConfig`
  overrides (for draw style, fill, gradients, thresholds, etc.).
* `field_config_defaults`: Config applied to every value field before
  per-field overrides.
* `field_labels`: Mapping from field name to Grafana labels.
* `panel_options`: Raw Grafana `TimeSeries` panel options (legend, tooltip,
  orientation, time compare, timezones, etc.). `legend`, `tooltip`,
  `orientation`, `time_compare`, and `time_zone` keyword arguments can also be
  provided for convenience.
* `time_range`: Tuple `(start, end)` or dict with `from`/`to` that seeds the
  initial zoom window. Accepts datetimes or epoch milliseconds.
* `time_zone`: A single timezone ID (e.g., `"UTC"`) or a list of timezones.
* `with_zoom_y`: Enable shift + drag zooming across the Y axis.
* `height`: Height of the chart in pixels (default `360`).
* `label`: Markdown label rendered above the chart.
* `on_change`: Callback that receives the selection payload whenever the user
  zooms or toggles a series.

## Selection payload

The widget's `value` and `on_change` callback receive a dictionary with the
following shape:

```python
{
    "timeRange": [from_epoch_ms, to_epoch_ms],
    "legendEvent": {
        "field": "<display name>",
        "mode": "select" | "append",
    },
}
```

Use the time range to drive downstream filters or automatically rerun queries
against Grafana-compatible data sources.
