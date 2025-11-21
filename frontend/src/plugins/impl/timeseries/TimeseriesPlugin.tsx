/* Copyright 2024 Marimo. All rights reserved. */

import { z } from "zod";
import type { IPlugin, IPluginProps, Setter } from "@/plugins/types";
import { type JSX, memo, useEffect, useRef, useState } from "react";
import uPlot, { type Options, type AlignedData } from "uplot";
import "uplot/dist/uPlot.min.css";
import useEvent from "react-use-event-hook";
import { useResizeObserver } from "use-resize-observer";

interface SeriesData {
  name: string;
  data: (number | null)[];
}

interface ChartData {
  time: (string | number)[];
  series: SeriesData[];
}

interface Data {
  data: ChartData;
  mode: "lines" | "bars" | "points" | "area" | "stacked_area";
  interpolation: "linear" | "smooth" | "stepBefore" | "stepAfter";
  showLegend: boolean;
  showGrid: boolean;
  showPoints: boolean;
  fillOpacity: number;
  lineWidth: number;
  pointSize: number;
  height: number;
  yAxisLabel: string;
  xAxisLabel: string;
  thresholds: number[];
  thresholdColors: string[];
}

type T =
  | {
      timeRange?: [string | number, string | number];
      selectedPoints?: Array<{
        time: string | number;
        value: number;
        series: string;
      }>;
    }
  | undefined;

const validator = z.object({
  data: z.object({
    time: z.array(z.union([z.string(), z.number()])),
    series: z.array(
      z.object({
        name: z.string(),
        data: z.array(z.union([z.number(), z.null()])),
      }),
    ),
  }),
  mode: z.enum(["lines", "bars", "points", "area", "stacked_area"]),
  interpolation: z.enum(["linear", "smooth", "stepBefore", "stepAfter"]),
  showLegend: z.boolean(),
  showGrid: z.boolean(),
  showPoints: z.boolean(),
  fillOpacity: z.number(),
  lineWidth: z.number(),
  pointSize: z.number(),
  height: z.number(),
  yAxisLabel: z.string(),
  xAxisLabel: z.string(),
  thresholds: z.array(z.number()),
  thresholdColors: z.array(z.string()),
});

export class TimeseriesPlugin implements IPlugin<T, Data> {
  tagName = "marimo-timeseries";

  validator = validator;

  render(props: IPluginProps<T, Data>): JSX.Element {
    return (
      <TimeseriesComponent
        {...props.data}
        value={props.value}
        setValue={props.setValue}
      />
    );
  }
}

interface TimeseriesComponentProps extends Data {
  value: T;
  setValue: Setter<T>;
}

// Color palette similar to Grafana
const DEFAULT_COLORS = [
  "#7EB26D",
  "#EAB839",
  "#6ED0E0",
  "#EF843C",
  "#E24D42",
  "#1F78C1",
  "#BA43A9",
  "#705DA0",
  "#508642",
  "#CCA300",
  "#447EBC",
  "#C15C17",
  "#890F02",
  "#0A437C",
  "#6D1F62",
  "#584477",
  "#B7DBAB",
  "#F4D598",
  "#70DBED",
  "#F9BA8F",
  "#F29191",
  "#82B5D8",
  "#E5A8E2",
  "#AEA2E0",
  "#629E51",
  "#E5AC0E",
  "#64B0C8",
  "#E0752D",
  "#BF1B00",
  "#0A50A1",
  "#962D82",
  "#614D93",
  "#9AC48A",
  "#F2C96D",
  "#65C5DB",
  "#F9934E",
  "#EA6460",
  "#5195CE",
  "#D683CE",
  "#806EB7",
];

function parseTime(time: string | number): number {
  if (typeof time === "number") {
    return time;
  }
  // Try to parse ISO string or other date formats
  const parsed = new Date(time).getTime();
  if (isNaN(parsed)) {
    return 0;
  }
  return parsed;
}

function getInterpolationMode(
  mode: string,
): "linear" | "spline" | "step" | "stepBefore" | "stepAfter" {
  switch (mode) {
    case "smooth":
      return "spline";
    case "stepBefore":
      return "stepBefore";
    case "stepAfter":
      return "stepAfter";
    default:
      return "linear";
  }
}

export const TimeseriesComponent = memo(
  ({
    data,
    mode,
    interpolation,
    showLegend,
    showGrid,
    showPoints,
    fillOpacity,
    lineWidth,
    pointSize,
    height,
    yAxisLabel,
    xAxisLabel,
    thresholds,
    thresholdColors,
    value,
    setValue,
  }: TimeseriesComponentProps) => {
    const containerRef = useRef<HTMLDivElement>(null);
    const chartRef = useRef<uPlot | null>(null);
    const { width = 800 } = useResizeObserver({ ref: containerRef });

    // Parse time data
    const timeData = data.time.map(parseTime);

    // Prepare series data and configuration
    const seriesData: AlignedData = [timeData];
    const seriesConfig: uPlot.Series[] = [];

    // Build series configuration
    data.series.forEach((series, idx) => {
      seriesData.push(series.data);
      const color = DEFAULT_COLORS[idx % DEFAULT_COLORS.length];

      const seriesOpt: uPlot.Series = {
        label: series.name,
        stroke: color,
        width: lineWidth,
        points: {
          show: showPoints || mode === "points",
          size: pointSize,
          fill: color,
          stroke: color,
        },
        spanGaps: false,
      };

      // Configure based on mode
      if (mode === "bars") {
        seriesOpt.paths = (u, seriesIdx, idx0, idx1) => {
          const paths = new Path2D();
          const data = u.data[seriesIdx] as number[];
          const xScale = u.scales.x;
          const yScale = u.scales[seriesIdx === 1 ? "y" : `y${seriesIdx}`];
          const zeroY = u.valToPos(0, yScale, true);

          for (let i = idx0; i <= idx1; i++) {
            const val = data[i];
            if (val === null || val === undefined) continue;
            const x = u.valToPos(timeData[i], xScale, true);
            const y = u.valToPos(val, yScale, true);
            const barWidth = (u.bbox.width / (idx1 - idx0 + 1)) * 0.6;
            const barHeight = Math.abs(zeroY - y);
            const barY = val >= 0 ? y : zeroY;
            paths.rect(x - barWidth / 2, barY, barWidth, barHeight);
          }
          return paths;
        };
        seriesOpt.stroke = undefined; // No stroke for bars
      } else if (mode === "area" || mode === "stacked_area") {
        seriesOpt.fillTo = mode === "stacked_area" && idx > 0 ? idx - 1 : 0;
        const opacity = Math.round(fillOpacity * 255)
          .toString(16)
          .padStart(2, "0");
        seriesOpt.fill = color + opacity;
      }

      // Set interpolation
      if (mode === "lines" || mode === "area" || mode === "stacked_area") {
        const interpMode = getInterpolationMode(interpolation);
        if (interpMode === "spline") {
          // Use uPlot's spline path builder if available
          if (uPlot.paths?.spline) {
            seriesOpt.paths = uPlot.paths.spline();
          }
        } else if (interpMode === "stepBefore") {
          // Use uPlot's stepped path builder if available
          if (uPlot.paths?.stepped) {
            seriesOpt.paths = uPlot.paths.stepped({ align: -1 });
          }
        } else if (interpMode === "stepAfter") {
          if (uPlot.paths?.stepped) {
            seriesOpt.paths = uPlot.paths.stepped({ align: 1 });
          }
        }
      }

      seriesConfig.push(seriesOpt);
    });

    // Add threshold lines as additional series
    if (thresholds.length > 0) {
      thresholds.forEach((threshold, idx) => {
        const color =
          thresholdColors[idx % thresholdColors.length] || "#E24D42";
        seriesConfig.push({
          label: `Threshold ${threshold}`,
          stroke: color,
          width: 1,
          dash: [5, 5],
          points: { show: false },
        });
        // Add threshold as a constant series
        seriesData.push(
          timeData.map(() => threshold) as (number | null)[],
        );
      });
    }

    // Create uPlot options
    const opts: Options = {
      width: width || 800,
      height: height,
      cursor: {
        show: true,
        lock: false,
        sync: {
          key: "timeseries",
        },
        points: {
          show: true,
          size: pointSize,
        },
      },
      select: {
        show: true,
        left: 10,
        width: 0,
        top: 10,
        height: 0,
      },
      legend: {
        show: showLegend,
        live: true,
      },
      axes: [
        {
          label: xAxisLabel || "Time",
          stroke: "currentColor",
          grid: {
            show: showGrid,
            stroke: "rgba(0,0,0,0.1)",
          },
          ticks: {
            show: true,
            stroke: "currentColor",
          },
        },
        {
          label: yAxisLabel || "Value",
          stroke: "currentColor",
          grid: {
            show: showGrid,
            stroke: "rgba(0,0,0,0.1)",
          },
          ticks: {
            show: true,
            stroke: "currentColor",
          },
        },
      ],
      series: seriesConfig,
      scales: {
        x: {
          time: true,
        },
      },
      plugins: [
        {
          hooks: {
            setSelect: [
              (u) => {
                const selection = u.select;
                if (selection) {
                  const left = selection.left;
                  const right = selection.right;
                  if (left !== undefined && right !== undefined) {
                    const xScale = u.scales.x;
                    const startTime = u.posToVal(left, xScale);
                    const endTime = u.posToVal(right, xScale);
                    setValue({
                      timeRange: [startTime, endTime],
                      selectedPoints: value?.selectedPoints || [],
                    });
                  }
                } else {
                  setValue({
                    timeRange: undefined,
                    selectedPoints: value?.selectedPoints || [],
                  });
                }
              },
            ],
            setCursor: [
              (u) => {
                const cursor = u.cursor;
                if (cursor && cursor.idx !== undefined) {
                  const idx = cursor.idx;
                  const selectedPoints: Array<{
                    time: string | number;
                    value: number;
                    series: string;
                  }> = [];

                  data.series.forEach((series, seriesIdx) => {
                    const value = series.data[idx];
                    if (value !== null && value !== undefined) {
                      selectedPoints.push({
                        time: data.time[idx],
                        value: value,
                        series: series.name,
                      });
                    }
                  });

                  setValue({
                    timeRange: value?.timeRange,
                    selectedPoints: selectedPoints,
                  });
                }
              },
            ],
          },
        },
      ],
    };

    useEffect(() => {
      if (!containerRef.current || width === 0) return;

      // Destroy existing chart
      if (chartRef.current) {
        chartRef.current.destroy();
        chartRef.current = null;
      }

      // Update width in options
      const updatedOpts = {
        ...opts,
        width: width || 800,
      };

      // Create new chart
      try {
        const chart = new uPlot(
          updatedOpts,
          seriesData as AlignedData,
          containerRef.current,
        );
        chartRef.current = chart;
      } catch (error) {
        console.error("Error creating uPlot chart:", error);
      }

      return () => {
        if (chartRef.current) {
          chartRef.current.destroy();
          chartRef.current = null;
        }
      };
    }, [
      width,
      height,
      JSON.stringify(seriesData),
      mode,
      interpolation,
      showLegend,
      showGrid,
      showPoints,
      fillOpacity,
      lineWidth,
      pointSize,
      yAxisLabel,
      xAxisLabel,
      JSON.stringify(thresholds),
      JSON.stringify(thresholdColors),
    ]);

    return (
      <div className="w-full" style={{ height: `${height}px` }}>
        <div ref={containerRef} className="w-full h-full" />
      </div>
    );
  },
);
TimeseriesComponent.displayName = "TimeseriesComponent";
