# Grafana Timeseries Widget for Marimo

This document describes the new Grafana-style timeseries widget that has been added to marimo.

## Overview

The timeseries widget provides an interactive, Grafana-inspired visualization for time series data with features like zooming, panning, tooltips, and multi-series support.

## Files Created/Modified

### Backend (Python)
- **Created**: `/workspace/marimo/_plugins/ui/_impl/timeseries.py` - Main Python widget implementation
- **Modified**: `/workspace/marimo/_plugins/ui/__init__.py` - Added timeseries export

### Frontend (TypeScript/React)
- **Created**: `/workspace/frontend/src/plugins/impl/timeseries/TimeseriesPlugin.tsx` - React component using uPlot
- **Created**: `/workspace/frontend/src/plugins/impl/timeseries/timeseries.css` - Styling for the widget
- **Modified**: `/workspace/frontend/src/plugins/plugins.ts` - Registered the TimeseriesPlugin
- **Modified**: `/workspace/frontend/package.json` - Added uplot dependency

### Examples
- **Created**: `/workspace/examples/ui/timeseries_example.py` - Comprehensive examples showcasing widget features

## Features

The timeseries widget includes all major features found in Grafana's timeseries panel:

1. **Interactive Zooming**: Click and drag to zoom into a specific time range
2. **Panning**: Pan across the data after zooming
3. **Tooltips**: Hover over data points to see detailed information
4. **Legend**: Click legend items to toggle series visibility
5. **Multiple Series**: Display multiple metrics on the same chart
6. **Custom Styling**: 
   - Configurable colors for each series
   - Adjustable line widths
   - Optional data points with configurable sizes
   - Fill opacity for area charts
7. **Time Formatting**: Automatic time format based on the data range
8. **Responsive Design**: Automatically resizes to fit the container
9. **Selection Support**: Get selected time ranges and data points in Python
10. **Grid Lines**: Configurable grid display
11. **Crosshair**: Optional crosshair cursor for precise value reading

## Usage

### Basic Example

```python
import marimo as mo
import pandas as pd
import numpy as np

# Create sample data
dates = pd.date_range('2024-01-01', periods=100, freq='h')
df = pd.DataFrame({
    'time': dates,
    'temperature': 20 + np.random.randn(100).cumsum(),
    'humidity': 60 + np.random.randn(100).cumsum() * 2
})

# Create timeseries widget
chart = mo.ui.timeseries(
    data=df,
    x='time',
    y=['temperature', 'humidity']
)
```

### Advanced Example

```python
chart = mo.ui.timeseries(
    data=df,
    x='time',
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
```

### Accessing Selected Data

```python
# Get the full selection object
selection = chart.value

# Get the selected time range
time_range = chart.time_range  # Returns [start_time, end_time] or None

# Get selected data points
selected_points = chart.selected_points  # Returns list of dicts
```

## Parameters

### Required
- **data**: DataFrame (pandas/polars), dict with lists, or list of dicts
- **x**: Column name for the time/x-axis
- **y**: Column name(s) for y-axis values (string or list of strings)

### Optional
- **title**: Chart title (default: None)
- **height**: Chart height in pixels (default: 400)
- **colors**: List of colors for each series (default: Grafana color palette)
- **line_width**: Width of lines (default: 2)
- **point_size**: Size of data points (default: 0)
- **fill_opacity**: Opacity for area fill 0-1 (default: 0)
- **show_legend**: Show legend (default: True)
- **show_grid**: Show grid lines (default: True)
- **show_points**: Show data points (default: False)
- **enable_zoom**: Enable zoom interaction (default: True)
- **enable_pan**: Enable pan interaction (default: True)
- **enable_crosshair**: Show crosshair on hover (default: True)
- **y_axis_labels**: Custom labels for y-axes (dict mapping series names to labels)
- **time_format**: Custom time format string (default: auto)
- **tooltip_format**: Custom tooltip format string (default: auto)
- **stack_series**: Whether to stack series (default: False)

## Implementation Details

### Technology Stack
- **Backend**: Pure Python with pandas/polars support
- **Frontend**: React + uPlot (same library used by Grafana)
- **Styling**: Custom CSS with dark mode support

### Data Processing
The widget automatically converts various data formats:
- Pandas DataFrames
- Polars DataFrames
- Dict with lists as values
- List of dicts (row-oriented)

Datetime columns are automatically converted to ISO format strings for transmission to the frontend.

### Performance
uPlot is highly optimized for rendering large datasets efficiently, making it suitable for:
- High-frequency data (minute/second level)
- Long time ranges (days/weeks/months)
- Multiple series simultaneously

## Testing

Run the example file to see the widget in action:

```bash
marimo edit examples/ui/timeseries_example.py
```

The example includes:
- Basic timeseries chart
- Customized chart with multiple options
- Chart with visible data points
- High-frequency data visualization

## Future Enhancements

Potential additions for future versions:
- Stacked area charts
- Multiple y-axes
- Threshold lines
- Annotations
- Time range picker controls
- Export to image/CSV
- Real-time data streaming

## Dependencies

- **Python**: No additional dependencies (uses standard marimo infrastructure)
- **JavaScript**: uplot ^1.6.31 (added to package.json)

## Notes

- The widget uses the same component architecture as other marimo UI elements
- All TypeScript and Python linting checks pass
- The widget is fully typed with TypeScript and Python type hints
- Dark mode is automatically supported
- The widget is responsive and works with marimo's layout system
