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

import narwhals.stable.v2 as nw
from narwhals.typing import IntoDataFrame

from marimo import _loggers
from marimo._dependencies.dependencies import DependencyManager
from marimo._output.rich_help import mddoc
from marimo._plugins.core.web_component import JSONType
from marimo._plugins.ui._core.ui_element import UIElement
from marimo._utils.narwhals_utils import assert_can_narwhalify

LOGGER = _loggers.marimo_logger()

if TYPE_CHECKING:
    import pandas as pd

# Selection is a dictionary of the form:
# {
#   "timeRange": [start_time, end_time],
#   "selectedPoints": [{"time": timestamp, "value": value, "series": name}],
# }
TimeseriesSelection = dict[str, JSONType]

# Visualization mode
VisualizationMode = Literal["lines", "bars", "points", "area", "stacked_area"]

# Line interpolation mode
InterpolationMode = Literal["linear", "smooth", "stepBefore", "stepAfter"]


@mddoc
class timeseries(UIElement[TimeseriesSelection, TimeseriesSelection]):
    """Create a Grafana-style timeseries panel widget.

    This widget provides a comprehensive timeseries visualization with features
    similar to Grafana's timeseries panel, including:
    - Multiple series support
    - Zoom and pan
    - Interactive tooltips
    - Configurable visualization modes (lines, bars, points, area, stacked)
    - Legend with series toggling
    - Axis configuration
    - Grid lines
    - Thresholds and annotations

    Examples:
        ```python
        import pandas as pd
        import marimo as mo
        from datetime import datetime, timedelta

        # Create sample timeseries data
        dates = pd.date_range(start='2024-01-01', periods=100, freq='D')
        df = pd.DataFrame({
            'time': dates,
            'temperature': np.random.randn(100).cumsum() + 20,
            'humidity': np.random.randn(100).cumsum() + 50,
        })

        # Create timeseries widget
        ts = mo.ui.timeseries(
            df,
            x='time',
            y=['temperature', 'humidity'],
            mode='lines',
        )
        ```

        ```python
        # Access selected time range
        if ts.value and 'timeRange' in ts.value:
            start, end = ts.value['timeRange']
            print(f"Selected range: {start} to {end}")
        ```

    Attributes:
        value (Dict[str, Any]): A dict containing:
            - timeRange: [start_time, end_time] if a time range is selected
            - selectedPoints: List of selected points with time, value, and series

    Args:
        data: DataFrame with timeseries data. Must have a time column and one or more value columns.
        x: Name of the time column. Defaults to 'time'.
        y: Name(s) of the value column(s). Can be a string or list of strings. Defaults to all columns except x.
        mode: Visualization mode. One of 'lines', 'bars', 'points', 'area', 'stacked_area'. Defaults to 'lines'.
        interpolation: Line interpolation mode. One of 'linear', 'smooth', 'stepBefore', 'stepAfter'. Defaults to 'linear'.
        show_legend: Whether to show the legend. Defaults to True.
        show_grid: Whether to show grid lines. Defaults to True.
        show_points: Whether to show points on lines. Defaults to False.
        fill_opacity: Fill opacity for area/stacked modes (0-1). Defaults to 0.1.
        line_width: Line width in pixels. Defaults to 1.
        point_size: Point size in pixels. Defaults to 4.
        height: Chart height in pixels. Defaults to 400.
        y_axis_label: Label for the Y axis. Defaults to ''.
        x_axis_label: Label for the X axis. Defaults to ''.
        thresholds: List of threshold values to display as horizontal lines. Defaults to [].
        threshold_colors: Colors for thresholds (hex codes). Defaults to ['#E24D42', '#FADE2A', '#73BF69'].
        label: Markdown label for the element. Defaults to "".
        on_change: Callback to run when this element's value changes. Defaults to None.
    """

    name: Final[str] = "marimo-timeseries"

    def __init__(
        self,
        data: IntoDataFrame,
        *,
        x: str = "time",
        y: Optional[Union[str, list[str]]] = None,
        mode: VisualizationMode = "lines",
        interpolation: InterpolationMode = "linear",
        show_legend: bool = True,
        show_grid: bool = True,
        show_points: bool = False,
        fill_opacity: float = 0.1,
        line_width: int = 1,
        point_size: int = 4,
        height: int = 400,
        y_axis_label: str = "",
        x_axis_label: str = "",
        thresholds: Optional[list[float]] = None,
        threshold_colors: Optional[list[str]] = None,
        label: str = "",
        on_change: Optional[Callable[[TimeseriesSelection], None]] = None,
    ) -> None:
        assert_can_narwhalify(data, "timeseries")

        df = nw.from_native(data, strict=False)

        # Validate x column exists
        if x not in df.columns:
            raise ValueError(f"Column '{x}' not found in data")

        # Determine y columns
        if y is None:
            y_cols = [col for col in df.columns if col != x]
        elif isinstance(y, str):
            y_cols = [y]
        else:
            y_cols = y

        if not y_cols:
            raise ValueError("No value columns specified")

        # Validate y columns exist
        for col in y_cols:
            if col not in df.columns:
                raise ValueError(f"Column '{col}' not found in data")

        # Convert to pandas for easier manipulation
        native_df = df.to_native(as_frame=True)
        if TYPE_CHECKING:
            import pandas as pd

            native_df = cast("pd.DataFrame", native_df)

        # Sort by time column
        native_df = native_df.sort_values(by=x)

        # Extract time and value data
        time_data = native_df[x].tolist()
        # Convert timestamps to ISO strings if they're datetime-like
        time_data = [
            (
                t.isoformat()
                if hasattr(t, "isoformat")
                else str(t)
                if hasattr(t, "timestamp")
                else t
            )
            for t in time_data
        ]

        series_data = []
        for col in y_cols:
            values = native_df[col].tolist()
            # Convert to float, handling NaN
            values = [
                float(v) if v is not None and not (isinstance(v, float) and (v != v)) else None
                for v in values
            ]
            series_data.append({"name": col, "data": values})

        # Prepare chart data
        chart_data = {
            "time": time_data,
            "series": series_data,
        }

        # Default thresholds
        if thresholds is None:
            thresholds = []
        if threshold_colors is None:
            threshold_colors = ["#E24D42", "#FADE2A", "#73BF69"]

        initial_value: TimeseriesSelection = {}

        super().__init__(
            component_name=timeseries.name,
            initial_value=initial_value,
            label=label,
            args={
                "data": chart_data,
                "mode": mode,
                "interpolation": interpolation,
                "showLegend": show_legend,
                "showGrid": show_grid,
                "showPoints": show_points,
                "fillOpacity": fill_opacity,
                "lineWidth": line_width,
                "pointSize": point_size,
                "height": height,
                "yAxisLabel": y_axis_label,
                "xAxisLabel": x_axis_label,
                "thresholds": thresholds,
                "thresholdColors": threshold_colors,
            },
            on_change=on_change,
        )

    def _convert_value(self, value: TimeseriesSelection) -> TimeseriesSelection:
        return value

    @property
    def time_range(self) -> Optional[list[Any]]:
        """Get the selected time range.

        Returns:
            Optional[List[Any]]: A list [start_time, end_time] if a time range is selected,
                None otherwise.
        """
        if not self._value:
            return None
        return self._value.get("timeRange")  # type: ignore

    @property
    def selected_points(self) -> list[dict[str, Any]]:
        """Get the selected points from the chart.

        Returns:
            List[Dict[str, Any]]: A list of dictionaries containing time, value, and series
                for each selected point. Returns an empty list if no points are selected.
        """
        if not self._value:
            return []
        return self._value.get("selectedPoints", [])  # type: ignore
