# Copyright 2024 Marimo. All rights reserved.
from __future__ import annotations

import json
from typing import (
    TYPE_CHECKING,
    Any,
    Callable,
    Final,
    Literal,
    Optional,
    Union,
    cast,
)

from marimo import _loggers
from marimo._output.rich_help import mddoc
from marimo._plugins.core.web_component import JSONType
from marimo._plugins.ui._core.ui_element import UIElement

LOGGER = _loggers.marimo_logger()

if TYPE_CHECKING:
    import pandas as pd

# Selection is a dictionary of the form:
# {
#   "timeRange": [start_time, end_time],
#   "points": [
#     {
#       "time": timestamp,
#       "value": value,
#       "series": series_name,
#     }
#   ],
#   "indices": int[],
# }
TimeseriesSelection = dict[str, JSONType]


@mddoc
class timeseries(UIElement[TimeseriesSelection, list[dict[str, Any]]]):
    """Make interactive timeseries charts similar to Grafana's timeseries panel.

    Use `mo.ui.timeseries` to create interactive timeseries visualizations with
    features like zoom, pan, tooltips, legends, and more.

    **Features:**
    - Multiple series support
    - Interactive zoom and pan
    - Tooltips with data point information
    - Configurable line styles, markers, and fill areas
    - Stacking support
    - Threshold/alert lines
    - Unit formatting
    - Legend with series visibility toggles

    Examples:
        ```python
        import marimo as mo
        import pandas as pd
        import numpy as np
        from datetime import datetime, timedelta

        # Create sample timeseries data
        dates = pd.date_range(start='2024-01-01', periods=100, freq='D')
        data = {
            'time': dates,
            'temperature': np.random.randn(100).cumsum() + 20,
            'humidity': np.random.randn(100).cumsum() + 50,
        }
        df = pd.DataFrame(data)

        chart = mo.ui.timeseries(
            data=df,
            x='time',
            y=['temperature', 'humidity'],
            title='Weather Data'
        )
        ```

        ```python
        # With custom styling
        chart = mo.ui.timeseries(
            data=df,
            x='time',
            y=['temperature', 'humidity'],
            line_styles={'temperature': 'solid', 'humidity': 'dashed'},
            fill_areas={'temperature': True},
            show_markers=True,
        )
        ```

    Attributes:
        value (List[Dict[str, Any]]): Selected data points from the chart.
        timeRange (List[float]): Selected time range [start, end] in milliseconds.
        points (List[Dict[str, Any]]): Selected individual data points.

    Args:
        data: DataFrame or dict with timeseries data. If DataFrame, must have
            a time column and one or more value columns. If dict, should have
            'time' key and series keys.
        x: Column name for the time axis (default: 'time').
        y: Column name(s) for the value axis. Can be a string, list of strings,
            or dict mapping series names to column names.
        title: Chart title. Defaults to None.
        x_label: Label for the x-axis. Defaults to None.
        y_label: Label for the y-axis. Defaults to None.
        width: Chart width in pixels. Defaults to None (auto).
        height: Chart height in pixels. Defaults to 400.
        line_styles: Dict mapping series names to line styles.
            Options: 'solid', 'dashed', 'dotted', 'dashdot'.
            Defaults to 'solid' for all series.
        line_widths: Dict mapping series names to line widths (pixels).
            Defaults to 2 for all series.
        show_markers: Whether to show markers on data points.
            Can be a bool (all series) or dict mapping series names to bool.
            Defaults to False.
        marker_sizes: Dict mapping series names to marker sizes (pixels).
            Defaults to 6 for all series.
        fill_areas: Whether to fill areas under lines.
            Can be a bool (all series) or dict mapping series names to bool.
            Defaults to False.
        stacking: Stacking mode. Options: None, 'normal', 'percent'.
            Defaults to None.
        colors: Dict mapping series names to colors (hex codes or color names).
            Defaults to automatic color palette.
        show_legend: Whether to show the legend. Defaults to True.
        legend_position: Legend position. Options: 'top', 'bottom', 'left', 'right'.
            Defaults to 'bottom'.
        show_grid: Whether to show grid lines. Defaults to True.
        thresholds: List of threshold lines. Each threshold is a dict with:
            - 'value': threshold value (required)
            - 'color': line color (optional, default: 'red')
            - 'line_style': line style (optional, default: 'dashed')
            - 'label': threshold label (optional)
        y_unit: Unit for y-axis values (e.g., '°C', 'ms', 'bytes').
            Used for formatting tooltips and axis labels.
        y_decimals: Number of decimal places for y-axis values. Defaults to 2.
        time_format: Format for time axis. Options: 'auto', 'iso', 'relative'.
            Defaults to 'auto'.
        label: Markdown label for the element. Defaults to "".
        on_change: Optional callback to run when this element's value changes.
            Defaults to None.
    """

    name: Final[str] = "marimo-timeseries"

    def __init__(
        self,
        data: Union["pd.DataFrame", dict[str, Any]],
        x: str = "time",
        y: Union[str, list[str], dict[str, str]] = "value",
        *,
        title: Optional[str] = None,
        x_label: Optional[str] = None,
        y_label: Optional[str] = None,
        width: Optional[int] = None,
        height: int = 400,
        line_styles: Optional[dict[str, Literal["solid", "dashed", "dotted", "dashdot"]]] = None,
        line_widths: Optional[dict[str, int]] = None,
        show_markers: Union[bool, dict[str, bool]] = False,
        marker_sizes: Optional[dict[str, int]] = None,
        fill_areas: Union[bool, dict[str, bool]] = False,
        stacking: Optional[Literal["normal", "percent"]] = None,
        colors: Optional[dict[str, str]] = None,
        show_legend: bool = True,
        legend_position: Literal["top", "bottom", "left", "right"] = "bottom",
        show_grid: bool = True,
        thresholds: Optional[list[dict[str, Any]]] = None,
        y_unit: Optional[str] = None,
        y_decimals: int = 2,
        time_format: Literal["auto", "iso", "relative"] = "auto",
        label: str = "",
        on_change: Optional[Callable[[JSONType], None]] = None,
    ) -> None:
        # Convert data to a standardized format
        processed_data = self._process_data(data, x, y)

        initial_value: dict[str, Any] = {}
        self._selection_data: dict[str, Any] = {}

        super().__init__(
            component_name=timeseries.name,
            initial_value=initial_value,
            label=label,
            args={
                "data": processed_data,
                "config": {
                    "title": title,
                    "xLabel": x_label,
                    "yLabel": y_label,
                    "width": width,
                    "height": height,
                    "lineStyles": line_styles or {},
                    "lineWidths": line_widths or {},
                    "showMarkers": show_markers,
                    "markerSizes": marker_sizes or {},
                    "fillAreas": fill_areas,
                    "stacking": stacking,
                    "colors": colors or {},
                    "showLegend": show_legend,
                    "legendPosition": legend_position,
                    "showGrid": show_grid,
                    "thresholds": thresholds or [],
                    "yUnit": y_unit,
                    "yDecimals": y_decimals,
                    "timeFormat": time_format,
                },
            },
            on_change=on_change,
        )

    def _process_data(
        self,
        data: Union["pd.DataFrame", dict[str, Any]],
        x: str,
        y: Union[str, list[str], dict[str, str]],
    ) -> dict[str, Any]:
        """Process input data into a standardized format for the frontend."""
        try:
            import pandas as pd
        except ImportError:
            raise ImportError(
                "pandas is required for mo.ui.timeseries. "
                "Install it with: pip install pandas"
            )

        if isinstance(data, pd.DataFrame):
            # Extract time column
            if x not in data.columns:
                raise ValueError(f"Column '{x}' not found in DataFrame")
            times = data[x].tolist()

            # Convert times to timestamps (milliseconds since epoch)
            if hasattr(data[x].dtype, "tz"):
                # Timezone-aware datetime
                times_ms = [
                    int(pd.Timestamp(t).timestamp() * 1000) for t in times
                ]
            else:
                times_ms = [
                    int(pd.Timestamp(t).timestamp() * 1000) for t in times
                ]

            # Extract series
            if isinstance(y, str):
                series_dict = {y: y}
            elif isinstance(y, list):
                series_dict = {name: name for name in y}
            elif isinstance(y, dict):
                series_dict = y
            else:
                raise ValueError(
                    "y must be a string, list of strings, or dict mapping "
                    "series names to column names"
                )

            # Build series data
            series_data: dict[str, list[float]] = {}
            for series_name, col_name in series_dict.items():
                if col_name not in data.columns:
                    raise ValueError(
                        f"Column '{col_name}' not found in DataFrame"
                    )
                series_data[series_name] = data[col_name].tolist()

            return {
                "time": times_ms,
                "series": series_data,
            }

        elif isinstance(data, dict):
            # Assume dict format: {'time': [...], 'series1': [...], ...}
            if "time" not in data:
                raise ValueError("Dict data must have a 'time' key")

            times = data["time"]
            # Convert to milliseconds if needed
            if isinstance(times[0], str):
                times_ms = [
                    int(pd.Timestamp(t).timestamp() * 1000) for t in times
                ]
            elif isinstance(times[0], (int, float)):
                # Assume already in milliseconds, or convert from seconds
                if max(times) < 1e12:  # Likely in seconds
                    times_ms = [int(t * 1000) for t in times]
                else:
                    times_ms = [int(t) for t in times]
            else:
                times_ms = [
                    int(pd.Timestamp(t).timestamp() * 1000) for t in times
                ]

            # Extract series (all keys except 'time')
            series_data = {
                k: v for k, v in data.items() if k != "time"
            }

            return {
                "time": times_ms,
                "series": series_data,
            }
        else:
            raise ValueError(
                "data must be a pandas DataFrame or dict with 'time' key"
            )

    @property
    def timeRange(self) -> list[float]:
        """Get the selected time range.

        Returns:
            List[float]: A list [start, end] in milliseconds since epoch.
                Returns empty list if no range is selected.
        """
        if not self._selection_data:
            return []
        if "timeRange" not in self._selection_data:
            return []
        return self._selection_data["timeRange"]  # type: ignore

    @property
    def points(self) -> list[dict[str, Any]]:
        """Get the selected data points.

        Returns:
            List[Dict[str, Any]]: A list of dictionaries containing the data
                for each selected point. Returns empty list if no points are selected.
        """
        if not self._selection_data:
            return []
        if "points" not in self._selection_data:
            return []
        return self._selection_data["points"]  # type: ignore

    def _convert_value(self, value: TimeseriesSelection) -> Any:
        # Store the selection data
        self._selection_data = value
        # Default to returning the points
        return self.points
