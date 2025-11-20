from __future__ import annotations

import pandas as pd
import pytest

from marimo._dependencies.dependencies import DependencyManager
from marimo._plugins import ui
from marimo._runtime.functions import EmptyArgs


@pytest.fixture()
def sample_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "timestamp": pd.date_range(
                "2024-01-01T00:00:00", periods=6, freq="H"
            ),
            "level": ["info", "error", "info", "warning", "error", "info"],
            "service": ["api", "api", "worker", "worker", "api", "api"],
            "value": [1, 2, 3, 4, 5, 6],
        }
    )


@pytest.mark.skipif(
    not DependencyManager.pandas.has(),
    reason="pandas not installed",
)
class TestDataFrameExplorer:
    def test_initial_state_matches_dataframe(self, sample_df: pd.DataFrame) -> None:
        explorer = ui.dataframe_explorer(
            sample_df,
            timestamp="timestamp",
            facets=["service", "level"],
        )

        assert set(explorer._component_args["facet-columns"]) == {"service", "level"}
        assert explorer._component_args["timestamp-column"] == "timestamp"
        assert explorer.value.equals(sample_df)

    def test_filters_apply_to_value(self, sample_df: pd.DataFrame) -> None:
        explorer = ui.dataframe_explorer(
            sample_df,
            timestamp="timestamp",
            facets=["service"],
        )

        state = {
            "search": None,
            "filters": [
                {"column_id": "level", "operator": "==", "value": "error"},
            ],
            "time_range": None,
            "bucket_seconds": 3600,
        }

        filtered = explorer._convert_value(state)
        assert len(filtered) == 2
        assert set(filtered["level"]) == {"error"}

    def test_overview_has_histogram_and_facets(
        self, sample_df: pd.DataFrame
    ) -> None:
        explorer = ui.dataframe_explorer(
            sample_df,
            timestamp="timestamp",
            facets=["service"],
            default_bucket_seconds=3600,
        )

        overview = explorer._get_overview(EmptyArgs())
        # Histogram should have at least one bucket
        assert overview.histogram
        total_count = sum(bucket.count for bucket in overview.histogram)
        assert total_count == len(sample_df)

        # Facets should include service counts
        assert "service" in overview.facets
        values = {entry["label"]: entry["count"] for entry in overview.facets["service"]}
        assert values["api"] == 4
        assert values["worker"] == 2
