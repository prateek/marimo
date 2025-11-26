/* Copyright 2024 Marimo. All rights reserved. */

import { TimeSeries as GrafanaTimeSeries } from "@grafana/ui";
import { ZoomPlugin } from "@grafana/ui/dist/esm/graveyard/uPlot/plugins/ZoomPlugin.mjs";
import {
  FieldType,
  type DataFrame,
  type DataFrameDTO,
  type DataFrameFieldIndex,
  type TimeRange,
  type TimeZone,
  dateTime,
  getFieldDisplayName,
  toDataFrame,
} from "@grafana/data";
import type { VizLegendOptions } from "@grafana/schema";
import type { GraphNGLegendEvent } from "@grafana/ui";
import {
  type JSX,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { z } from "zod";

import type { IPlugin, IPluginProps } from "@/plugins/types";
import { Logger } from "@/utils/Logger";
import { useResizeObserver } from "@/hooks/useResizeObserver";

type GrafanaRangeTuple = [number, number];

interface RangeInput {
  from: number | string | Date;
  to: number | string | Date;
}

interface GrafanaTimeSeriesState {
  timeRange?: GrafanaRangeTuple;
  legendEvent?: {
    field: string;
    mode: string;
  };
}

const rangeValueSchema = z.union([z.number(), z.string(), z.date()]);
const fieldSchema = z.object({
  name: z.string(),
  type: z.string().optional(),
  values: z.array(z.any()),
  labels: z.record(z.string()).optional(),
  config: z.object({}).passthrough().optional(),
});

const frameSchema = z.object({
  name: z.string().nullable().optional(),
  fields: z.array(fieldSchema),
  length: z.number().optional(),
});

const dataSchema = z.object({
  frames: z.array(frameSchema),
  panelOptions: z.object({}).passthrough().optional(),
  timeRange: z
    .object({
      from: rangeValueSchema,
      to: rangeValueSchema,
    })
    .optional(),
  timeZone: z.union([z.string(), z.array(z.string())]).optional(),
  withZoomY: z.boolean().optional(),
  height: z.number().optional(),
});

type GrafanaPluginData = z.infer<typeof dataSchema>;

const DEFAULT_HEIGHT = 360;
const DEFAULT_RANGE_MS = 30 * 60 * 1000;
const EMPTY_STATE: GrafanaTimeSeriesState = {};

export class GrafanaTimeSeriesPlugin
  implements IPlugin<GrafanaTimeSeriesState, GrafanaPluginData>
{
  tagName = "marimo-grafana-timeseries";

  validator = dataSchema;

  render(props: IPluginProps<GrafanaTimeSeriesState, GrafanaPluginData>): JSX.Element {
    return <GrafanaTimeSeriesComponent {...props} />;
  }
}

function GrafanaTimeSeriesComponent(
  props: IPluginProps<GrafanaTimeSeriesState, GrafanaPluginData>,
): JSX.Element {
  const { data, setValue } = props;
  const value = props.value ?? EMPTY_STATE;
  const frames = useMemo<DataFrame[]>(() => {
    return data.frames.map((frame) => toDataFrame(frame));
  }, [data.frames]);

  const derivedRange = useMemo<GrafanaRangeTuple | undefined>(() => {
    return deriveRangeFromFrames(frames);
  }, [frames]);

  const [rangeOverride, setRangeOverride] = useState<GrafanaRangeTuple | undefined>(() => {
    return value.timeRange ?? toRangeTuple(data.timeRange) ?? derivedRange;
  });

  useEffect(() => {
    const incoming = value.timeRange ?? toRangeTuple(data.timeRange);
    if (incoming && !rangesEqual(incoming, rangeOverride)) {
      setRangeOverride(incoming);
      return;
    }
    if (!incoming && derivedRange && !rangesEqual(derivedRange, rangeOverride)) {
      setRangeOverride(derivedRange);
    }
  }, [value.timeRange, data.timeRange, derivedRange, rangeOverride]);

  const containerRef = useRef<HTMLDivElement | null>(null);
  const { width = 0 } = useResizeObserver({ ref: containerRef });

  const effectiveTuple: GrafanaRangeTuple =
    rangeOverride ??
    derivedRange ??
    ([Date.now() - DEFAULT_RANGE_MS, Date.now()] as GrafanaRangeTuple);
  const grafanaRange = useMemo<TimeRange>(() => {
    return toGrafanaRange(effectiveTuple);
  }, [effectiveTuple]);

  const resolvedLegend = useMemo<VizLegendOptions>(() => {
    const legend =
      (data.panelOptions?.legend as Partial<VizLegendOptions> | undefined) ?? {};
    return {
      showLegend: legend.showLegend ?? true,
      placement: legend.placement ?? "bottom",
      displayMode: legend.displayMode ?? "list",
      calcs: Array.isArray(legend.calcs) ? legend.calcs : [],
      isVisible: legend.isVisible ?? legend.showLegend ?? true,
      width: legend.width,
      sortBy: legend.sortBy,
      sortDesc: legend.sortDesc,
    };
  }, [data.panelOptions?.legend]);

  const resolvedTimeZone: TimeZone | TimeZone[] =
    data.timeZone ??
    (Array.isArray(data.panelOptions?.timezone) && data.panelOptions?.timezone.length > 0
      ? data.panelOptions.timezone
      : "browser");

  const height = data.height ?? DEFAULT_HEIGHT;
  const withZoomY = data.withZoomY ?? false;

  const handleZoom = useCallback(
    (range: { from: number; to: number }) => {
      const tuple: GrafanaRangeTuple = [range.from, range.to];
      setRangeOverride(tuple);
      setValue((prev) => ({
        ...(prev ?? EMPTY_STATE),
        timeRange: tuple,
      }));
    },
    [setValue],
  );

  const handleLegendClick = useCallback(
    (event: GraphNGLegendEvent) => {
      const fieldName = resolveFieldName(event.fieldIndex, frames);
      if (!fieldName) {
        return;
      }
      setValue((prev) => ({
        ...(prev ?? EMPTY_STATE),
        legendEvent: {
          field: fieldName,
          mode: event.mode,
        },
      }));
    },
    [frames, setValue],
  );

  if (!frames.length) {
    return (
      <div
        ref={containerRef}
        className="w-full rounded-md border border-border p-4 text-sm text-muted-foreground"
      >
        No time series data available.
      </div>
    );
  }

  return (
    <div ref={containerRef} className="w-full">
      {width > 0 && (
        <GrafanaTimeSeries
          frames={frames}
          options={data.panelOptions ?? {}}
          legend={resolvedLegend}
          timeRange={grafanaRange}
          timeZone={resolvedTimeZone}
          width={width}
          height={height}
          onLegendClick={handleLegendClick}
          children={(builder) => (
            <ZoomPlugin
              config={builder}
              withZoomY={withZoomY}
              onZoom={handleZoom}
            />
          )}
        />
      )}
    </div>
  );
}

function toRangeTuple(range?: RangeInput): GrafanaRangeTuple | undefined {
  if (!range) {
    return undefined;
  }
  return [coerceTimestamp(range.from), coerceTimestamp(range.to)];
}

function coerceTimestamp(value: number | string | Date): number {
  if (typeof value === "number") {
    return value;
  }
  if (value instanceof Date) {
    return value.valueOf();
  }
  const parsed = Date.parse(value);
  if (Number.isNaN(parsed)) {
    Logger.warn("grafana_time_series received an invalid timestamp:", value);
    return Date.now();
  }
  return parsed;
}

function toGrafanaRange(tuple: GrafanaRangeTuple): TimeRange {
  const [from, to] = tuple;
  const fromDt = dateTime(from);
  const toDt = dateTime(to);
  return {
    from: fromDt,
    to: toDt,
    raw: {
      from: fromDt,
      to: toDt,
    },
  };
}

function deriveRangeFromFrames(frames: DataFrame[]): GrafanaRangeTuple | undefined {
  for (const frame of frames) {
    const timeField = frame.fields.find((field) => field.type === FieldType.time);
    if (!timeField) {
      continue;
    }
    const values = asNumberArray(timeField.values);
    if (!values.length) {
      continue;
    }
    return [Math.min(...values), Math.max(...values)];
  }
  return undefined;
}

function asNumberArray(vector: DataFrame["fields"][number]["values"]): number[] {
  const values: number[] = [];
  for (let i = 0; i < vector.length; i++) {
    const value = vector.get(i);
    if (typeof value === "number" && Number.isFinite(value)) {
      values.push(value);
    }
  }
  return values;
}

function rangesEqual(a?: GrafanaRangeTuple, b?: GrafanaRangeTuple): boolean {
  if (!a || !b) {
    return false;
  }
  return a[0] === b[0] && a[1] === b[1];
}

function resolveFieldName(
  index: DataFrameFieldIndex,
  frames: DataFrame[],
): string | undefined {
  const frame = frames[index.frameIndex];
  const field = frame?.fields[index.fieldIndex];
  if (!frame || !field) {
    return undefined;
  }
  return getFieldDisplayName(field, frame, frames);
}

