from __future__ import annotations

import copy
import datetime as dt
import math
from collections.abc import Mapping, Sequence
from typing import Any, Callable, Final, TypedDict, Union

import narwhals.stable.v2 as nw
from narwhals.typing import IntoDataFrame

from marimo import _loggers
from marimo._dependencies.dependencies import DependencyManager
from marimo._plugins.core.web_component import JSONType
from marimo._plugins.ui._core.ui_element import UIElement
from marimo._utils.narwhals_utils import (
    can_narwhalify,
    is_narwhals_lazyframe,
    unwrap_py_scalar,
)

LOGGER = _loggers.marimo_logger()


class _GrafanaField(TypedDict, total=False):
    name: str
    type: str
    values: list[JSONType]
    labels: dict[str, str]
    config: dict[str, Any]


class _GrafanaFrame(TypedDict, total=False):
    name: str | None
    fields: list[_GrafanaField]
    length: int


RangePayload = TypedDict("RangePayload", {"from": float, "to": float})

GrafanaSelection = dict[str, Any]

TabularData = Union[
    IntoDataFrame,
    Sequence[Mapping[str, JSONType]],
    Mapping[str, Sequence[JSONType]],
    Sequence[JSONType],
]

_DEFAULT_LEGEND = {
    "showLegend": True,
    "placement": "bottom",
    "displayMode": "list",
    "calcs": ["lastNotNull"],
}

_DEFAULT_TOOLTIP = {
    "mode": "multi",
    "sort": "none",
}

_DEFAULT_HEIGHT: Final[int] = 360


class grafana_time_series(UIElement[GrafanaSelection, GrafanaSelection]):
    """Render Grafana's TimeSeries experience within marimo.

    Args:
        data: The data to visualize. Accepts pandas, polars, pyarrow dataframes,
            lists of dictionaries, dictionaries of columns, or a simple list of
            numeric values.
        time_field: Name of the column containing timestamps. If omitted the
            first datetime-like column is used.
        value_fields: Specific numeric columns to visualize. Defaults to every
            column except the time column.
        frame_name: Optional label for the exported Grafana dataframe.
        field_configs: Mapping of field name to Grafana graph field config.
        field_config_defaults: Config applied to every value field before
            per-field overrides.
        field_labels: Mapping of field name to Grafana labels dict.
        panel_options: Raw Grafana panel options dictionary.
        legend: Convenience override for panel legend options.
        tooltip: Convenience override for panel tooltip options.
        orientation: Grafana legend orientation override.
        time_compare: Grafana time comparison options.
        time_zone: Single timezone or list of timezones to render.
        time_range: Tuple of two datetimes/epochs or dict with from/to keys to
            seed the initial window.
        with_zoom_y: Enable shift-drag zooming across the Y axis.
        height: Explicit height in pixels for the chart surface.
        label: Markdown label for the element.
        on_change: Callback invoked with selection payloads.
    """

    name: Final[str] = "marimo-grafana-timeseries"

    def __init__(
        self,
        data: TabularData,
        *,
        time_field: str | None = None,
        value_fields: Sequence[str] | None = None,
        frame_name: str | None = None,
        field_configs: Mapping[str, Mapping[str, Any]] | None = None,
        field_config_defaults: Mapping[str, Any] | None = None,
        field_labels: Mapping[str, Mapping[str, str]] | None = None,
        panel_options: Mapping[str, Any] | None = None,
        legend: Mapping[str, Any] | None = None,
        tooltip: Mapping[str, Any] | None = None,
        orientation: str | None = None,
        time_compare: Mapping[str, Any] | None = None,
        time_zone: str | Sequence[str] | None = None,
        time_range: (
            Sequence[dt.datetime | dt.date | int | float]
            | Mapping[str, dt.datetime | dt.date | int | float]
            | None
        ) = None,
        with_zoom_y: bool = False,
        height: int | None = None,
        *,
        label: str = "",
        on_change: Callable[[GrafanaSelection], None] | None = None,
    ) -> None:
        resolved_columns, columnar_data = _coerce_columns(data)
        resolved_time_field = _resolve_time_field(
            resolved_columns, columnar_data, user_selection=time_field
        )

        resolved_value_fields = _resolve_value_fields(
            resolved_columns,
            resolved_time_field,
            columnar_data,
            value_fields,
        )

        frame = _build_frame(
            frame_name=frame_name,
            columns=resolved_columns,
            columnar_data=columnar_data,
            time_field=resolved_time_field,
            value_fields=resolved_value_fields,
            field_configs=field_configs or {},
            field_config_defaults=field_config_defaults or {},
            field_labels=field_labels or {},
        )

        derived_range = _derive_range(frame)
        resolved_range = _resolve_time_range(
            user_range=time_range, derived_range=derived_range
        )
        resolved_options = _build_panel_options(
            panel_options=panel_options or {},
            legend=legend,
            tooltip=tooltip,
            orientation=orientation,
            time_compare=time_compare,
            time_zone=time_zone,
        )

        args = {
            "frames": [frame],
            "panelOptions": resolved_options,
            "timeRange": resolved_range,
            "timeZone": resolved_options.get("timezone", ["browser"]),
            "withZoomY": with_zoom_y,
            "height": height or _DEFAULT_HEIGHT,
        }

        initial_selection: GrafanaSelection = {}
        if resolved_range is not None:
            initial_selection["timeRange"] = [
                resolved_range["from"],
                resolved_range["to"],
            ]

        super().__init__(
            component_name=self.name,
            initial_value=initial_selection,
            label=label,
            on_change=on_change,
            args=args,
        )

    def _convert_value(self, value: GrafanaSelection) -> GrafanaSelection:
        if not isinstance(value, dict):
            return {}
        return value


def _coerce_columns(
    data: TabularData,
) -> tuple[list[str], dict[str, list[Any]]]:
    if can_narwhalify(data, eager_only=False):
        df = nw.from_native(data, pass_through=False, eager_only=False)
        if is_narwhals_lazyframe(df):
            df = df.collect()
        columns = list(df.columns)
        columnar = {
            column: [
                unwrap_py_scalar(value) for value in df[column].to_list()  # type: ignore[index]
            ]
            for column in columns
        }
        return columns, columnar

    if isinstance(data, Mapping):
        columns = list(data.keys())
        columnar = {col: list(values) for col, values in data.items()}
        _validate_lengths(columnar)
        return columns, columnar

    if isinstance(data, Sequence) and not isinstance(
        data, (str, bytes, bytearray)
    ):
        if not data:
            raise ValueError("data sequence is empty.")
        first = data[0]
        if isinstance(first, Mapping):
            columns = sorted({key for row in data for key in row.keys()})
            columnar = {
                column: [
                    row.get(column) if isinstance(row, Mapping) else None
                    for row in data
                ]
                for column in columns
            }
            return columns, columnar
        if isinstance(first, Sequence) and not isinstance(
            first, (str, bytes, bytearray)
        ):
            raise TypeError(
                "Sequences of sequences are not supported; "
                "pass a dataframe or list of dictionaries."
            )
        column = "value"
        columnar = {column: list(data)}
        return [column], columnar

    raise TypeError(
        "Unsupported data type for grafana_time_series. "
        "Provide a dataframe, mapping of columns, or list of dicts."
    )


def _validate_lengths(columnar: dict[str, list[Any]]) -> None:
    lengths = {len(values) for values in columnar.values()}
    if len(lengths) > 1:
        raise ValueError(
            "All columns must share the same length for grafana_time_series."
        )


def _resolve_time_field(
    columns: list[str],
    columnar_data: dict[str, list[Any]],
    user_selection: str | None,
) -> str:
    if user_selection is not None:
        if user_selection not in columns:
            raise ValueError(
                f"time_field '{user_selection}' was not found in data."
            )
        return user_selection

    for column in columns:
        if _column_looks_temporal(columnar_data[column]):
            return column

    raise ValueError(
        "Could not infer a time axis. Provide `time_field` explicitly."
    )


def _resolve_value_fields(
    columns: list[str],
    time_field: str,
    columnar_data: dict[str, list[Any]],
    user_fields: Sequence[str] | None,
) -> list[str]:
    candidate_fields: list[str]
    if user_fields:
        missing = [field for field in user_fields if field not in columns]
        if missing:
            raise ValueError(
                f"value_fields {missing} were not found in data columns."
            )
        candidate_fields = list(user_fields)
    else:
        candidate_fields = [col for col in columns if col != time_field]

    if not candidate_fields:
        raise ValueError("At least one numeric value column is required.")

    numeric_fields: list[str] = []
    for field in candidate_fields:
        if _column_is_numeric(columnar_data[field]):
            numeric_fields.append(field)
        else:
            LOGGER.warning(
                "Skipping non-numeric field '%s' in grafana_time_series.",
                field,
            )

    if not numeric_fields:
        raise ValueError("No numeric value columns were found to plot.")

    return numeric_fields


def _column_looks_temporal(values: Sequence[Any]) -> bool:
    for value in values:
        if value is None:
            continue
        value = unwrap_py_scalar(value)
        if isinstance(value, (dt.datetime, dt.date)):
            return True
        if _is_numpy_datetime(value):
            return True
        if _is_pandas_timestamp(value):
            return True
        if isinstance(value, str):
            if _can_parse_datetime(value):
                return True
    return False


def _column_is_numeric(values: Sequence[Any]) -> bool:
    for value in values:
        if value is None:
            continue
        value = unwrap_py_scalar(value)
        if isinstance(value, bool):
            continue
        if isinstance(value, (int, float)):
            return True
        if _is_decimal(value):
            return True
        return False
    return True


def _build_frame(
    *,
    frame_name: str | None,
    columns: list[str],
    columnar_data: dict[str, list[Any]],
    time_field: str,
    value_fields: list[str],
    field_configs: Mapping[str, Mapping[str, Any]],
    field_config_defaults: Mapping[str, Any],
    field_labels: Mapping[str, Mapping[str, str]],
) -> _GrafanaFrame:
    length = max(len(values) for values in columnar_data.values())
    fields: list[_GrafanaField] = []

    for column in columns:
        base_values = columnar_data[column]
        sanitized_values = _pad_series(base_values, length)
        if column == time_field:
            values = [
                _to_epoch_ms(value) if value is not None else None
                for value in sanitized_values
            ]
            field = _build_field(
                name=column,
                field_type="time",
                values=values,
                field_configs=field_configs,
                field_config_defaults=field_config_defaults,
                field_labels=field_labels,
            )
            fields.append(field)
            continue

        if column not in value_fields:
            continue

        numeric_values = [
            _coerce_numeric(value) if value is not None else None
            for value in sanitized_values
        ]
        field = _build_field(
            name=column,
            field_type="number",
            values=numeric_values,
            field_configs=field_configs,
            field_config_defaults=field_config_defaults,
            field_labels=field_labels,
        )
        fields.append(field)

    return _GrafanaFrame(name=frame_name, fields=fields, length=length)


def _build_field(
    *,
    name: str,
    field_type: str,
    values: list[JSONType],
    field_configs: Mapping[str, Mapping[str, Any]],
    field_config_defaults: Mapping[str, Any],
    field_labels: Mapping[str, Mapping[str, str]],
) -> _GrafanaField:
    config = _merge_configs(
        field_config_defaults,
        field_configs.get(name, {}),
    )
    field: _GrafanaField = {
        "name": name,
        "type": field_type,
        "values": values,
    }
    if config:
        field["config"] = config
    labels = field_labels.get(name)
    if labels:
        field["labels"] = dict(labels)
    return field


def _merge_configs(
    defaults: Mapping[str, Any], overrides: Mapping[str, Any]
) -> dict[str, Any]:
    if not defaults and not overrides:
        return {}
    merged = copy.deepcopy(defaults)
    for key, value in overrides.items():
        if key == "custom" and key in merged:
            base_custom = merged.get("custom", {})
            merged["custom"] = {
                **base_custom,
                **copy.deepcopy(value),  # type: ignore[arg-type]
            }
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def _derive_range(frame: _GrafanaFrame) -> RangePayload | None:
    time_field = next(
        (field for field in frame["fields"] if field.get("type") == "time"),
        None,
    )
    if not time_field:
        return None
    numbers = [
        value
        for value in time_field.get("values", [])
        if isinstance(value, (int, float))
    ]
    if not numbers:
        return None
    return RangePayload(from=min(numbers), to=max(numbers))


def _resolve_time_range(
    user_range: (
        Sequence[dt.datetime | dt.date | int | float]
        | Mapping[str, dt.datetime | dt.date | int | float]
        | None
    ),
    derived_range: RangePayload | None,
) -> RangePayload | None:
    if user_range is None:
        return derived_range

    if isinstance(user_range, Mapping):
        start = _to_epoch_ms(user_range["from"])  # type: ignore[index]
        end = _to_epoch_ms(user_range["to"])  # type: ignore[index]
        return RangePayload(from=start, to=end)

    if (
        isinstance(user_range, Sequence)
        and len(user_range) == 2
        and not isinstance(user_range, (str, bytes, bytearray))
    ):
        start = _to_epoch_ms(user_range[0])
        end = _to_epoch_ms(user_range[1])
        return RangePayload(from=start, to=end)

    raise ValueError(
        "time_range must be a dict with 'from'/'to' or a 2-element sequence."
    )


def _build_panel_options(
    *,
    panel_options: Mapping[str, Any],
    legend: Mapping[str, Any] | None,
    tooltip: Mapping[str, Any] | None,
    orientation: str | None,
    time_compare: Mapping[str, Any] | None,
    time_zone: str | Sequence[str] | None,
) -> dict[str, Any]:
    options = copy.deepcopy(panel_options)

    resolved_legend = copy.deepcopy(_DEFAULT_LEGEND)
    if "legend" in options:
        resolved_legend.update(options["legend"])
    if legend:
        resolved_legend.update(legend)
    options["legend"] = resolved_legend

    resolved_tooltip = copy.deepcopy(_DEFAULT_TOOLTIP)
    if "tooltip" in options:
        resolved_tooltip.update(options["tooltip"])
    if tooltip:
        resolved_tooltip.update(tooltip)
    options["tooltip"] = resolved_tooltip

    if orientation is not None:
        options["orientation"] = orientation

    if time_compare is not None:
        options["timeCompare"] = dict(time_compare)

    timezone_values: list[str]
    if time_zone is None:
        existing = options.get("timezone")
        if isinstance(existing, list) and existing:
            timezone_values = existing
        else:
            timezone_values = ["browser"]
    elif isinstance(time_zone, str):
        timezone_values = [time_zone]
    else:
        timezone_values = list(time_zone)

    options["timezone"] = timezone_values
    return options


def _pad_series(series: Sequence[Any], length: int) -> list[Any]:
    result = list(series)
    if len(result) >= length:
        return result
    result.extend([None] * (length - len(result)))
    return result


def _to_epoch_ms(value: Any) -> float:
    if value is None:
        raise ValueError("Timestamp values cannot be None.")
    value = unwrap_py_scalar(value)
    if isinstance(value, dt.datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=dt.timezone.utc)
        else:
            value = value.astimezone(dt.timezone.utc)
        return value.timestamp() * 1000
    if isinstance(value, dt.date):
        return dt.datetime.combine(
            value, dt.time(), tzinfo=dt.timezone.utc
        ).timestamp() * 1000
    if _is_numpy_datetime(value):
        return float(value.astype("datetime64[ms]").astype("int64"))  # type: ignore[no-any-return,union-attr]
    if _is_pandas_timestamp(value):
        return value.to_pydatetime().timestamp() * 1000  # type: ignore[no-any-return]
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        parsed = dt.datetime.fromisoformat(
            value.replace("Z", "+00:00").replace("z", "+00:00")
        )
        return _to_epoch_ms(parsed)
    raise TypeError(f"Unsupported timestamp value: {type(value)}")


def _coerce_numeric(value: Any) -> float | None:
    if value is None:
        return None
    value = unwrap_py_scalar(value)
    if isinstance(value, bool):
        return float(int(value))
    if isinstance(value, (int, float)):
        if isinstance(value, float) and math.isnan(value):
            return None
        return float(value)
    if _is_decimal(value):
        return float(value)
    raise TypeError(
        "Value fields for grafana_time_series must be numeric. "
        f"Encountered {type(value)}."
    )


def _is_numpy_datetime(value: Any) -> bool:
    if not DependencyManager.numpy.imported():
        return False
    import numpy as np  # type: ignore[import]

    return isinstance(value, np.datetime64)


def _is_pandas_timestamp(value: Any) -> bool:
    if not DependencyManager.pandas.imported():
        return False
    import pandas as pd  # type: ignore[import]

    return isinstance(value, (pd.Timestamp, pd.Period))


def _is_decimal(value: Any) -> bool:
    try:
        from decimal import Decimal
    except ImportError:
        return False
    return isinstance(value, Decimal)


def _can_parse_datetime(value: str) -> bool:
    try:
        dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        return True
    except ValueError:
        return False

