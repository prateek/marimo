# DataFrame Explorer Widget

A comprehensive data exploration widget inspired by log exploration tools like Kibana and Datadog.

## Overview

The `dataframe_explorer` widget provides an interactive interface for exploring DataFrames with features designed for efficient data discovery and analysis.

## Features

### 🔍 Interactive Field Explorer
- Visual column selection with data type indicators
- Quick search/filter across available fields
- Select/deselect all columns with one click
- Shows unique value counts and sample data for each field

### 📊 Multiple View Modes
- **Explore**: Interactive data table with full search and filter capabilities
- **Fields**: Manage which columns to display with detailed field information
- **Statistics**: High-level dataset statistics and metrics

### 🎯 Advanced Search
- Full-text search across all fields
- Real-time filtering as you type
- Works with all data types

### 📈 Column Statistics
- Unique value counts
- Sample values for quick inspection
- Data type identification
- Null value detection (when available)

### 🎨 Modern UI
- Clean, professional interface
- Data type color coding
- Responsive design
- Keyboard-friendly

## Usage

### Basic Example

```python
import marimo as mo
import pandas as pd

df = pd.read_csv("data.csv")
explorer = mo.ui.dataframe_explorer(df)
explorer
```

### With Pre-selected Columns

```python
explorer = mo.ui.dataframe_explorer(
    df,
    selected_columns=["name", "date", "value"],
    page_size=50
)
```

### Accessing the Widget State

```python
# Get current selected columns
selected_cols = explorer.value["selected_columns"]

# Get current search query
search = explorer.value["search_query"]

# Get applied filters
filters = explorer.value["filters"]
```

## Parameters

- **df** (`IntoDataFrame`): The DataFrame to explore
- **selected_columns** (`Optional[list[str]]`): Initially selected columns to display. If None, all columns are shown
- **page_size** (`Optional[int]`): Number of rows per page (default: 50)
- **show_stats** (`bool`): Whether to show column statistics (default: True)
- **show_download** (`bool`): Whether to show download button (default: True)
- **on_change** (`Optional[Callable]`): Callback when explorer state changes

## Widget Value

The widget's `.value` is a dictionary containing:

```python
{
    "selected_columns": list[str],  # Currently displayed columns
    "search_query": str,            # Current search text
    "filters": list[dict],          # Applied filters
    "aggregations": list[dict],     # Active aggregations
    "time_range": dict | None       # Time range filter (if applicable)
}
```

## Comparison with Other Widgets

| Feature | `dataframe_explorer` | `dataframe` | `data_explorer` |
|---------|---------------------|-------------|-----------------|
| Column selection | ✅ Interactive | ❌ | ❌ |
| Field statistics | ✅ | ❌ | ❌ |
| Transformations | ❌ | ✅ | ❌ |
| Visualizations | ❌ | ❌ | ✅ |
| Advanced search | ✅ | ✅ | ❌ |
| Best for | Exploration | Transformations | Visualization |

## Use Cases

1. **Log Analysis**: Explore application logs with filtering and search
2. **Event Data**: Investigate time-series events and patterns
3. **Data Profiling**: Understand data structure and statistics
4. **Interactive Debugging**: Filter and search through debug data
5. **Data Quality**: Identify missing values and data patterns

## Implementation Notes

### Backend
- Built on `UIElement` base class
- Uses `TableManager` for data operations
- Supports all data frame types (Pandas, Polars, Ibis, PyArrow, DuckDB)
- Efficient column statistics calculation

### Frontend
- React + TypeScript implementation
- Reuses `DataTable` component for display
- Custom field explorer panel
- Integrated with marimo's plugin system

## Future Enhancements

Potential additions:
- Time-based filtering for temporal data
- Aggregation builder
- Pattern detection
- Export filtered results
- Save/load explorer configurations
- Column type inference improvements
