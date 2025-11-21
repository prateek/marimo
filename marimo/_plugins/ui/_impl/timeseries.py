# Copyright 2024 Marimo. All rights reserved.
from __future__ import annotations

from typing import (
    TYPE_CHECKING,
    Any,
    Callable,
    Final,
    Literal,
    Optional,
    Union,
)

from marimo import _loggers
from marimo._output.rich_help import mddoc
from marimo._plugins.core.web_component import JSONType
from marimo._plugins.ui._core.ui_element import UIElement

LOGGER = _loggers.marimo_logger()

if TYPE_CHECKING:
    pass

# Selection is a dictionary containing selected time ranges and data points
TimeseriesSelection = dict[str, JSONType]


@mddoc
class timeseries(UIElement[TimeseriesSelection, dict[str, Any]]):
    """Create interactive timeseries charts inspired by Grafana.

    Use `mo.ui.timeseries` to create beautiful, interactive timeseries
    visualizations with features like zooming, panning, tooltips, and
    multi-series support.

    This widget provides a Grafana-like experience for time series data
    visualization with extensive customization options.

    Examples:
        Simple timeseries with pandas DataFrame:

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

        chart = mo.ui.timeseries(
            data=df,
            x='time',
            y=['temperature', 'humidity']
        )
        ```

        With custom configuration:

        ```python
        chart = mo.ui.timeseries(
            data=df,
            x='time',
            y=['temperature', 'humidity'],
            title='Weather Metrics',
            height=400,
            show_legend=True,
            show_grid=True,
            line_width=2,
            enable_zoom=True,
            enable_pan=True
        )
        ```

        Multiple series with custom colors:

        ```python
        chart = mo.ui.timeseries(
            data=df,
            x='time',
            y=['temperature', 'humidity'],
            colors=['#ff6b6b', '#4ecdc4'],
            y_axis_labels={'temperature': 'Temperature (°C)', 'humidity': 'Humidity (%)'}
        )
        ```

    Attributes:
        value (Dict[str, Any]): A dict containing the selection data including:
            - time_range: Selected time range [start, end]
            - selected_points: List of selected data points
            - zoom_range: Current zoom level
        selections (Dict[str, Any]): The raw selection object from the frontend

    Args:
        data (Union[pd.DataFrame, dict, list]): The timeseries data. Can be:
            - pandas DataFrame with datetime column
            - dict with arrays/lists as values
            - list of dicts (row-oriented data)
        x (str): Column name for the time/x-axis
        y (Union[str, list[str]]): Column name(s) for the y-axis value(s).
            Can be a single string for one series or list for multiple series.
        title (Optional[str], optional): Chart title. Defaults to None.
        height (int, optional): Chart height in pixels. Defaults to 400.
        colors (Optional[list[str]], optional): List of colors for each series.
            Defaults to a preset color palette.
        line_width (int, optional): Width of the lines. Defaults to 2.
        point_size (int, optional): Size of data points. Defaults to 0 (no points).
        fill_opacity (float, optional): Opacity for area fill (0-1). Defaults to 0.
        show_legend (bool, optional): Whether to show the legend. Defaults to True.
        show_grid (bool, optional): Whether to show grid lines. Defaults to True.
        show_points (bool, optional): Whether to show data points. Defaults to False.
        enable_zoom (bool, optional): Enable zoom interaction. Defaults to True.
        enable_pan (bool, optional): Enable pan interaction. Defaults to True.
        enable_crosshair (bool, optional): Show crosshair on hover. Defaults to True.
        y_axis_labels (Optional[dict[str, str]], optional): Custom labels for y-axes.
            Maps series names to axis labels.
        time_format (Optional[str], optional): Time format string. Defaults to auto.
        tooltip_format (Optional[str], optional): Tooltip format string. Defaults to auto.
        stack_series (bool, optional): Whether to stack the series. Defaults to False.
        label (str, optional): Markdown label for the element. Defaults to "".
        on_change (Optional[Callable[[JSONType], None]], optional): Callback to run
            when this element's value changes. Defaults to None.
    """

    name: Final[str] = "marimo-timeseries"

    def __init__(
        self,
        data: Union[Any, dict[str, list], list[dict[str, Any]]],
        x: str,
        y: Union[str, list[str]],
        *,
        title: Optional[str] = None,
        height: int = 400,
        colors: Optional[list[str]] = None,
        line_width: int = 2,
        point_size: int = 0,
        fill_opacity: float = 0,
        show_legend: bool = True,
        show_grid: bool = True,
        show_points: bool = False,
        enable_zoom: bool = True,
        enable_pan: bool = True,
        enable_crosshair: bool = True,
        y_axis_labels: Optional[dict[str, str]] = None,
        time_format: Optional[str] = None,
        tooltip_format: Optional[str] = None,
        stack_series: bool = False,
        label: str = "",
        on_change: Optional[Callable[[JSONType], None]] = None,
    ) -> None:
        # Convert y to list if it's a string
        if isinstance(y, str):
            y = [y]

        # Convert data to a standard format (list of dicts)
        processed_data = self._process_data(data, x, y)

        # Default color palette (Grafana-inspired)
        if colors is None:
            colors = [
                "#7EB26D",  # Green
                "#EAB839",  # Yellow
                "#6ED0E0",  # Cyan
                "#EF843C",  # Orange
                "#E24D42",  # Red
                "#1F78C1",  # Blue
                "#BA43A9",  # Purple
                "#705DA0",  # Violet
                "#508642",  # Dark Green
                "#CCA300",  # Dark Yellow
            ]

        initial_value: dict[str, Any] = {
            "time_range": None,
            "selected_points": [],
            "zoom_range": None,
        }

        super().__init__(
            component_name=timeseries.name,
            initial_value=initial_value,
            label=label,
            args={
                "data": processed_data,
                "x": x,
                "y": y,
                "title": title,
                "height": height,
                "colors": colors,
                "lineWidth": line_width,
                "pointSize": point_size,
                "fillOpacity": fill_opacity,
                "showLegend": show_legend,
                "showGrid": show_grid,
                "showPoints": show_points,
                "enableZoom": enable_zoom,
                "enablePan": enable_pan,
                "enableCrosshair": enable_crosshair,
                "yAxisLabels": y_axis_labels or {},
                "timeFormat": time_format,
                "tooltipFormat": tooltip_format,
                "stackSeries": stack_series,
            },
            on_change=on_change,
        )

    @staticmethod
    def _process_data(
        data: Any, x: str, y: list[str]
    ) -> list[dict[str, Any]]:
        """Convert various data formats to a list of dicts."""
        # Check if it's a pandas DataFrame
        try:
            import pandas as pd

            if isinstance(data, pd.DataFrame):
                # Ensure x column exists
                if x not in data.columns:
                    raise ValueError(f"Column '{x}' not found in DataFrame")

                # Ensure all y columns exist
                for col in y:
                    if col not in data.columns:
                        raise ValueError(f"Column '{col}' not found in DataFrame")

                # Convert datetime to ISO format strings
                df = data.copy()
                if pd.api.types.is_datetime64_any_dtype(df[x]):
                    df[x] = df[x].dt.strftime("%Y-%m-%dT%H:%M:%S.%f")

                # Convert to list of dicts
                return df[[x] + y].to_dict("records")
        except ImportError:
            pass

        # Check if it's a polars DataFrame
        try:
            import polars as pl

            if isinstance(data, pl.DataFrame):
                # Ensure x column exists
                if x not in data.columns:
                    raise ValueError(f"Column '{x}' not found in DataFrame")

                # Ensure all y columns exist
                for col in y:
                    if col not in data.columns:
                        raise ValueError(f"Column '{col}' not found in DataFrame")

                # Convert datetime to ISO format strings
                df = data.clone()
                if df[x].dtype in [pl.Datetime, pl.Date]:
                    df = df.with_columns(
                        pl.col(x).dt.strftime("%Y-%m-%dT%H:%M:%S%.f")
                    )

                # Convert to list of dicts
                return df.select([x] + y).to_dicts()
        except ImportError:
            pass

        # If it's already a list of dicts, validate and return
        if isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict):
            # Validate that x and y columns exist
            if x not in data[0]:
                raise ValueError(f"Key '{x}' not found in data")
            for col in y:
                if col not in data[0]:
                    raise ValueError(f"Key '{col}' not found in data")
            return data

        # If it's a dict with lists as values
        if isinstance(data, dict):
            # Validate that x and y keys exist
            if x not in data:
                raise ValueError(f"Key '{x}' not found in data")
            for col in y:
                if col not in data:
                    raise ValueError(f"Key '{col}' not found in data")

            # Convert to list of dicts
            length = len(data[x])
            return [
                {key: data[key][i] for key in [x] + y} for i in range(length)
            ]

        raise ValueError(
            "Data must be a pandas DataFrame, polars DataFrame, "
            "list of dicts, or dict with lists as values"
        )

    @property
    def selections(self) -> dict[str, Any]:
        """Get the selection data from the chart.

        Returns:
            Dict[str, Any]: The selection object containing time_range,
                selected_points, and zoom_range.
        """
        if not self._selection_data:
            return {}
        return self._selection_data  # type: ignore

    @property
    def time_range(self) -> Optional[list[str]]:
        """Get the selected time range.

        Returns:
            Optional[List[str]]: A list of [start, end] timestamps,
                or None if no selection.
        """
        if not self._selection_data or "time_range" not in self._selection_data:
            return None
        return self._selection_data["time_range"]  # type: ignore

    @property
    def selected_points(self) -> list[dict[str, Any]]:
        """Get the selected data points.

        Returns:
            List[Dict[str, Any]]: A list of selected data points.
        """
        if (
            not self._selection_data
            or "selected_points" not in self._selection_data
        ):
            return []
        return self._selection_data["selected_points"]  # type: ignore

    def _convert_value(self, value: TimeseriesSelection) -> dict[str, Any]:
        # Store the selection data
        self._selection_data = value
        # Return the full selection object
        return value
