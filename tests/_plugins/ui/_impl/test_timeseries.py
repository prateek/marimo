# Copyright 2024 Marimo. All rights reserved.
from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import pytest

from marimo._plugins.ui._impl.timeseries import timeseries


def test_timeseries_basic() -> None:
    """Test creating a basic timeseries widget."""
    dates = pd.date_range(start="2024-01-01", periods=10, freq="D")
    df = pd.DataFrame(
        {
            "time": dates,
            "value": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
        }
    )

    ts = timeseries(df, x="time", y="value")

    assert ts is not None
    assert ts.value == {}
    assert ts.time_range is None
    assert ts.selected_points == []


def test_timeseries_multiple_series() -> None:
    """Test creating a timeseries widget with multiple series."""
    dates = pd.date_range(start="2024-01-01", periods=10, freq="D")
    df = pd.DataFrame(
        {
            "time": dates,
            "temperature": np.random.randn(10).cumsum() + 20,
            "humidity": np.random.randn(10).cumsum() + 50,
        }
    )

    ts = timeseries(df, x="time", y=["temperature", "humidity"])

    assert ts is not None
    assert "data" in ts._component_args
    assert len(ts._component_args["data"]["series"]) == 2


def test_timeseries_default_columns() -> None:
    """Test timeseries widget with default column selection."""
    dates = pd.date_range(start="2024-01-01", periods=10, freq="D")
    df = pd.DataFrame(
        {
            "time": dates,
            "value1": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
            "value2": [10, 9, 8, 7, 6, 5, 4, 3, 2, 1],
        }
    )

    ts = timeseries(df, x="time")

    assert ts is not None
    assert len(ts._component_args["data"]["series"]) == 2


def test_timeseries_modes() -> None:
    """Test different visualization modes."""
    dates = pd.date_range(start="2024-01-01", periods=10, freq="D")
    df = pd.DataFrame(
        {
            "time": dates,
            "value": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
        }
    )

    for mode in ["lines", "bars", "points", "area", "stacked_area"]:
        ts = timeseries(df, x="time", y="value", mode=mode)
        assert ts._component_args["mode"] == mode


def test_timeseries_interpolation() -> None:
    """Test different interpolation modes."""
    dates = pd.date_range(start="2024-01-01", periods=10, freq="D")
    df = pd.DataFrame(
        {
            "time": dates,
            "value": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
        }
    )

    for interp in ["linear", "smooth", "stepBefore", "stepAfter"]:
        ts = timeseries(df, x="time", y="value", interpolation=interp)
        assert ts._component_args["interpolation"] == interp


def test_timeseries_thresholds() -> None:
    """Test timeseries widget with thresholds."""
    dates = pd.date_range(start="2024-01-01", periods=10, freq="D")
    df = pd.DataFrame(
        {
            "time": dates,
            "value": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
        }
    )

    ts = timeseries(
        df,
        x="time",
        y="value",
        thresholds=[5.0, 8.0],
        threshold_colors=["#FF0000", "#00FF00"],
    )

    assert ts._component_args["thresholds"] == [5.0, 8.0]
    assert ts._component_args["thresholdColors"] == ["#FF0000", "#00FF00"]


def test_timeseries_configuration() -> None:
    """Test various configuration options."""
    dates = pd.date_range(start="2024-01-01", periods=10, freq="D")
    df = pd.DataFrame(
        {
            "time": dates,
            "value": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
        }
    )

    ts = timeseries(
        df,
        x="time",
        y="value",
        show_legend=False,
        show_grid=False,
        show_points=True,
        fill_opacity=0.5,
        line_width=2,
        point_size=6,
        height=500,
        y_axis_label="Temperature (°C)",
        x_axis_label="Date",
    )

    assert ts._component_args["showLegend"] is False
    assert ts._component_args["showGrid"] is False
    assert ts._component_args["showPoints"] is True
    assert ts._component_args["fillOpacity"] == 0.5
    assert ts._component_args["lineWidth"] == 2
    assert ts._component_args["pointSize"] == 6
    assert ts._component_args["height"] == 500
    assert ts._component_args["yAxisLabel"] == "Temperature (°C)"
    assert ts._component_args["xAxisLabel"] == "Date"


def test_timeseries_invalid_column() -> None:
    """Test that invalid column names raise errors."""
    dates = pd.date_range(start="2024-01-01", periods=10, freq="D")
    df = pd.DataFrame(
        {
            "time": dates,
            "value": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
        }
    )

    with pytest.raises(ValueError, match="Column 'invalid' not found"):
        timeseries(df, x="invalid", y="value")

    with pytest.raises(ValueError, match="Column 'invalid' not found"):
        timeseries(df, x="time", y="invalid")


def test_timeseries_no_value_columns() -> None:
    """Test that missing value columns raise errors."""
    dates = pd.date_range(start="2024-01-01", periods=10, freq="D")
    df = pd.DataFrame({"time": dates})

    with pytest.raises(ValueError, match="No value columns specified"):
        timeseries(df, x="time", y=[])


def test_timeseries_with_numeric_time() -> None:
    """Test timeseries widget with numeric time values."""
    df = pd.DataFrame(
        {
            "time": [1000, 2000, 3000, 4000, 5000],
            "value": [1, 2, 3, 4, 5],
        }
    )

    ts = timeseries(df, x="time", y="value")

    assert ts is not None
    assert len(ts._component_args["data"]["time"]) == 5


def test_timeseries_with_nulls() -> None:
    """Test timeseries widget with null values."""
    dates = pd.date_range(start="2024-01-01", periods=10, freq="D")
    df = pd.DataFrame(
        {
            "time": dates,
            "value": [1, 2, None, 4, 5, None, 7, 8, 9, 10],
        }
    )

    ts = timeseries(df, x="time", y="value")

    assert ts is not None
    # Check that nulls are preserved in the data
    data = ts._component_args["data"]["series"][0]["data"]
    assert data[2] is None
    assert data[5] is None
