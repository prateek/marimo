/* Copyright 2024 Marimo. All rights reserved. */

import { useDebounce } from "@uidotdev/usehooks";
import { isEqual } from "lodash-es";
import {
  CalendarIcon,
  Clock,
  FilterIcon,
  SearchIcon,
} from "lucide-react";
import {
  type JSX,
  useCallback,
  useEffect,
  useMemo,
  useState,
} from "react";
import { z } from "zod";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { LoadingTable } from "@/components/data-table/loading-table";
import type { FieldTypesWithExternalType } from "@/components/data-table/types";
import { LazyChart } from "@/components/data-table/charts/lazy-chart";
import { TableProviders, LoadingDataTableComponent } from "../DataTablePlugin";
import { ErrorBanner } from "../common/error-banner";
import { createPlugin } from "@/plugins/core/builder";
import { rpc } from "@/plugins/core/rpc";
import { useAsyncData } from "@/hooks/useAsyncData";
import { Arrays } from "@/utils/arrays";
import { Functions } from "@/utils/functions";
import { cn } from "@/utils/cn";
import { Spinner } from "@/components/icons/spinner";
import { ConditionSchema, type ConditionType } from "./schema";
import type { ColumnId } from "./types";

const bucketOptions = [
  { label: "1 min", value: 60 },
  { label: "5 min", value: 300 },
  { label: "15 min", value: 900 },
  { label: "1 hr", value: 3600 },
  { label: "6 hr", value: 21_600 },
  { label: "1 day", value: 86_400 },
  { label: "7 days", value: 604_800 },
];

const quickRanges = [
  { label: "15m", seconds: 900 },
  { label: "1h", seconds: 3_600 },
  { label: "6h", seconds: 21_600 },
  { label: "24h", seconds: 86_400 },
  { label: "7d", seconds: 604_800 },
];

const DEFAULT_BUCKET_SECONDS = 3_600;

interface ExplorerState {
  search?: string | null;
  filters: ConditionType[];
  timeRange?: {
    start?: string | null;
    end?: string | null;
    preset?: string | null;
  } | null;
  bucketSeconds: number;
}

interface HistogramBucket {
  start: string | null;
  end: string | null;
  count: number;
}

interface FacetEntry {
  value: unknown;
  label: string;
  count: number;
}

interface OverviewResponse {
  table: {
    url: string;
    total_rows: number;
    row_headers: FieldTypesWithExternalType;
    field_types: FieldTypesWithExternalType | null;
  };
  histogram: HistogramBucket[];
  time_bounds: {
    start: string | null;
    end: string | null;
  } | null;
  facets: Record<string, FacetEntry[]>;
}

type PluginValue = ExplorerState | undefined;

type PluginFunctions = {
  get_overview: (req: {}) => Promise<OverviewResponse>;
  search: <T>(req: {
    sort?: {
      by: string;
      descending: boolean;
    }[];
    query?: string;
    filters?: ConditionType[];
    page_number: number;
    page_size: number;
  }) => Promise<{
    data: string | T[];
    total_rows: number;
  }>;
  download_as: {
    (args: { format: "csv" | "json" | "parquet" }): Promise<string>;
  };
};

const columnsSchema = z
  .array(z.tuple([z.coerce.string(), z.tuple([z.string(), z.string()])]))
  .transform((value) => {
    const map = new Map<ColumnId, FieldTypesWithExternalType[number][1]>();
    value.forEach(([key, dataType]) => {
      map.set(key as ColumnId, dataType);
    });
    return map;
  });

export const DataFrameExplorerPlugin = createPlugin<PluginValue>(
  "marimo-dataframe-explorer",
)
  .withData(
    z.object({
      label: z.string().nullish(),
      pageSize: z.number().default(25),
      showDownload: z.boolean().default(true),
      columns: columnsSchema,
      timestampColumn: z.string().nullish(),
      facetColumns: z.array(z.string()).default([]),
    }),
  )
  .withFunctions<PluginFunctions>({
    get_overview: rpc.input(z.object({})).output(
      z.object({
        table: z.object({
          url: z.string(),
          total_rows: z.number(),
          row_headers: z.array(z.tuple([z.string(), z.tuple([z.string(), z.string()])])),
          field_types: z
            .array(z.tuple([z.string(), z.tuple([z.string(), z.string()])]))
            .nullish(),
        }),
        histogram: z.array(
          z.object({
            start: z.string().nullish(),
            end: z.string().nullish(),
            count: z.number(),
          }),
        ),
        time_bounds: z
          .object({
            start: z.string().nullish(),
            end: z.string().nullish(),
          })
          .nullish(),
        facets: z.record(
          z.array(
            z.object({
              value: z.any(),
              label: z.string(),
              count: z.number(),
            }),
          ),
        ),
      }),
    ),
    search: rpc
      .input(
        z.object({
          sort: z
            .array(
              z.object({
                by: z.string(),
                descending: z.boolean(),
              }),
            )
            .optional(),
          query: z.string().optional(),
          filters: z.array(ConditionSchema).optional(),
          page_number: z.number(),
          page_size: z.number(),
        }),
      )
      .output(
        z.object({
          data: z.union([z.string(), z.array(z.object({}).passthrough())]),
          total_rows: z.number(),
        }),
      ),
    download_as: rpc.input(
      z.object({
        format: z.enum(["csv", "json", "parquet"]),
      }),
    ),
  })
  .renderer((props) => (
    <TableProviders>
      <DataFrameExplorerComponent
        {...props.data}
        {...props.functions}
        host={props.host}
        value={props.value}
        setValue={props.setValue}
      />
    </TableProviders>
  ));

interface Props extends PluginFunctions {
  label?: string | null;
  pageSize: number;
  showDownload: boolean;
  columns: Map<ColumnId, [string, string]>;
  timestampColumn?: string | null;
  facetColumns: string[];
  value: PluginValue;
  setValue: (value: PluginValue) => void;
  host: HTMLElement;
}

const emptySummaries = () =>
  Promise.resolve({
    data: null,
    stats: {},
    bin_values: {},
    value_counts: {},
    show_charts: false,
  });

const DataFrameExplorerComponent = ({
  pageSize,
  showDownload,
  timestampColumn,
  facetColumns,
  value,
  setValue,
  get_overview,
  search,
  download_as,
  host,
}: Props): JSX.Element => {
  const [state, setState] = useState<ExplorerState>(() =>
    sanitizeState(value),
  );
  const [searchDraft, setSearchDraft] = useState(state.search ?? "");
  const debouncedSearch = useDebounce(searchDraft, 400);

  useEffect(() => {
    setSearchDraft(state.search ?? "");
  }, [state.search]);

  useEffect(() => {
    updateState((prev) =>
      sanitizeState({
        ...prev,
        search: debouncedSearch ?? "",
      }),
    );
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [debouncedSearch]);

  useEffect(() => {
    if (value) {
      setState(sanitizeState(value));
    }
  }, [value]);

  const updateState = useCallback(
    (updater: ExplorerState | ((prev: ExplorerState) => ExplorerState)) => {
      setState((prev) => {
        const next =
          typeof updater === "function"
            ? (updater as (prev: ExplorerState) => ExplorerState)(prev)
            : updater;
        if (isEqual(prev, next)) {
          return prev;
        }
        const sanitized = sanitizeState(next);
        setValue(sanitized);
        return sanitized;
      });
    },
    [setValue],
  );

  const { data: overview, error, isPending } = useAsyncData(
    () => get_overview({}),
    [state],
  );

  const searchWithState = useCallback(
    (args: Parameters<Props["search"]>[0]) =>
      search({
        ...args,
      }),
    [search, state],
  );

  const activeFilters = state.filters ?? [];

  const quickRangeButtons = (
    <div className="flex flex-wrap items-center gap-1">
      {quickRanges.map((range) => (
        <Button
          key={range.label}
          variant={
            state.timeRange?.preset === range.label ? "default" : "outline"
          }
          size="xs"
          onClick={() => {
            const end =
              overview?.time_bounds?.end ?? new Date().toISOString();
            const startDate = new Date(end);
            const start = new Date(
              startDate.getTime() - range.seconds * 1000,
            ).toISOString();
            updateState((prev) => ({
              ...prev,
              timeRange: {
                start,
                end,
                preset: range.label,
              },
            }));
          }}
        >
          {range.label}
        </Button>
      ))}
      <Button
        variant={state.timeRange ? "outline" : "default"}
        size="xs"
        onClick={() => {
          updateState((prev) => ({
            ...prev,
            timeRange: null,
          }));
        }}
      >
        All time
      </Button>
    </div>
  );

  const showTimeline = Boolean(timestampColumn);

  const timeline = (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium flex items-center gap-2">
          <Clock className="w-4 h-4" />
          Activity over time
        </CardTitle>
        {isPending && <Spinner size="small" />}
      </CardHeader>
      <CardContent className="space-y-3">
        {quickRangeButtons}
        <div className="grid gap-2 sm:grid-cols-2">
          <TimeInput
            label="Start"
            value={state.timeRange?.start ?? ""}
            onChange={(value) => {
              updateState((prev) => ({
                ...prev,
                timeRange: {
                  ...(prev.timeRange ?? {}),
                  start: value || null,
                },
              }));
            }}
          />
          <TimeInput
            label="End"
            value={state.timeRange?.end ?? ""}
            onChange={(value) => {
              updateState((prev) => ({
                ...prev,
                timeRange: {
                  ...(prev.timeRange ?? {}),
                  end: value || null,
                },
              }));
            }}
          />
        </div>
        <div className="flex items-center gap-3">
          <div className="flex flex-col gap-1">
            <label className="text-xs font-medium text-muted-foreground">
              Bucket size
            </label>
            <Select
              value={String(state.bucketSeconds ?? DEFAULT_BUCKET_SECONDS)}
              onValueChange={(value) => {
                updateState((prev) => ({
                  ...prev,
                  bucketSeconds: Number(value),
                }));
              }}
            >
              <SelectTrigger className="w-32 h-8 text-xs">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {bucketOptions.map((option) => (
                  <SelectItem key={option.value} value={String(option.value)}>
                    {option.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          {overview?.time_bounds?.start && overview?.time_bounds?.end && (
            <div className="text-xs text-muted-foreground">
              {formatRangeLabel(overview.time_bounds.start, overview.time_bounds.end)}
            </div>
          )}
        </div>
        {overview?.histogram?.length ? (
          <LazyChart
            baseSpec={{
              $schema: "https://vega.github.io/schema/vega-lite/v5.json",
              mark: { type: "area", interpolate: "monotone", color: "#2563eb" },
              encoding: {
                x: { field: "start", type: "temporal", title: "Time" },
                y: { field: "count", type: "quantitative", title: "Count" },
                tooltip: [
                  { field: "start", type: "temporal", title: "Start" },
                  { field: "end", type: "temporal", title: "End" },
                  { field: "count", type: "quantitative", title: "Count" },
                ],
              },
              height: 200,
            }}
            data={overview.histogram}
          />
        ) : (
          <div className="text-sm text-muted-foreground">
            No timeline data available.
          </div>
        )}
      </CardContent>
    </Card>
  );

  const facets = (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium flex items-center gap-2">
          <FilterIcon className="w-4 h-4" />
          Facets
        </CardTitle>
        {activeFilters.length > 0 && (
          <Button
            variant="ghost"
            size="xs"
            onClick={() =>
              updateState((prev) => ({
                ...prev,
                filters: [],
              }))
            }
          >
            Clear filters
          </Button>
        )}
      </CardHeader>
      <CardContent className="space-y-3">
        {overview?.facets && facetColumns.length > 0 ? (
          <div className="grid gap-3 md:grid-cols-2">
            {facetColumns.map((column) => (
              <FacetPanel
                key={column}
                column={column}
                entries={overview.facets[column] ?? []}
                activeFilters={state.filters ?? []}
                onToggle={(entry) => toggleFacetFilter(column, entry.value)}
              />
            ))}
          </div>
        ) : (
          <div className="text-sm text-muted-foreground">
            No facet data available.
          </div>
        )}
      </CardContent>
    </Card>
  );

  const toggleFacetFilter = (column: string, value: unknown) => {
    updateState((prev) => {
      const filters = prev.filters ?? [];
      const existingIndex = filters.findIndex(
        (filter) =>
          filter.column_id === column &&
          filter.operator === "==" &&
          isEqual(filter.value, value),
      );
      const nextFilters =
        existingIndex >= 0
          ? filters.filter((_, idx) => idx !== existingIndex)
          : [
              ...filters,
              {
                column_id: column as ColumnId,
                operator: "==",
                value,
              } as ConditionType,
            ];
      return {
        ...prev,
        filters: nextFilters,
      };
    });
  };

  const table = overview ? (
    <LoadingDataTableComponent
      label={null}
      data={overview.table.url}
      totalRows={overview.table.total_rows}
      totalColumns={overview.table.field_types?.length ?? 0}
      rowHeaders={overview.table.row_headers}
      fieldTypes={overview.table.field_types}
      className="rounded-md border"
      pagination
      pageSize={pageSize}
      showDownload={showDownload}
      download_as={download_as}
      showPageSizeSelector={true}
      showFilters={false}
      showColumnExplorer={false}
      showRowExplorer={false}
      showChartBuilder={false}
      enableSearch={false}
      search={searchWithState}
      get_column_summaries={emptySummaries}
      value={Arrays.EMPTY}
      setValue={Functions.NOOP}
      selection={null}
      host={host}
    />
  ) : (
    <LoadingTable pageSize={pageSize} />
  );

  return (
    <div className="space-y-4">
      <Card>
        <CardContent className="space-y-3 pt-6">
          <div className="flex flex-col gap-2">
            <label className="text-xs font-medium text-muted-foreground flex items-center gap-2">
              <SearchIcon className="w-4 h-4" />
              Search
            </label>
            <Input
              value={searchDraft}
              onChange={(event) => setSearchDraft(event.target.value)}
              placeholder="Filter across all columns"
              className="h-9"
            />
          </div>
          {activeFilters.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {activeFilters.map((filter, idx) => (
                <Badge
                  key={`${filter.column_id}-${idx}`}
                  variant="secondary"
                  className="flex items-center gap-1"
                >
                  {filter.column_id} {humanizeOperator(filter.operator)}{" "}
                  {String(filter.value)}
                  <button
                    type="button"
                    className="ml-1 text-muted-foreground hover:text-foreground"
                    onClick={() => {
                      updateState((prev) => ({
                        ...prev,
                        filters: prev.filters.filter((_, i) => i !== idx),
                      }));
                    }}
                  >
                    ×
                  </button>
                </Badge>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
      <div
        className={cn(
          "grid gap-4",
          showTimeline ? "lg:grid-cols-2" : "lg:grid-cols-1",
        )}
      >
        {showTimeline && timeline}
        {facets}
      </div>
      {error && <ErrorBanner error={error} />}
      {table}
    </div>
  );
};

export const sanitizeState = (state?: ExplorerState): ExplorerState => {
  if (!state) {
    return {
      search: "",
      filters: [],
      timeRange: null,
      bucketSeconds: DEFAULT_BUCKET_SECONDS,
    };
  }
  return {
    search: state.search ?? "",
    filters: state.filters ?? [],
    timeRange: state.timeRange ?? null,
    bucketSeconds: state.bucketSeconds || DEFAULT_BUCKET_SECONDS,
  };
};

const TimeInput = ({
  value,
  onChange,
  label,
}: {
  value: string;
  onChange: (value: string) => void;
  label: string;
}) => {
  const displayValue = value ? toDatetimeLocal(value) : "";
  return (
    <label className="text-xs font-medium text-muted-foreground flex flex-col gap-1">
      <span className="flex items-center gap-2">
        <CalendarIcon className="w-3 h-3" />
        {label}
      </span>
      <Input
        type="datetime-local"
        value={displayValue}
        onChange={(event) =>
          onChange(event.target.value ? new Date(event.target.value).toISOString() : "")
        }
        className="h-8 text-xs"
      />
    </label>
  );
};

const FacetPanel = ({
  column,
  entries,
  activeFilters,
  onToggle,
}: {
  column: string;
  entries: FacetEntry[];
  activeFilters: ConditionType[];
  onToggle: (entry: FacetEntry) => void;
}) => {
  const activeValues = useMemo(
    () =>
      new Set(
        activeFilters
          .filter((filter) => filter.column_id === column && filter.operator === "==")
          .map((filter) => JSON.stringify(filter.value)),
      ),
    [activeFilters, column],
  );

  if (!entries.length) {
    return (
      <div className="rounded-md border p-3 text-sm text-muted-foreground">
        No data for {column}
      </div>
    );
  }

  return (
    <div className="rounded-md border p-3 space-y-2">
      <div className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
        {column}
      </div>
      <div className="flex flex-col gap-2">
        {entries.map((entry) => {
          const active = activeValues.has(JSON.stringify(entry.value));
          return (
            <button
              key={entry.label}
              type="button"
              onClick={() => onToggle(entry)}
              className={cn(
                "flex items-center justify-between rounded border px-2 py-1 text-left text-sm",
                active
                  ? "bg-primary/10 border-primary text-primary"
                  : "hover:bg-muted",
              )}
            >
              <span>{entry.label}</span>
              <span className="text-xs text-muted-foreground">{entry.count}</span>
            </button>
          );
        })}
      </div>
    </div>
  );
};

const formatRangeLabel = (start: string, end: string) => {
  const startDate = new Date(start);
  const endDate = new Date(end);
  return `${startDate.toLocaleString()} → ${endDate.toLocaleString()}`;
};

const toDatetimeLocal = (value: string) => {
  const date = new Date(value);
  const pad = (num: number) => num.toString().padStart(2, "0");
  const year = date.getFullYear();
  const month = pad(date.getMonth() + 1);
  const day = pad(date.getDate());
  const hours = pad(date.getHours());
  const minutes = pad(date.getMinutes());
  return `${year}-${month}-${day}T${hours}:${minutes}`;
};

export const humanizeOperator = (operator: string) => {
  if (operator === "==") {
    return "=";
  }
  if (operator === "!=") {
    return "≠";
  }
  return operator;
};
