"""DataFrame explorer widget."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, time, timedelta
from typing import Any, Callable, Final, Optional, Sequence, Union

import narwhals.stable.v2 as nw

from marimo import _loggers
from marimo._output.rich_help import mddoc
from marimo._plugins.ui._core.ui_element import UIElement
from marimo._plugins.ui._impl.dataframes.dataframe import GetDataFrameResponse
from marimo._plugins.ui._impl.dataframes.transforms.apply import (
    apply_transforms_to_df,
)
from marimo._plugins.ui._impl.dataframes.transforms.types import (
    Condition,
    DataFrameType,
    FilterRowsTransform,
    TransformType,
)
from marimo._plugins.ui._impl.table import (
    DownloadAsArgs,
    SearchTableArgs,
    SearchTableResponse,
    SortArgs,
    TableSearchError,
)
from marimo._plugins.ui._impl.tables.table_manager import TableManager
from marimo._plugins.ui._impl.tables.utils import get_table_manager
from marimo._plugins.ui._impl.utils.dataframe import download_as
from marimo._plugins.validators import (
    validate_no_integer_columns,
    validate_page_size,
)
from marimo._runtime.functions import EmptyArgs, Function
from marimo._utils.memoize import memoize_last_value
from marimo._utils.narwhals_utils import (
    is_narwhals_lazyframe,
    unwrap_py_scalar,
)
from marimo._utils.parse_dataclass import parse_raw

LOGGER = _loggers.marimo_logger()

FacetData = dict[str, list[dict[str, Any]]]


@dataclass
class ExplorerTimeRange:
    start: Optional[str] = None
    end: Optional[str] = None
    preset: Optional[str] = None


@dataclass
class ExplorerState:
    search: Optional[str] = None
    filters: list[Condition] = field(default_factory=list)
    time_range: Optional[ExplorerTimeRange] = None
    bucket_seconds: Optional[int] = None


@dataclass
class HistogramBucket:
    start: Optional[str]
    end: Optional[str]
    count: int


@dataclass
class TimeBounds:
    start: Optional[str]
    end: Optional[str]


@dataclass
class ExplorerOverview:
    table: GetDataFrameResponse
    histogram: list[HistogramBucket]
    time_bounds: Optional[TimeBounds]
    facets: FacetData


DEFAULT_BUCKET_SECONDS = 3600
TARGET_BUCKET_COUNT = 60
FACET_LIMIT = 6
MIN_BUCKET_SECONDS = 1


@mddoc
class dataframe_explorer(UIElement[dict[str, Any], DataFrameType]):
    """Explore event-style dataframes with timelines and quick filters.

    This widget combines a dataframe, a time histogram, and categorical facets,
    similar to log/event explorers in Kibana or Datadog.

    Examples:
        ```python
        viewer = mo.ui.dataframe_explorer(
            logs_df,
            timestamp="timestamp",
            facets=["service", "status"],
        )
        viewer
        ```

    Args:
        df (DataFrameType): The dataframe to explore.
        timestamp (str, optional): Name of the temporal column used for the
            timeline. If omitted, timeline controls are disabled.
        facets (Sequence[str], optional): Columns to expose as categorical facet
            filters.
        on_change (Callable[[DataFrameType], None], optional): Callback invoked
            whenever the filtered dataframe changes.
        page_size (int, optional): Rows per page in the embedded table.
        limit (int, optional): Maximum rows to materialize from lazy backends.
        show_download (bool, optional): Whether to show the download button.
        initial_time_range (tuple, optional): Tuple of (start, end) datetimes
            for the initial time filter. Only applied when `timestamp` is set.
        default_bucket_seconds (int, optional): Initial histogram bucket size.
    """

    _name: Final[str] = "marimo-dataframe-explorer"

    def __init__(
        self,
        df: DataFrameType,
        *,
        timestamp: Optional[str] = None,
        facets: Optional[Sequence[str]] = None,
        on_change: Optional[Callable[[DataFrameType], None]] = None,
        page_size: Optional[int] = 25,
        limit: Optional[int] = None,
        show_download: bool = True,
        initial_time_range: Optional[
            tuple[Optional[Union[str, datetime, date]], Optional[Union[str, datetime, date]]]
        ] = None,
        default_bucket_seconds: Optional[int] = None,
    ) -> None:
        validate_no_integer_columns(df)
        self._data = df
        self._limit = limit
        self._page_size = page_size or 25
        self._show_download = show_download
        self._timestamp_column = timestamp
        self._facet_columns = list(facets or [])
        self._facet_limit = FACET_LIMIT
        self._state_manager: Optional[TableManager[Any]] = None
        self._searched_manager: Optional[TableManager[Any]] = None

        validate_page_size(self._page_size)

        if self._timestamp_column and not self._has_column(df, self._timestamp_column):
            raise ValueError(
                f"Timestamp column '{self._timestamp_column}' does not exist."
            )

        self._facet_columns = [
            column
            for column in self._facet_columns
            if self._has_column(df, column)
        ]

        nw_df = nw.from_native(df, pass_through=False)
        self._was_lazy = is_narwhals_lazyframe(nw_df)

        self._default_state = ExplorerState(
            search=None,
            filters=[],
            time_range=self._coerce_time_range(initial_time_range)
            if self._timestamp_column
            else None,
            bucket_seconds=self._coerce_bucket_seconds(default_bucket_seconds),
        )
        self._last_state = self._default_state

        self._base_manager = self._get_cached_table_manager(df, self._limit)

        super().__init__(
            component_name=dataframe_explorer._name,
            initial_value=self._state_to_json(self._default_state),
            on_change=on_change,
            label="",
            args={
                "columns": self._get_column_types(),
                "page-size": self._page_size,
                "show-download": show_download,
                "timestamp-column": self._timestamp_column,
                "facet-columns": self._facet_columns,
                "total": self._base_manager.get_num_rows(force=False),
            },
            functions=(
                Function(
                    name="get_overview",
                    arg_cls=EmptyArgs,
                    function=self._get_overview,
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
            for name, dtype in self._base_manager.get_field_types()
        ]

    def _get_overview(self, _args: EmptyArgs) -> ExplorerOverview:
        manager = self._ensure_state_manager()
        table_snapshot = self._build_table_snapshot(manager)
        histogram = self._build_histogram(manager)
        facets = self._build_facets(manager)
        time_bounds = self._compute_time_bounds(manager)
        return ExplorerOverview(
            table=table_snapshot,
            histogram=histogram,
            time_bounds=time_bounds,
            facets=facets,
        )

    def _convert_value(self, value: Optional[dict[str, Any]]) -> DataFrameType:
        state = self._parse_state(value) if value is not None else self._default_state
        state = self._normalize_state(state)
        self._last_state = state
        manager = self._compute_state_manager(state)
        self._state_manager = manager
        self._searched_manager = manager
        return self._manager_to_native_dataframe(manager)

    def _parse_state(self, state: dict[str, Any]) -> ExplorerState:
        try:
            return parse_raw(state, ExplorerState)
        except Exception as exc:
            LOGGER.warning(
                "Failed to parse dataframe explorer state, resetting: %s", exc
            )
            return self._default_state

    def _normalize_state(self, state: ExplorerState) -> ExplorerState:
        bucket = (
            state.bucket_seconds
            if state.bucket_seconds and state.bucket_seconds >= MIN_BUCKET_SECONDS
            else self._default_state.bucket_seconds
        )
        return ExplorerState(
            search=(state.search or None),
            filters=list(state.filters or []),
            time_range=state.time_range,
            bucket_seconds=bucket or DEFAULT_BUCKET_SECONDS,
        )

    def _build_table_snapshot(
        self, manager: TableManager[Any]
    ) -> GetDataFrameResponse:
        response = self._search(
            SearchTableArgs(page_size=self._page_size, page_number=0)
        )
        return GetDataFrameResponse(
            url=str(response.data),
            total_rows=response.total_rows,
            row_headers=manager.get_row_headers(),
            field_types=manager.get_field_types(),
            python_code=None,
            sql_code=None,
        )

    def _build_histogram(
        self, manager: TableManager[Any]
    ) -> list[HistogramBucket]:
        if not self._timestamp_column:
            return []

        bucket_seconds = self._last_state.bucket_seconds or DEFAULT_BUCKET_SECONDS
        bucket_seconds = max(bucket_seconds, MIN_BUCKET_SECONDS)
        frame = manager.data

        try:
            # Use lazy operations when available
            data = frame if is_narwhals_lazyframe(frame) else frame.lazy()
            bucket_expr = nw.col(self._timestamp_column).dt.floor(
                self._bucket_interval_string(bucket_seconds)
            )
            result = (
                data.group_by(bucket_expr.alias("_bucket_start"))
                .agg(nw.len().alias("count"))
                .sort("_bucket_start")
                .collect()
            )
            buckets: list[HistogramBucket] = []
            for row in result.rows(named=True):
                start_value = unwrap_py_scalar(row["_bucket_start"])
                count_value = unwrap_py_scalar(row["count"])
                end_value = self._add_seconds(start_value, bucket_seconds)
                buckets.append(
                    HistogramBucket(
                        start=_to_iso_string(start_value),
                        end=_to_iso_string(end_value),
                        count=int(count_value),
                    )
                )
            return buckets
        except Exception as exc:
            LOGGER.debug("Failed to build histogram: %s", exc)
            return []

    def _build_facets(self, manager: TableManager[Any]) -> FacetData:
        facets: FacetData = {}
        for column in self._facet_columns:
            try:
                values = manager.calculate_top_k_rows(column, self._facet_limit)
            except Exception as exc:
                LOGGER.debug("Failed to calculate facet %s: %s", column, exc)
                continue

            facets[column] = [
                {
                    "value": _json_safe_value(value),
                    "label": _facet_label(value),
                    "count": int(count),
                }
                for value, count in values
                if count > 0
            ]
        return facets

    def _compute_state_manager(self, state: ExplorerState) -> TableManager[Any]:
        df = self._data
        conditions = self._state_conditions(state)
        if conditions:
            df = apply_transforms_to_df(
                df,
                FilterRowsTransform(
                    type=TransformType.FILTER_ROWS,
                    operation="keep_rows",
                    where=conditions,
                ),
            )
        manager = self._get_cached_table_manager(df, self._limit)
        if state.search:
            manager = manager.search(state.search)
        return manager

    def _ensure_state_manager(self) -> TableManager[Any]:
        if self._state_manager is None:
            self._state_manager = self._compute_state_manager(self._last_state)
        return self._state_manager

    def _search(self, args: SearchTableArgs) -> SearchTableResponse:
        manager = self._ensure_state_manager()
        offset = args.page_number * args.page_size

        result = self._apply_dynamic_filters(manager, args.filters, args.query, args.sort)
        self._searched_manager = result

        try:
            data = result.take(args.page_size, offset).to_json_str()
        except BaseException as exc:  # noqa: BLE001
            raise TableSearchError(str(exc)) from exc

        total_rows = result.get_num_rows(force=True) or 0
        return SearchTableResponse(
            data=data,
            total_rows=total_rows,
        )

    def _apply_dynamic_filters(
        self,
        manager: TableManager[Any],
        filters: Optional[list[Condition]],
        query: Optional[str],
        sort: Optional[list[SortArgs]],
    ) -> TableManager[Any]:
        result = manager

        if filters:
            existing_columns = set(result.get_column_names())
            valid_filters = [
                condition
                for condition in filters
                if condition.column_id in existing_columns
            ]
            if valid_filters:
                data = apply_transforms_to_df(
                    result.data,
                    FilterRowsTransform(
                        type=TransformType.FILTER_ROWS,
                        operation="keep_rows",
                        where=valid_filters,
                    ),
                )
                result = get_table_manager(data)

        if query:
            result = result.search(query)

        if sort:
            existing_columns = set(result.get_column_names())
            valid_sort = [s for s in sort if s.by in existing_columns]
            if valid_sort:
                result = result.sort_values(valid_sort)

        return result

    def _download_as(self, args: DownloadAsArgs) -> str:
        df_manager = self._get_cached_table_manager(self._value, self._limit)
        return download_as(df_manager, args.format)

    def _manager_to_native_dataframe(
        self, manager: TableManager[Any]
    ) -> DataFrameType:
        data = manager.data
        if is_narwhals_lazyframe(data):
            if self._was_lazy:
                return data.to_native()
            return data.collect().to_native()  # type: ignore[no-any-return]
        return data.to_native()  # type: ignore[no-any-return]

    def _state_conditions(self, state: ExplorerState) -> list[Condition]:
        conditions: list[Condition] = list(state.filters or [])
        if (
            self._timestamp_column
            and state.time_range
            and (state.time_range.start or state.time_range.end)
        ):
            if state.time_range.start:
                conditions.append(
                    Condition(
                        column_id=self._timestamp_column,
                        operator=">=",
                        value=state.time_range.start,
                    )
                )
            if state.time_range.end:
                conditions.append(
                    Condition(
                        column_id=self._timestamp_column,
                        operator="<=",
                        value=state.time_range.end,
                    )
                )
        return conditions

    def _compute_time_bounds(
        self, manager: TableManager[Any]
    ) -> Optional[TimeBounds]:
        if not self._timestamp_column:
            return None
        try:
            data = manager.data
            lazy = data if is_narwhals_lazyframe(data) else data.lazy()
            stats = (
                lazy.select(
                    nw.col(self._timestamp_column).min().alias("min"),
                    nw.col(self._timestamp_column).max().alias("max"),
                )
                .collect()
                .rows(named=True)[0]
            )
            start = unwrap_py_scalar(stats["min"])
            end = unwrap_py_scalar(stats["max"])
            if start is None or end is None:
                return None
            return TimeBounds(
                start=_to_iso_string(start),
                end=_to_iso_string(end),
            )
        except Exception as exc:
            LOGGER.debug("Failed to compute time bounds: %s", exc)
            return None

    def _state_to_json(self, state: ExplorerState) -> dict[str, Any]:
        raw = asdict(state)
        # Condition dataclasses convert tuples, convert back to lists for JSON
        filters = []
        for condition in raw.get("filters", []):
            value = condition.get("value")
            if isinstance(value, tuple):
                condition["value"] = list(value)
            filters.append(condition)
        raw["filters"] = filters
        return raw

    def _coerce_time_range(
        self,
        initial: Optional[
            tuple[Optional[Union[str, datetime, date]], Optional[Union[str, datetime, date]]]
        ],
    ) -> Optional[ExplorerTimeRange]:
        if not initial:
            return None
        start, end = initial
        serialized_start = _to_iso_string(start) if start else None
        serialized_end = _to_iso_string(end) if end else None
        if serialized_start or serialized_end:
            return ExplorerTimeRange(start=serialized_start, end=serialized_end)
        return None

    def _coerce_bucket_seconds(
        self, bucket_seconds: Optional[int]
    ) -> int:
        if bucket_seconds and bucket_seconds >= MIN_BUCKET_SECONDS:
            return bucket_seconds

        # Derive from timestamp spread if possible
        if not self._timestamp_column:
            return DEFAULT_BUCKET_SECONDS
        bounds = self._compute_time_bounds(self._base_manager)
        if not bounds or not bounds.start or not bounds.end:
            return DEFAULT_BUCKET_SECONDS
        try:
            start_dt = datetime.fromisoformat(bounds.start)
            end_dt = datetime.fromisoformat(bounds.end)
        except ValueError:
            return DEFAULT_BUCKET_SECONDS
        total_seconds = max(
            (end_dt - start_dt).total_seconds(),
            float(MIN_BUCKET_SECONDS),
        )
        if total_seconds <= 0:
            return DEFAULT_BUCKET_SECONDS
        bucket = max(
            MIN_BUCKET_SECONDS,
            int(math.ceil(total_seconds / TARGET_BUCKET_COUNT)),
        )
        return self._nearest_bucket(bucket)

    def _nearest_bucket(self, bucket: int) -> int:
        bucket_options = [
            1,
            5,
            15,
            30,
            60,
            120,
            300,
            600,
            900,
            1800,
            3600,
            7200,
            14400,
            28800,
            86400,
            604800,
        ]
        for option in bucket_options:
            if bucket <= option:
                return option
        return bucket_options[-1]

    def _bucket_interval_string(self, seconds: int) -> str:
        if seconds % 3600 == 0:
            hours = seconds // 3600
            return f"{hours}h"
        if seconds % 60 == 0:
            minutes = seconds // 60
            return f"{minutes}m"
        return f"{seconds}s"

    def _add_seconds(self, value: Any, seconds: int) -> Any:
        delta = timedelta(seconds=seconds)
        if isinstance(value, datetime):
            return value + delta
        if isinstance(value, date):
            return value + delta
        if isinstance(value, time):
            dummy = datetime.combine(date.today(), value)
            return (dummy + delta).time()
        return value

    def _has_column(self, df: DataFrameType, column: str) -> bool:
        manager = self._get_cached_table_manager(df, None)
        return column in manager.get_column_names()

    @memoize_last_value
    def _get_cached_table_manager(
        self, value: DataFrameType, limit: Optional[int]
    ) -> TableManager[Any]:
        tm = get_table_manager(value)
        if limit is not None:
            tm = tm.take(limit, 0)
        return tm


def _to_iso_string(value: Union[str, datetime, date, time, None]) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, str):
        return value
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, time):
        return value.isoformat()
    return str(value)


def _json_safe_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    return str(value)


def _facet_label(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    return str(value)
