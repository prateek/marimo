/* Copyright 2024 Marimo. All rights reserved. */

import type { Figure, PlotParams } from "react-plotly.js";
import { z } from "zod";
import type { IPlugin, IPluginProps, Setter } from "@/plugins/types";
import { Logger } from "@/utils/Logger";

import "../plotly/plotly.css";
import { usePrevious } from "@uidotdev/usehooks";
import { isEqual } from "lodash-es";
import { type JSX, lazy, memo, useEffect, useMemo, useState } from "react";
import useEvent from "react-use-event-hook";
import { useDeepCompareMemoize } from "@/hooks/useDeepCompareMemoize";
import { useScript } from "@/hooks/useScript";
import { Objects } from "@/utils/objects";

interface SeriesData {
  time: number[];
  series: Record<string, number[]>;
}

interface TimeseriesConfig {
  title?: string;
  xLabel?: string;
  yLabel?: string;
  width?: number;
  height: number;
  lineStyles: Record<string, "solid" | "dashed" | "dotted" | "dashdot">;
  lineWidths: Record<string, number>;
  showMarkers: boolean | Record<string, boolean>;
  markerSizes: Record<string, number>;
  fillAreas: boolean | Record<string, boolean>;
  stacking?: "normal" | "percent";
  colors: Record<string, string>;
  showLegend: boolean;
  legendPosition: "top" | "bottom" | "left" | "right";
  showGrid: boolean;
  thresholds: Array<{
    value: number;
    color?: string;
    lineStyle?: string;
    label?: string;
  }>;
  yUnit?: string;
  yDecimals: number;
  timeFormat: "auto" | "iso" | "relative";
}

interface Data {
  data: SeriesData;
  config: TimeseriesConfig;
}

type T =
  | {
      timeRange?: [number, number];
      points?: Array<{
        time: number;
        value: number;
        series: string;
      }>;
      indices?: number[];
    }
  | undefined;

export class TimeseriesPlugin implements IPlugin<T, Data> {
  tagName = "marimo-timeseries";

  validator = z.object({
    data: z.object({
      time: z.array(z.number()),
      series: z.record(z.string(), z.array(z.number())),
    }),
    config: z.object({
      title: z.string().optional(),
      xLabel: z.string().optional(),
      yLabel: z.string().optional(),
      width: z.number().optional(),
      height: z.number(),
      lineStyles: z.record(z.string(), z.enum(["solid", "dashed", "dotted", "dashdot"])),
      lineWidths: z.record(z.string(), z.number()),
      showMarkers: z.union([z.boolean(), z.record(z.string(), z.boolean())]),
      markerSizes: z.record(z.string(), z.number()),
      fillAreas: z.union([z.boolean(), z.record(z.string(), z.boolean())]),
      stacking: z.enum(["normal", "percent"]).optional(),
      colors: z.record(z.string(), z.string()),
      showLegend: z.boolean(),
      legendPosition: z.enum(["top", "bottom", "left", "right"]),
      showGrid: z.boolean(),
      thresholds: z.array(
        z.object({
          value: z.number(),
          color: z.string().optional(),
          lineStyle: z.string().optional(),
          label: z.string().optional(),
        })
      ),
      yUnit: z.string().optional(),
      yDecimals: z.number(),
      timeFormat: z.enum(["auto", "iso", "relative"]),
    }),
  });

  render(props: IPluginProps<T, Data>): JSX.Element {
    return (
      <TimeseriesComponent
        {...props.data}
        host={props.host}
        value={props.value}
        setValue={props.setValue}
      />
    );
  }
}

interface TimeseriesPluginProps extends Data {
  value: T;
  setValue: Setter<T>;
  host: HTMLElement;
}

// Lazy load Plotly
export const LazyPlot = lazy(() =>
  import("react-plotly.js").then((module) => {
    return module.default as unknown as {
      default: React.ComponentType<PlotParams>;
    };
  }),
);

// Default color palette (similar to Grafana)
const DEFAULT_COLORS = [
  "#7EB26D", "#EAB839", "#6ED0E0", "#EF843C", "#E24D42",
  "#1F78C1", "#BA43A9", "#705DA0", "#508642", "#CCA300",
  "#447EBC", "#C15C17", "#890F02", "#0A437C", "#6D1F62",
  "#584477", "#B7DBAB", "#F4D598", "#70DBED", "#F9BA8F",
  "#F29191", "#82B5D8", "#E5A8E2", "#AEA2E0", "#629E51",
  "#E5AC0E", "#64B0C8", "#E0752D", "#BF1B00", "#0A50A1",
  "#962D82", "#614D93", "#9AC48A", "#F2C96D", "#65C5DB",
  "#F9934E", "#EA6460", "#5195CE", "#D683CE", "#806EB7",
];

function getLineDash(style: string): number[] {
  switch (style) {
    case "dashed":
      return [5, 5];
    case "dotted":
      return [2, 2];
    case "dashdot":
      return [5, 2, 2, 2];
    default:
      return [];
  }
}

function formatTime(timestamp: number, format: string): string {
  const date = new Date(timestamp);
  if (format === "iso") {
    return date.toISOString();
  }
  if (format === "relative") {
    const now = Date.now();
    const diff = now - timestamp;
    const seconds = Math.floor(diff / 1000);
    const minutes = Math.floor(seconds / 60);
    const hours = Math.floor(minutes / 60);
    const days = Math.floor(hours / 24);
    if (days > 0) return `${days}d ago`;
    if (hours > 0) return `${hours}h ago`;
    if (minutes > 0) return `${minutes}m ago`;
    return `${seconds}s ago`;
  }
  // Auto format
  return date.toLocaleString();
}

function formatValue(value: number, unit?: string, decimals: number = 2): string {
  const formatted = value.toFixed(decimals);
  return unit ? `${formatted} ${unit}` : formatted;
}

function createPlotlyFigure(
  data: SeriesData,
  config: TimeseriesConfig
): Figure {
  const seriesNames = Object.keys(data.series);
  const colorPalette = [...DEFAULT_COLORS];

  const traces: Partial<Plotly.PlotData>[] = [];

  // Determine stacking mode
  const stackgroup = config.stacking ? "stack" : undefined;
  const stackgaps = config.stacking === "percent" ? "interpolate" : undefined;

  // Create traces for each series
  seriesNames.forEach((seriesName, idx) => {
    const seriesData = data.series[seriesName];
    const color = config.colors[seriesName] || colorPalette[idx % colorPalette.length];
    const lineStyle = config.lineStyles[seriesName] || "solid";
    const lineWidth = config.lineWidths[seriesName] || 2;
    const showMarker = typeof config.showMarkers === "boolean"
      ? config.showMarkers
      : config.showMarkers[seriesName] ?? false;
    const markerSize = config.markerSizes[seriesName] || 6;
    const fillArea = typeof config.fillAreas === "boolean"
      ? config.fillAreas
      : config.fillAreas[seriesName] ?? false;

    const trace: Partial<Plotly.ScatterData> = {
      x: data.time,
      y: seriesData,
      name: seriesName,
      type: "scatter",
      mode: showMarker ? "lines+markers" : "lines",
      line: {
        color,
        width: lineWidth,
        dash: getLineDash(lineStyle),
      },
      marker: showMarker
        ? {
            size: markerSize,
            color,
          }
        : undefined,
      fill: fillArea ? "tozeroy" : undefined,
      fillcolor: fillArea ? color + "40" : undefined, // Add transparency
      stackgroup,
      stackgaps,
      hovertemplate: `<b>${seriesName}</b><br>` +
        `Time: %{x|%Y-%m-%d %H:%M:%S}<br>` +
        `Value: %{y:.${config.yDecimals}f}${config.yUnit ? ` ${config.yUnit}` : ""}<extra></extra>`,
    };

    traces.push(trace);
  });

  // Add threshold lines
  config.thresholds.forEach((threshold) => {
    traces.push({
      x: [data.time[0], data.time[data.time.length - 1]],
      y: [threshold.value, threshold.value],
      name: threshold.label || `Threshold: ${threshold.value}`,
      type: "scatter",
      mode: "lines",
      line: {
        color: threshold.color || "red",
        width: 2,
        dash: getLineDash(threshold.lineStyle || "dashed"),
      },
      hoverinfo: "skip",
      showlegend: false,
    } as Partial<Plotly.ScatterData>);
  });

  const layout: Partial<Plotly.Layout> = {
    title: config.title ? { text: config.title } : undefined,
    xaxis: {
      title: config.xLabel || "Time",
      type: "date",
      showgrid: config.showGrid,
      gridcolor: "rgba(128, 128, 128, 0.2)",
    },
    yaxis: {
      title: config.yLabel || (config.yUnit ? `Value (${config.yUnit})` : "Value"),
      showgrid: config.showGrid,
      gridcolor: "rgba(128, 128, 128, 0.2)",
    },
    showlegend: config.showLegend,
    legend: {
      orientation: config.legendPosition === "left" || config.legendPosition === "right" ? "v" : "h",
      x: config.legendPosition === "left" ? 0 : config.legendPosition === "right" ? 1 : 0.5,
      y: config.legendPosition === "top" ? 1.02 : config.legendPosition === "bottom" ? -0.2 : 0.5,
      xanchor: config.legendPosition === "left" ? "left" : config.legendPosition === "right" ? "right" : "center",
      yanchor: config.legendPosition === "top" ? "bottom" : config.legendPosition === "bottom" ? "top" : "middle",
    },
    hovermode: "x unified",
    autosize: !config.width,
    width: config.width,
    height: config.height,
    margin: {
      l: 60,
      r: 20,
      t: config.title ? 60 : 20,
      b: 60,
    },
    dragmode: "zoom",
  };

  return {
    data: traces as Plotly.Data[],
    layout,
  };
}

function initialLayout(figure: Figure): Partial<Plotly.Layout> {
  return {
    autosize: figure.layout.width === undefined,
    dragmode: "zoom",
    ...figure.layout,
  };
}

export const TimeseriesComponent = memo(
  ({ data: originalData, config, value, setValue }: TimeseriesPluginProps) => {
    const [figure, setFigure] = useState(() => {
      return createPlotlyFigure(originalData, config);
    });

    // Used for rendering LaTeX if needed
    const scriptStatus = useScript(
      "https://cdn.jsdelivr.net/npm/mathjax-full@3.2.2/es5/tex-mml-svg.min.js",
    );
    const isScriptLoaded = scriptStatus === "ready";

    useEffect(() => {
      const nextFigure = createPlotlyFigure(originalData, config);
      setFigure(nextFigure);
      setLayout((prev) => ({
        ...initialLayout(nextFigure),
        ...prev,
      }));
    }, [originalData, config, isScriptLoaded]);

    const [layout, setLayout] = useState<Partial<Plotly.Layout>>(() => {
      return {
        ...initialLayout(figure),
      };
    });

    const handleReset = useEvent(() => {
      const nextFigure = createPlotlyFigure(originalData, config);
      setFigure(nextFigure);
      setLayout(initialLayout(nextFigure));
      setValue({});
    });

    const plotlyConfig = useMemo((): Partial<Plotly.Config> => {
      return {
        displaylogo: false,
        modeBarButtonsToAdd: [
          {
            name: "reset",
            title: "Reset zoom",
            icon: {
              svg: `
              <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="lucide lucide-rotate-ccw">
                <path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8" />
                <path d="M3 3v5h5" />
              </svg>`,
            },
            click: handleReset,
          },
        ],
        modeBarButtonsToRemove: ["lasso2d", "select2d"],
      };
    }, [handleReset]);

    const prevFigure = usePrevious(figure) ?? figure;

    useEffect(() => {
      const omitKeys = new Set<keyof Plotly.Layout>([
        "autosize",
        "dragmode",
        "xaxis",
        "yaxis",
      ]);

      // If the key was updated externally, then we need to update the layout
      for (const key of omitKeys) {
        if (!isEqual(figure.layout[key], prevFigure.layout[key])) {
          omitKeys.delete(key);
        }
      }

      // Update layout when figure.layout changes
      const layoutUpdate = Objects.omit(figure.layout, omitKeys);
      setLayout((prev) => ({ ...prev, ...layoutUpdate }));
    }, [figure.layout, prevFigure.layout]);

    return (
      <LazyPlot
        {...figure}
        layout={layout}
        onRelayout={(layoutUpdate) => {
          // Extract time range from xaxis.range
          if ("xaxis.range[0]" in layoutUpdate && "xaxis.range[1]" in layoutUpdate) {
            const start = layoutUpdate["xaxis.range[0]"] as string;
            const end = layoutUpdate["xaxis.range[1]"] as string;
            if (start && end) {
              const startMs = new Date(start).getTime();
              const endMs = new Date(end).getTime();
              setValue((prev) => ({
                ...prev,
                timeRange: [startMs, endMs],
              }));
            }
          }

          // Persist axis changes
          if (
            Object.keys(layoutUpdate).some(
              (key) => key.includes("xaxis") || key.includes("yaxis"),
            )
          ) {
            setValue((prev) => ({ ...prev }));
          }
        }}
        config={plotlyConfig}
        onSelected={useEvent((evt: Readonly<Plotly.PlotSelectionEvent>) => {
          if (!evt) {
            return;
          }

          // Extract selected points
          const points = evt.points.map((point) => {
            const seriesName = point.data.name as string || "unknown";
            return {
              time: typeof point.x === "number" ? point.x : new Date(point.x as string).getTime(),
              value: point.y as number,
              series: seriesName,
            };
          });

          setValue((prev) => ({
            ...prev,
            points,
            indices: evt.points.map((point) => point.pointIndex),
            timeRange: evt.range?.x
              ? [new Date(evt.range.x[0] as string).getTime(), new Date(evt.range.x[1] as string).getTime()]
              : prev?.timeRange,
          }));
        })}
        onDeselect={useEvent(() => {
          setValue((prev) => {
            return {
              ...prev,
              points: [],
              indices: [],
            };
          });
        })}
        className="w-full"
        useResizeHandler={true}
        onError={useEvent((err) => {
          Logger.error("TimeseriesPlugin: ", err);
        })}
      />
    );
  },
);
TimeseriesComponent.displayName = "TimeseriesComponent";
