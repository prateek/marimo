---
title: mo.ui.dataframe_explorer
---

# `mo.ui.dataframe_explorer`

`mo.ui.dataframe_explorer` makes it easy to inspect event-style dataframes with the same affordances you would expect from log explorers such as Kibana or Datadog. A timeline, facet filters, and a full-featured table stay in sync so you can slice large datasets without writing code.

```python
import marimo as mo
import pandas as pd

df = pd.DataFrame(
    {
        "timestamp": pd.date_range("2024-01-01", periods=250, freq="H"),
        "service": ["api", "worker", "scheduler", "api"] * 62 + ["api"],
        "level": ["info", "info", "warning", "error"] * 62 + ["info"],
        "message": ["..."] * 250,
    }
)

explorer = mo.ui.dataframe_explorer(
    df,
    timestamp="timestamp",
    facets=["service", "level"],
)
explorer
```

## Features

- **Timeline histogram:** choose a relative or absolute time window and bucket size to zoom into interesting slices.
- **Facet filters:** quickly include/exclude top categorical values (service, level, region, …).
- **Search and column filters:** use full-text search plus the underlying dataframe/table filters.
- **Download filtered data:** the download button exports exactly what you see.

## Arguments

| Argument | Description |
| --- | --- |
| `df` | A Pandas, Polars, Ibis, DuckDB, or Narwhals-compatible dataframe. |
| `timestamp` | Name of the temporal column used for the timeline. Optional but recommended. |
| `facets` | Sequence of column names to expose as quick facet filters. |
| `page_size` | Rows per page in the table (defaults to 25). |
| `limit` | Maximum number of rows to load into memory; useful for lazy backends. |
| `show_download` | Whether to render the download button (default `True`). |
| `initial_time_range` | Tuple of `(start, end)` datetimes/strings to pre-filter the timeline. |
| `default_bucket_seconds` | Initial histogram bucket size in seconds. |

## Value

`dataframe_explorer.value` returns the filtered dataframe (respecting search, time range, and facet filters). Use this in downstream cells to continue analysis programmatically.

```python
filtered_df = explorer.value
filtered_df.head()
```
