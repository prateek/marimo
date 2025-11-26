from __future__ import annotations

import datetime as dt

import pytest

pytest.importorskip("pandas")
import pandas as pd

from marimo._plugins.ui._impl.grafana_timeseries import grafana_time_series


def _sample_dataframe() -> pd.DataFrame:
    base = dt.datetime(2024, 1, 1, tzinfo=dt.timezone.utc)
    timestamps = [base + dt.timedelta(minutes=i) for i in range(5)]
    return pd.DataFrame(
        {
            "ts": timestamps,
            "cpu": [10, 20, 30, 40, 50],
            "errors": [0, 1, 0, 1, 0],
        }
    )


def test_builds_frame_from_dataframe() -> None:
    df = _sample_dataframe()
    widget = grafana_time_series(df, time_field="ts")

    frames = widget._component_args["frames"]
    assert len(frames) == 1
    fields = frames[0]["fields"]
    assert fields[0]["type"] == "time"
    assert fields[1]["type"] == "number"
    assert fields[2]["type"] == "number"
    assert len(fields[0]["values"]) == len(df)


def test_auto_detects_time_field() -> None:
    df = _sample_dataframe().rename(columns={"ts": "timestamp"})
    widget = grafana_time_series(df)
    frames = widget._component_args["frames"]
    assert frames[0]["fields"][0]["name"] == "timestamp"


def test_invalid_value_field_raises() -> None:
    df = pd.DataFrame({"ts": pd.date_range("2024-01-01", periods=3), "label": ["a", "b", "c"]})
    with pytest.raises(ValueError, match="numeric value columns"):
        grafana_time_series(df, value_fields=["label"])


def test_panel_options_merge() -> None:
    df = _sample_dataframe()
    widget = grafana_time_series(
        df,
        time_field="ts",
        panel_options={"legend": {"displayMode": "table"}},
        legend={"placement": "right"},
        time_zone="UTC",
    )
    options = widget._component_args["panelOptions"]
    assert options["legend"]["displayMode"] == "table"
    assert options["legend"]["placement"] == "right"
    assert options["timezone"] == ["UTC"]


def test_resolves_time_range_from_user_input() -> None:
    df = _sample_dataframe()
    start = df["ts"].iloc[1]
    end = df["ts"].iloc[3]
    widget = grafana_time_series(df, time_range=(start, end))
    resolved = widget._component_args["timeRange"]
    assert pytest.approx(resolved["from"]) == start.timestamp() * 1000
    assert pytest.approx(resolved["to"]) == end.timestamp() * 1000
    assert widget._args.initial_value["timeRange"] == [
        resolved["from"],
        resolved["to"],
    ]


def test_convert_value_passthrough() -> None:
    df = _sample_dataframe()
    widget = grafana_time_series(df)
    payload = {"timeRange": [1, 2], "legendEvent": {"field": "cpu", "mode": "select"}}
    assert widget._convert_value(payload) == payload
