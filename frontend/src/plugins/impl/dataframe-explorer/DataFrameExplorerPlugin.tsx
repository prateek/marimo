/* Copyright 2024 Marimo. All rights reserved. */

import {
  DatabaseIcon,
  FilterIcon,
  SearchIcon,
  BarChart3Icon,
  ColumnsIcon,
  ClockIcon,
} from "lucide-react";
import { type JSX, memo, useState, useEffect, useMemo } from "react";
import { z } from "zod";
import {
  type DownloadAsArgs,
  DownloadAsSchema,
} from "@/components/data-table/schemas";
import type { FieldTypesWithExternalType } from "@/components/data-table/types";
import { Spinner } from "@/components/icons/spinner";
import {
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from "@/components/ui/tabs";
import { useAsyncData } from "@/hooks/useAsyncData";
import { createPlugin } from "@/plugins/core/builder";
import { rpc } from "@/plugins/core/rpc";
import { Arrays } from "@/utils/arrays";
import { Functions } from "@/utils/functions";
import { ErrorBanner } from "../common/error-banner";
import { LoadingDataTableComponent, TableProviders } from "../DataTablePlugin";
import type { DataType } from "../vega/vega-loader";
import { FieldExplorerPanel } from "./field-explorer-panel";
import type { ColumnDataTypes, ColumnId } from "../data-frames/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

type CsvURL = string;
type TableData<T> = T[] | CsvURL;

interface Data {
  label?: string | null;
  columns: ColumnDataTypes;
  pageSize: number;
  showStats: boolean;
  showDownload: boolean;
  selectedColumns: string[];
}

// eslint-disable-next-line @typescript-eslint/consistent-type-definitions
type PluginFunctions = {
  get_explorer_data: (req: {}) => Promise<{
    url: string;
    total_rows: number;
    row_headers: FieldTypesWithExternalType;
    field_types: FieldTypesWithExternalType | null;
    selected_columns: string[];
    column_stats: Record<string, { unique_count: number; sample_values: any[] }>;
  }>;
  get_column_stats: (req: { column: string }) => Promise<{
    column: string;
    unique_values: number;
    null_count: number;
    data_type: string;
    sample_values: any[];
    top_values: [any, number][];
    numeric_stats: Record<string, number> | null;
  }>;
  search: <T>(req: {
    sort?: {
      by: string;
      descending: boolean;
    }[];
    query?: string;
    filters?: any[];
    page_number: number;
    page_size: number;
  }) => Promise<{
    data: TableData<T>;
    total_rows: number;
  }>;
  download_as: DownloadAsArgs;
};

interface ExplorerState {
  selected_columns: string[];
  search_query: string;
  filters: any[];
  aggregations: any[];
  time_range: any | null;
}

type S = ExplorerState | undefined;

const columnToFieldTypesSchema = z.array(
  z.tuple([z.union([z.string(), z.number()]), z.string(), z.string()]),
);

export const DataFrameExplorerPlugin = createPlugin<S>(
  "marimo-dataframe-explorer",
)
  .withData(
    z.object({
      label: z.string().nullish(),
      pageSize: z.number().default(50),
      showStats: z.boolean().default(true),
      showDownload: z.boolean().default(true),
      selectedColumns: z.array(z.string()).default([]),
      columns: z
        .array(z.tuple([z.string().or(z.number()), z.string(), z.string()]))
        .transform((value) => {
          const map = new Map<ColumnId, string>();
          value.forEach(([key, dataType]) => {
            map.set(key as ColumnId, dataType as DataType);
          });
          return map;
        }),
    }),
  )
  .withFunctions<PluginFunctions>({
    get_explorer_data: rpc.input(z.object({})).output(
      z.object({
        url: z.string(),
        total_rows: z.number(),
        row_headers: columnToFieldTypesSchema,
        field_types: columnToFieldTypesSchema,
        selected_columns: z.array(z.string()),
        column_stats: z.record(
          z.string(),
          z.object({
            unique_count: z.number(),
            sample_values: z.array(z.any()),
          }),
        ),
      }),
    ),
    get_column_stats: rpc.input(z.object({ column: z.string() })).output(
      z.object({
        column: z.string(),
        unique_values: z.number(),
        null_count: z.number(),
        data_type: z.string(),
        sample_values: z.array(z.any()),
        top_values: z.array(z.tuple([z.any(), z.number()])),
        numeric_stats: z.record(z.string(), z.number()).nullable(),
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
          filters: z.array(z.any()).optional(),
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
    download_as: DownloadAsSchema,
  })
  .renderer((props) => (
    <TableProviders>
      <DataFrameExplorerComponent
        {...props.data}
        {...props.functions}
        value={props.value}
        setValue={props.setValue}
        host={props.host}
      />
    </TableProviders>
  ));

interface DataFrameExplorerProps extends Data, PluginFunctions {
  value: S;
  setValue: (value: S) => void;
  host: HTMLElement;
}

const EMPTY_STATE: ExplorerState = {
  selected_columns: [],
  search_query: "",
  filters: [],
  aggregations: [],
  time_range: null,
};

export const DataFrameExplorerComponent = memo(
  ({
    columns,
    pageSize,
    showStats,
    showDownload,
    selectedColumns,
    value,
    setValue,
    get_explorer_data,
    get_column_stats,
    search,
    download_as,
    host,
  }: DataFrameExplorerProps): JSX.Element => {
    const [internalValue, setInternalValue] = useState<ExplorerState>(
      value || { ...EMPTY_STATE, selected_columns: selectedColumns },
    );

    const [searchQuery, setSearchQuery] = useState(
      internalValue.search_query || "",
    );

    const { data, error, isPending } = useAsyncData(
      () => get_explorer_data({}),
      [value],
    );

    const {
      url,
      total_rows,
      row_headers,
      field_types,
      selected_columns,
      column_stats,
    } = data || {};

    // Available columns (all columns in the dataframe)
    const availableColumns = useMemo(() => {
      return Array.from(columns.keys()).map((key) => String(key));
    }, [columns]);

    // Selected columns state
    const currentSelectedColumns =
      selected_columns || internalValue.selected_columns;

    const handleColumnToggle = (column: string) => {
      const newSelected = currentSelectedColumns.includes(column)
        ? currentSelectedColumns.filter((c) => c !== column)
        : [...currentSelectedColumns, column];

      const newValue = {
        ...internalValue,
        selected_columns: newSelected,
      };
      setInternalValue(newValue);
      setValue(newValue);
    };

    const handleSelectAllColumns = () => {
      const newValue = {
        ...internalValue,
        selected_columns: availableColumns,
      };
      setInternalValue(newValue);
      setValue(newValue);
    };

    const handleDeselectAllColumns = () => {
      const newValue = {
        ...internalValue,
        selected_columns: [],
      };
      setInternalValue(newValue);
      setValue(newValue);
    };

    const handleSearchQueryChange = (query: string) => {
      setSearchQuery(query);
      const newValue = {
        ...internalValue,
        search_query: query,
      };
      setInternalValue(newValue);
      setValue(newValue);
    };

    return (
      <div className="space-y-2">
        {/* Header with search and stats */}
        <div className="flex items-center gap-2 p-3 bg-muted/50 rounded-lg border">
          <DatabaseIcon className="w-4 h-4 text-muted-foreground" />
          <div className="flex-1 flex items-center gap-2">
            <div className="relative flex-1 max-w-md">
              <SearchIcon className="absolute left-2 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
              <Input
                type="text"
                placeholder="Search across all fields..."
                className="pl-8 h-8"
                value={searchQuery}
                onChange={(e) => handleSearchQueryChange(e.target.value)}
              />
            </div>
            <Badge variant="secondary">
              {total_rows?.toLocaleString() || 0} rows
            </Badge>
            <Badge variant="outline">
              {currentSelectedColumns.length} / {availableColumns.length} fields
            </Badge>
          </div>
          {isPending && <Spinner size="small" />}
        </div>

        {/* Main explorer interface */}
        <Tabs defaultValue="explore" className="w-full">
          <TabsList className="h-8">
            <TabsTrigger value="explore" className="text-xs py-1">
              <ColumnsIcon className="w-3 h-3 mr-2" />
              Explore
            </TabsTrigger>
            <TabsTrigger value="fields" className="text-xs py-1">
              <FilterIcon className="w-3 h-3 mr-2" />
              Fields
            </TabsTrigger>
            {showStats && (
              <TabsTrigger value="stats" className="text-xs py-1">
                <BarChart3Icon className="w-3 h-3 mr-2" />
                Statistics
              </TabsTrigger>
            )}
          </TabsList>

          <TabsContent value="explore" className="mt-2">
            {error && <ErrorBanner error={error} />}
            <LoadingDataTableComponent
              label={null}
              className="rounded border"
              data={url || ""}
              hasStableRowId={false}
              totalRows={total_rows ?? 0}
              totalColumns={availableColumns.length}
              maxColumns="all"
              pageSize={pageSize}
              pagination={true}
              fieldTypes={field_types}
              rowHeaders={row_headers || Arrays.EMPTY}
              showDownload={showDownload}
              download_as={download_as}
              enableSearch={true}
              showFilters={true}
              search={search}
              showColumnSummaries={showStats}
              showDataTypes={true}
              showPageSizeSelector={true}
              showColumnExplorer={true}
              showRowExplorer={true}
              showChartBuilder={false}
              value={Arrays.EMPTY}
              setValue={Functions.NOOP}
              selection={null}
              lazy={false}
              host={host}
            />
          </TabsContent>

          <TabsContent value="fields" className="mt-2">
            <FieldExplorerPanel
              availableColumns={availableColumns}
              selectedColumns={currentSelectedColumns}
              columns={columns}
              columnStats={column_stats || {}}
              onColumnToggle={handleColumnToggle}
              onSelectAll={handleSelectAllColumns}
              onDeselectAll={handleDeselectAllColumns}
              getColumnStats={get_column_stats}
            />
          </TabsContent>

          {showStats && (
            <TabsContent value="stats" className="mt-2">
              <div className="p-4 border rounded-lg">
                <h3 className="text-sm font-semibold mb-2">
                  Dataset Statistics
                </h3>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <div>
                    <div className="text-xs text-muted-foreground">
                      Total Rows
                    </div>
                    <div className="text-lg font-semibold">
                      {total_rows?.toLocaleString() || 0}
                    </div>
                  </div>
                  <div>
                    <div className="text-xs text-muted-foreground">
                      Total Columns
                    </div>
                    <div className="text-lg font-semibold">
                      {availableColumns.length}
                    </div>
                  </div>
                  <div>
                    <div className="text-xs text-muted-foreground">
                      Selected Fields
                    </div>
                    <div className="text-lg font-semibold">
                      {currentSelectedColumns.length}
                    </div>
                  </div>
                  <div>
                    <div className="text-xs text-muted-foreground">
                      Active Filters
                    </div>
                    <div className="text-lg font-semibold">
                      {internalValue.filters.length}
                    </div>
                  </div>
                </div>
              </div>
            </TabsContent>
          )}
        </Tabs>
      </div>
    );
  },
);
DataFrameExplorerComponent.displayName = "DataFrameExplorerComponent";
