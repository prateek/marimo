/* Copyright 2024 Marimo. All rights reserved. */

import { z } from "zod";
import type { IPlugin, IPluginProps, Setter } from "@/plugins/types";
import React, { memo, useEffect, useRef, useState } from "react";
import uPlot from "uplot";
import "uplot/dist/uPlot.min.css";
import "./timeseries.css";
import { useDeepCompareMemoize } from "@/hooks/useDeepCompareMemoize";

interface TimeseriesData {
  data: Array<Record<string, any>>;
  x: string;
  y: string[];
  title?: string;
  height: number;
  colors: string[];
  lineWidth: number;
  pointSize: number;
  fillOpacity: number;
  showLegend: boolean;
  showGrid: boolean;
  showPoints: boolean;
  enableZoom: boolean;
  enablePan: boolean;
  enableCrosshair: boolean;
  yAxisLabels: Record<string, string>;
  timeFormat?: string;
  tooltipFormat?: string;
  stackSeries: boolean;
}

type TimeseriesValue = {
  time_range?: [string, string] | null;
  selected_points?: any[];
  zoom_range?: { min: number; max: number } | null;
};

export class TimeseriesPlugin
  implements IPlugin<TimeseriesValue, TimeseriesData>
{
  tagName = "marimo-timeseries";

  validator = z.object({
    data: z.array(z.record(z.string(), z.any())),
    x: z.string(),
    y: z.array(z.string()),
    title: z.string().optional(),
    height: z.number().default(400),
    colors: z.array(z.string()),
    lineWidth: z.number().default(2),
    pointSize: z.number().default(0),
    fillOpacity: z.number().default(0),
    showLegend: z.boolean().default(true),
    showGrid: z.boolean().default(true),
    showPoints: z.boolean().default(false),
    enableZoom: z.boolean().default(true),
    enablePan: z.boolean().default(true),
    enableCrosshair: z.boolean().default(true),
    yAxisLabels: z.record(z.string(), z.string()).default({}),
    timeFormat: z.string().optional(),
    tooltipFormat: z.string().optional(),
    stackSeries: z.boolean().default(false),
  });

  render(props: IPluginProps<TimeseriesValue, TimeseriesData>) {
    return (
      <TimeseriesComponent
        {...props.data}
        value={props.value}
        setValue={props.setValue}
      />
    );
  }
}

interface TimeseriesComponentProps extends TimeseriesData {
  value: TimeseriesValue;
  setValue: Setter<TimeseriesValue>;
}

const TimeseriesComponent: React.FC<TimeseriesComponentProps> = memo(
  ({
    data,
    x,
    y,
    title,
    height,
    colors,
    lineWidth,
    pointSize,
    fillOpacity,
    showLegend,
    showGrid,
    showPoints,
    enableZoom,
    enablePan,
    enableCrosshair,
    yAxisLabels,
    timeFormat,
    tooltipFormat,
    stackSeries,
    value,
    setValue,
  }: TimeseriesComponentProps) => {
    const containerRef = useRef<HTMLDivElement>(null);
    const plotRef = useRef<uPlot | null>(null);
    const [legendState, setLegendState] = useState<Record<string, boolean>>(
      () => {
        const initial: Record<string, boolean> = {};
        y.forEach((series) => {
          initial[series] = true;
        });
        return initial;
      }
    );

    // Memoize data to avoid unnecessary re-renders
    const memoizedData = useDeepCompareMemoize(data);

    useEffect(() => {
      if (!containerRef.current || !memoizedData || memoizedData.length === 0) {
        return;
      }

      // Convert data to uPlot format
      const timestamps: number[] = [];
      const seriesData: (number | null)[][] = y.map(() => []);

      memoizedData.forEach((row) => {
        const timeValue = row[x];
        let timestamp: number;

        if (typeof timeValue === "string") {
          timestamp = new Date(timeValue).getTime() / 1000;
        } else if (typeof timeValue === "number") {
          timestamp = timeValue;
        } else if (timeValue instanceof Date) {
          timestamp = timeValue.getTime() / 1000;
        } else {
          return;
        }

        timestamps.push(timestamp);

        y.forEach((seriesName, idx) => {
          const value = row[seriesName];
          seriesData[idx].push(
            value !== null && value !== undefined ? Number(value) : null
          );
        });
      });

      const plotData: uPlot.AlignedData = [timestamps, ...seriesData];

      // Build series configuration
      const series: uPlot.Series[] = [
        {
          label: x,
        },
      ];

      y.forEach((seriesName, idx) => {
        series.push({
          label: yAxisLabels[seriesName] || seriesName,
          stroke: colors[idx % colors.length],
          width: lineWidth,
          points: {
            show: showPoints,
            size: pointSize,
          },
          fill:
            fillOpacity > 0
              ? `${colors[idx % colors.length]}${Math.round(fillOpacity * 255)
                  .toString(16)
                  .padStart(2, "0")}`
              : undefined,
          show: legendState[seriesName],
        });
      });

      // Build axes configuration
      const axes: uPlot.Axis[] = [
        {
          stroke: "#aaa",
          grid: {
            show: showGrid,
            stroke: "#eee",
            width: 1,
          },
          values: (u, vals) => {
            return vals.map((v) => {
              const date = new Date(v * 1000);
              if (timeFormat) {
                return formatDate(date, timeFormat);
              }
              // Auto format based on time range
              const range = u.scales.x.max! - u.scales.x.min!;
              if (range < 60) {
                return date.toLocaleTimeString();
              } else if (range < 86400) {
                return date.toLocaleString(undefined, {
                  hour: "2-digit",
                  minute: "2-digit",
                });
              } else if (range < 604800) {
                return date.toLocaleDateString(undefined, {
                  month: "short",
                  day: "numeric",
                  hour: "2-digit",
                });
              } else {
                return date.toLocaleDateString(undefined, {
                  month: "short",
                  day: "numeric",
                });
              }
            });
          },
        },
        {
          stroke: "#aaa",
          grid: {
            show: showGrid,
            stroke: "#eee",
            width: 1,
          },
          values: (u, vals) => {
            return vals.map((v) => formatNumber(v));
          },
        },
      ];

      // Create tooltip element
      const tooltip = document.createElement("div");
      tooltip.className = "uplot-tooltip";
      tooltip.style.display = "none";
      containerRef.current.appendChild(tooltip);

      const opts: uPlot.Options = {
        width: containerRef.current.offsetWidth,
        height: height,
        series: series,
        axes: axes,
        cursor: {
          drag: {
            x: enableZoom,
            y: enableZoom,
          },
          sync: {
            key: "timeseries-sync",
          },
          points: {
            show: enableCrosshair,
          },
        },
        hooks: {
          setSelect: [
            (u) => {
              const { left, width } = u.select;
              if (width > 0) {
                const minX = u.posToVal(left, "x");
                const maxX = u.posToVal(left + width, "x");
                setValue({
                  ...value,
                  time_range: [
                    new Date(minX * 1000).toISOString(),
                    new Date(maxX * 1000).toISOString(),
                  ],
                  zoom_range: { min: minX, max: maxX },
                });
              }
            },
          ],
          setCursor: [
            (u) => {
              const { left } = u.cursor;
              const top = u.cursor.top;
              if (left === undefined || left < 0 || top === undefined || top < 0) {
                tooltip.style.display = "none";
                return;
              }

              const idx = u.cursor.idx;
              if (idx === null || idx === undefined) {
                tooltip.style.display = "none";
                return;
              }

              let tooltipContent = "";
              const timestamp = u.data[0][idx];
              if (timestamp !== undefined) {
                const date = new Date(timestamp * 1000);
                tooltipContent += `<div class="tooltip-time">${formatTooltipTime(
                  date,
                  tooltipFormat
                )}</div>`;
              }

              y.forEach((seriesName, seriesIdx) => {
                if (!legendState[seriesName]) {
                  return;
                }
                const value = u.data[seriesIdx + 1][idx];
                if (value !== null && value !== undefined) {
                  const color = colors[seriesIdx % colors.length];
                  tooltipContent += `
                    <div class="tooltip-series">
                      <span class="tooltip-color" style="background-color: ${color}"></span>
                      <span class="tooltip-label">${yAxisLabels[seriesName] || seriesName}:</span>
                      <span class="tooltip-value">${formatNumber(value)}</span>
                    </div>
                  `;
                }
              });

              tooltip.innerHTML = tooltipContent;
              tooltip.style.display = "block";

              // Position tooltip
              const rect = containerRef.current!.getBoundingClientRect();
              const tooltipRect = tooltip.getBoundingClientRect();
              let tooltipLeft = left + 10;
              let tooltipTop = top + 10;

              // Keep tooltip in bounds
              if (tooltipLeft + tooltipRect.width > rect.width) {
                tooltipLeft = left - tooltipRect.width - 10;
              }
              if (tooltipTop + tooltipRect.height > rect.height) {
                tooltipTop = top - tooltipRect.height - 10;
              }

              tooltip.style.left = `${tooltipLeft}px`;
              tooltip.style.top = `${tooltipTop}px`;
            },
          ],
        },
        plugins: [],
      };

      // Create the plot
      const plot = new uPlot(opts, plotData, containerRef.current);
      plotRef.current = plot;

      // Handle window resize
      const handleResize = () => {
        if (containerRef.current && plot) {
          plot.setSize({
            width: containerRef.current.offsetWidth,
            height: height,
          });
        }
      };

      window.addEventListener("resize", handleResize);

      return () => {
        window.removeEventListener("resize", handleResize);
        plot.destroy();
        tooltip.remove();
        plotRef.current = null;
      };
    }, [
      memoizedData,
      x,
      y,
      height,
      colors,
      lineWidth,
      pointSize,
      fillOpacity,
      showGrid,
      showPoints,
      enableZoom,
      enableCrosshair,
      yAxisLabels,
      timeFormat,
      tooltipFormat,
      legendState,
      setValue,
      value,
    ]);

    const handleLegendClick = (seriesName: string) => {
      setLegendState((prev) => ({
        ...prev,
        [seriesName]: !prev[seriesName],
      }));
    };

    const handleResetZoom = () => {
      if (plotRef.current) {
        plotRef.current.setScale("x", {
          min: plotRef.current.data[0][0],
          max: plotRef.current.data[0][plotRef.current.data[0].length - 1],
        });
        setValue({
          ...value,
          time_range: null,
          zoom_range: null,
        });
      }
    };

    return (
      <div className="timeseries-container">
        {title && <div className="timeseries-title">{title}</div>}
        <div className="timeseries-controls">
          {enableZoom && (
            <button
              onClick={handleResetZoom}
              className="timeseries-reset-button"
              title="Reset zoom"
            >
              Reset Zoom
            </button>
          )}
        </div>
        <div ref={containerRef} className="timeseries-plot" />
        {showLegend && (
          <div className="timeseries-legend">
            {y.map((seriesName, idx) => (
              <div
                key={seriesName}
                className={`legend-item ${!legendState[seriesName] ? "legend-item-disabled" : ""}`}
                onClick={() => handleLegendClick(seriesName)}
              >
                <span
                  className="legend-color"
                  style={{ backgroundColor: colors[idx % colors.length] }}
                />
                <span className="legend-label">
                  {yAxisLabels[seriesName] || seriesName}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    );
  }
);

TimeseriesComponent.displayName = "TimeseriesComponent";

// Helper functions
function formatDate(date: Date, format?: string): string {
  if (format) {
    // Simple format replacement
    return format
      .replace("YYYY", date.getFullYear().toString())
      .replace("MM", (date.getMonth() + 1).toString().padStart(2, "0"))
      .replace("DD", date.getDate().toString().padStart(2, "0"))
      .replace("HH", date.getHours().toString().padStart(2, "0"))
      .replace("mm", date.getMinutes().toString().padStart(2, "0"))
      .replace("ss", date.getSeconds().toString().padStart(2, "0"));
  }
  return date.toLocaleString();
}

function formatTooltipTime(date: Date, format?: string): string {
  if (format) {
    return formatDate(date, format);
  }
  return date.toLocaleString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

function formatNumber(value: number): string {
  if (Math.abs(value) >= 1e6) {
    return (value / 1e6).toFixed(2) + "M";
  } else if (Math.abs(value) >= 1e3) {
    return (value / 1e3).toFixed(2) + "K";
  } else if (Math.abs(value) < 0.01 && value !== 0) {
    return value.toExponential(2);
  } else {
    return value.toFixed(2);
  }
}
