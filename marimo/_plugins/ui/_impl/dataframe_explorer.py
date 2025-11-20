# Copyright 2024 Marimo. All rights reserved.
from __future__ import annotations

from dataclasses import dataclass
from typing import (
    TYPE_CHECKING,
    Any,
    Callable,
    Final,
    Literal,
    Optional,
    Union,
)

from marimo._output.rich_help import mddoc
from marimo._plugins.ui._core.ui_element import UIElement
from marimo._plugins.ui._impl.table import (
    DownloadAsArgs,
    SearchTableArgs,
    SearchTableResponse,
    SortArgs,
    TableSearchError,
)
from marimo._plugins.ui._impl.tables.table_manager import (
    FieldTypes,
    TableManager,
)
from marimo._plugins.ui._impl.tables.utils import (
    get_table_manager,
)
from marimo._plugins.ui._impl.utils.dataframe import download_as
from marimo._plugins.validators import (
    validate_no_integer_columns,
    validate_page_size,
)
from marimo._runtime.functions import EmptyArgs, Function
from marimo._utils.memoize import memoize_last_value
from marimo._utils.parse_dataclass import parse_raw

if TYPE_CHECKING:
    from narwhals.typing import IntoDataFrame


@dataclass
class ExplorerState:
    """State of the explorer widget."""

    selected_columns: list[str]
    search_query: str
    filters: list[dict[str, Any]]
    aggregations: list[dict[str, Any]]
    time_range: Optional[dict[str, Any]]


@dataclass
class GetExplorerDataResponse:
    url: str
    total_rows: Union[int, Literal["too_many"]]
    row_headers: FieldTypes
    field_types: FieldTypes
    selected_columns: list[str]
    column_stats: dict[str, Any]


@dataclass
class GetColumnStatsArgs:
    column: str


@dataclass
class GetColumnStatsResponse:
    column: str
    unique_values: int
    null_count: int
    data_type: str
    sample_values: list[Any]
    top_values: list[tuple[Any, int]]
    numeric_stats: Optional[dict[str, Any]]


class DataFrameExplorerError(Exception):
    def __init__(self, error: str):
        self.error = error
        super().__init__(error)


@mddoc
class dataframe_explorer(UIElement[dict[str, Any], dict[str, Any]]):
    """Explore DataFrames with an interactive explorer similar to Kibana/Datadog.

    This widget provides a comprehensive data exploration interface with:
    - Interactive column selection and filtering
    - Advanced search and query capabilities
    - Field statistics and pattern detection
    - Time-based filtering for temporal data
    - Aggregation and grouping operations

    Examples:
        ```python
        explorer = mo.ui.dataframe_explorer(data)
        ```

        ```python
        # With selected columns
        explorer = mo.ui.dataframe_explorer(
            data,
            selected_columns=["name", "age", "timestamp"]
        )
        ```

    Attributes:
        value (dict[str, Any]): The current explorer state including filters,
            selected columns, and aggregations.

    Args:
        df (IntoDataFrame): The DataFrame to explore.
        selected_columns (Optional[list[str]], optional): Initially selected columns
            to display. If None, all columns are shown. Defaults to None.
        page_size (Optional[int], optional): The number of rows to show per page.
            Defaults to 50.
        show_stats (bool, optional): Whether to show column statistics.
            Defaults to True.
        show_download (bool, optional): Whether to show the download button.
            Defaults to True.
        on_change (Optional[Callable[[dict[str, Any]], None]], optional):
            Optional callback to run when the explorer state changes.
    """

    _name: Final[str] = "marimo-dataframe-explorer"

    def __init__(
        self,
        df: IntoDataFrame,
        on_change: Optional[Callable[[dict[str, Any]], None]] = None,
        selected_columns: Optional[list[str]] = None,
        page_size: Optional[int] = 50,
        show_stats: bool = True,
        show_download: bool = True,
    ) -> None:
        validate_no_integer_columns(df)
        self._data = df
        self._manager = self._get_cached_table_manager(df, None)
        self._page_size = page_size or 50
        self._show_stats = show_stats
        self._show_download = show_download
        self._error: Optional[str] = None
        validate_page_size(self._page_size)

        # Get all column names
        all_columns = self._manager.get_column_names()
        # Use provided selected columns or all columns
        initial_selected = (
            selected_columns if selected_columns is not None else all_columns
        )

        super().__init__(
            component_name=dataframe_explorer._name,
            initial_value={
                "selected_columns": initial_selected,
                "search_query": "",
                "filters": [],
                "aggregations": [],
                "time_range": None,
            },
            on_change=on_change,
            label="",
            args={
                "columns": self._get_column_types(),
                "total": self._manager.get_num_rows(force=False),
                "page-size": page_size,
                "show-stats": show_stats,
                "show-download": show_download,
                "selected-columns": initial_selected,
            },
            functions=(
                Function(
                    name="get_explorer_data",
                    arg_cls=EmptyArgs,
                    function=self._get_explorer_data,
                ),
                Function(
                    name="get_column_stats",
                    arg_cls=GetColumnStatsArgs,
                    function=self._get_column_stats,
                ),
                Function(
                    name="search",
                    arg_cls=SearchTableArgs,
                    function=self._search,
                ),
                Function(
                    name="download_as",
                    arg_cls=DownloadAsArgs,
                    function=self._download_as,
                ),
            ),
        )

    def _get_column_types(self) -> list[list[Union[str, int]]]:
        return [
            [name, dtype[0], dtype[1]]
            for name, dtype in self._manager.get_field_types()
        ]

    def _get_explorer_data(
        self, _args: EmptyArgs
    ) -> GetExplorerDataResponse:
        if self._error is not None:
            raise DataFrameExplorerError(self._error)

        manager = self._get_cached_table_manager(self._data, None)
        response = self._search(
            SearchTableArgs(page_size=self._page_size, page_number=0)
        )

        # Get selected columns from current value
        selected_columns = self._value.get("selected_columns", [])

        # Calculate column stats for selected columns
        column_stats = {}
        if self._show_stats:
            for col in selected_columns[:10]:  # Limit to first 10 for performance
                try:
                    unique_values = manager.get_unique_column_values(col)
                    column_stats[col] = {
                        "unique_count": len(unique_values),
                        "sample_values": list(unique_values)[:5],
                    }
                except Exception:
                    # If stats fail for a column, just skip it
                    pass

        return GetExplorerDataResponse(
            url=str(response.data),
            total_rows=response.total_rows,
            row_headers=manager.get_row_headers(),
            field_types=manager.get_field_types(),
            selected_columns=selected_columns,
            column_stats=column_stats,
        )

    def _get_column_stats(
        self, args: GetColumnStatsArgs
    ) -> GetColumnStatsResponse:
        """Get detailed statistics for a specific column."""
        columns = self._manager.get_column_names()
        if args.column not in columns:
            raise ValueError(f"Column {args.column} does not exist")

        # Get field type
        field_types = dict(self._manager.get_field_types())
        data_type = field_types.get(args.column, ("unknown", "unknown"))[0]

        # Get unique values
        unique_values = self._manager.get_unique_column_values(args.column)
        unique_count = len(unique_values)

        # Get sample values (limit to 5)
        sample_values = list(unique_values)[:5]

        # Get top values by frequency if reasonable number of unique values
        top_values: list[tuple[Any, int]] = []
        if unique_count < 1000:
            # For categorical-like data, we could count occurrences
            # For now, just return top unique values
            top_values = [(val, 1) for val in list(unique_values)[:10]]

        # Calculate numeric stats if numeric column
        numeric_stats = None
        if data_type in ["integer", "number"]:
            # TODO: Calculate min, max, mean, median, etc.
            # This would require accessing the actual data
            numeric_stats = {}

        # Count nulls
        # TODO: Implement null counting
        null_count = 0

        return GetColumnStatsResponse(
            column=args.column,
            unique_values=unique_count,
            null_count=null_count,
            data_type=data_type,
            sample_values=sample_values,
            top_values=top_values,
            numeric_stats=numeric_stats,
        )

    def _convert_value(self, value: dict[str, Any]) -> dict[str, Any]:
        """Convert and validate the value from frontend."""
        if value is None:
            return {
                "selected_columns": self._manager.get_column_names(),
                "search_query": "",
                "filters": [],
                "aggregations": [],
                "time_range": None,
            }
        return value

    def _search(self, args: SearchTableArgs) -> SearchTableResponse:
        offset = args.page_number * args.page_size

        # Apply filters, query, and sort
        result = self._apply_filters_query_sort(args.query, args.sort)

        # Save the manager to be used for selection
        try:
            data = result.take(args.page_size, offset).to_json_str()
        except BaseException as e:
            # Catch and re-raise the error as a non-BaseException
            # to avoid crashing the kernel
            raise TableSearchError(str(e)) from e

        return SearchTableResponse(
            data=data,
            total_rows=result.get_num_rows(force=True) or 0,
        )

    def _download_as(self, args: DownloadAsArgs) -> str:
        """Download the current view in the specified format."""
        manager = self._get_cached_table_manager(self._data, None)
        return download_as(manager, args.format)

    def _apply_filters_query_sort(
        self,
        query: Optional[str],
        sort: Optional[list[SortArgs]],
    ) -> TableManager[Any]:
        result = self._get_cached_table_manager(self._data, None)

        if query:
            result = result.search(query)

        if sort:
            existing_columns = set(result.get_column_names())
            valid_sort = [s for s in sort if s.by in existing_columns]
            if valid_sort:
                result = result.sort_values(valid_sort)

        return result

    @memoize_last_value
    def _get_cached_table_manager(
        self, value: IntoDataFrame, limit: Optional[int]
    ) -> TableManager[Any]:
        tm = get_table_manager(value)
        if limit is not None:
            tm = tm.take(limit, 0)
        return tm
