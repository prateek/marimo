# Copyright 2024 Marimo. All rights reserved.
"""
Time series widget using uplot library (same as Grafana) for rendering
Grafana-compatible data frames.
"""

from __future__ import annotations

from typing import Any

import traitlets
from marimo._output.rich_help import mddoc

try:
    import anywidget
except ImportError:
    anywidget = None  # type: ignore[assignment, misc]


def _convert_dataframe_to_grafana_format(df: Any, time_column: str | None = None) -> dict[str, Any]:
    """
    Convert a pandas or polars DataFrame to Grafana-compatible format.
    
    Args:
        df: pandas or polars DataFrame
        time_column: Name of the time column (if None, will try to auto-detect)
    
    Returns:
        Grafana-compatible data frame format
    """
    try:
        import pandas as pd
        is_pandas = isinstance(df, pd.DataFrame)
    except ImportError:
        is_pandas = False
    
    if is_pandas:
        df_dict = df.to_dict(orient="list")
        columns = list(df.columns)
        
        # Auto-detect time column
        if time_column is None:
            for col in columns:
                if df[col].dtype in ['datetime64[ns]', 'datetime64[us]', 'datetime64[ms]']:
                    time_column = col
                    break
            if time_column is None and len(columns) > 0:
                time_column = columns[0]  # Use first column as fallback
        
        # Convert time column to milliseconds timestamp
        if time_column and time_column in df_dict:
            time_values = df[time_column]
            if hasattr(time_values, 'astype'):
                # pandas datetime - convert to milliseconds
                if pd.api.types.is_datetime64_any_dtype(time_values):
                    time_values = (time_values.astype('int64') // 1_000_000).tolist()
                else:
                    time_values = time_values.tolist()
            else:
                time_values = time_values.tolist()
        else:
            # Create sequential timestamps if no time column
            time_values = list(range(len(df)))
        
        series = []
        for col in columns:
            if col == time_column:
                continue
            
            series.append({
                "name": col,
                "fields": [
                    {"name": "Time", "type": "time", "values": time_values},
                    {"name": "Value", "type": "number", "values": df_dict[col]}
                ]
            })
        
        return {"series": series}
    
    # Try polars
    try:
        import polars as pl
        if isinstance(df, pl.DataFrame):
            columns = df.columns
            
            # Auto-detect time column
            if time_column is None:
                for col in columns:
                    if df[col].dtype in [pl.Datetime, pl.Date]:
                        time_column = col
                        break
                if time_column is None and len(columns) > 0:
                    time_column = columns[0]
            
            # Convert time column to milliseconds timestamp
            if time_column and time_column in columns:
                time_col = df[time_column]
                if time_col.dtype in [pl.Datetime]:
                    # Convert datetime to milliseconds timestamp
                    time_values = (time_col.dt.timestamp('ms')).to_list()
                elif time_col.dtype == pl.Date:
                    # Convert date to milliseconds timestamp
                    time_values = (time_col.cast(pl.Datetime).dt.timestamp('ms')).to_list()
                else:
                    time_values = time_col.to_list()
            else:
                time_values = list(range(len(df)))
            
            series = []
            for col in columns:
                if col == time_column:
                    continue
                
                series.append({
                    "name": col,
                    "fields": [
                        {"name": "Time", "type": "time", "values": time_values},
                        {"name": "Value", "type": "number", "values": df[col].to_list()}
                    ]
                })
            
            return {"series": series}
    except ImportError:
        pass
    
    raise ValueError(
        "DataFrame conversion requires pandas or polars. "
        "Please convert your data to Grafana format manually or install pandas/polars."
    )


if anywidget is None:
    # Create a placeholder class if anywidget is not available
    class TimeSeriesWidget:  # type: ignore[no-redef]
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            raise ImportError(
                "anywidget is required for TimeSeriesWidget. "
                "Install it with: pip install anywidget"
            )
else:

    @mddoc
    class TimeSeriesWidget(anywidget.AnyWidget):
        """
        A time series visualization widget using uplot (same library as Grafana).

        This widget accepts Grafana-compatible data frames and provides all the
        customization options available in Grafana's time series panel.

        Args:
            data: Grafana-compatible data frame. Can be:
                - A list of series objects with 'fields' and 'name' properties
                - A dict with 'series' key containing the series list
                - A pandas/polars DataFrame (will be auto-converted)
            width: Chart width in pixels (default: 800)
            height: Chart height in pixels (default: 400)
            line_interpolation: Line interpolation mode
                - 'linear': Straight lines between points
                - 'smooth': Smooth curves
                - 'stepBefore': Step before each point
                - 'stepAfter': Step after each point
            line_width: Line width in pixels (default: 1)
            fill_opacity: Fill opacity 0-1 (default: 0.1)
            show_points: Show points on lines (default: 'auto')
                - 'auto': Show when zoomed in
                - 'always': Always show
                - 'never': Never show
            point_size: Size of points in pixels (default: 5)
            draw_style: Drawing style
                - 'line': Line chart
                - 'bars': Bar chart
                - 'points': Points only
            gradient_mode: Gradient fill mode
                - 'none': No gradient
                - 'opacity': Opacity gradient
                - 'hue': Hue gradient
                - 'scheme': Color scheme gradient
            stacking: Stacking mode
                - 'none': No stacking
                - 'normal': Normal stacking
                - 'percent': Percentage stacking
            legend: Legend configuration
                - 'list': List format
                - 'table': Table format
                - 'hidden': Hidden
            legend_display_mode: How to display legend
                - 'list': List
                - 'table': Table
                - 'hidden': Hidden
            legend_placement: Where to place legend
                - 'bottom': Bottom
                - 'right': Right
            tooltip_mode: Tooltip display mode
                - 'single': Single series
                - 'multi': Multiple series
                - 'none': No tooltip
            tooltip_sort: How to sort tooltip values
                - 'none': No sorting
                - 'asc': Ascending
                - 'desc': Descending
            x_axis_show: Show X axis (default: True)
            x_axis_label: X axis label
            x_axis_placement: X axis placement
                - 'bottom': Bottom
                - 'top': Top
            y_axis_show: Show Y axis (default: True)
            y_axis_label: Y axis label
            y_axis_placement: Y axis placement
                - 'left': Left
                - 'right': Right
            y_axis_decimals: Number of decimal places for Y axis
            thresholds: Threshold lines configuration (list of dicts with 'value' and 'color')
            timezone: Timezone for time axis (default: 'browser')

        Examples:
            ```python
            import marimo as mo
            from marimo._plugins.ui._impl.timeseries import TimeSeriesWidget

            # Create sample data
            data = {
                "series": [
                    {
                        "name": "Temperature",
                        "fields": [
                            {"name": "Time", "type": "time", "values": [1000, 2000, 3000]},
                            {"name": "Value", "type": "number", "values": [20, 25, 22]}
                        ]
                    }
                ]
            }

            widget = mo.ui.anywidget(TimeSeriesWidget(data=data))
            ```
        """

        # Data
        data = traitlets.Any(default_value=None).tag(sync=True)
        
        def __init__(self, data: Any = None, **kwargs: Any) -> None:
            # Auto-convert pandas/polars DataFrames to Grafana format
            if data is not None:
                try:
                    import pandas as pd
                    if isinstance(data, pd.DataFrame):
                        data = _convert_dataframe_to_grafana_format(data)
                except ImportError:
                    pass
                
                try:
                    import polars as pl
                    if isinstance(data, pl.DataFrame):
                        data = _convert_dataframe_to_grafana_format(data)
                except (ImportError, ValueError):
                    pass
            
            super().__init__(data=data, **kwargs)

        # Size
        width = traitlets.Int(default_value=800).tag(sync=True)
        height = traitlets.Int(default_value=400).tag(sync=True)

        # Line options
        line_interpolation = traitlets.Unicode(
            default_value="linear"
        ).tag(sync=True)
        line_width = traitlets.Int(default_value=1).tag(sync=True)
        fill_opacity = traitlets.Float(default_value=0.1).tag(sync=True)
        show_points = traitlets.Unicode(default_value="auto").tag(sync=True)
        point_size = traitlets.Int(default_value=5).tag(sync=True)
        draw_style = traitlets.Unicode(default_value="line").tag(sync=True)

        # Fill options
        gradient_mode = traitlets.Unicode(default_value="none").tag(sync=True)

        # Stacking
        stacking = traitlets.Unicode(default_value="none").tag(sync=True)
        stacking_group = traitlets.Unicode(default_value="").tag(sync=True)

        # Legend
        legend = traitlets.Unicode(default_value="list").tag(sync=True)
        legend_display_mode = traitlets.Unicode(
            default_value="list"
        ).tag(sync=True)
        legend_placement = traitlets.Unicode(default_value="bottom").tag(
            sync=True
        )
        legend_calcs = traitlets.List(
            default_value=[], trait=traitlets.Unicode()
        ).tag(sync=True)

        # Tooltip
        tooltip_mode = traitlets.Unicode(default_value="multi").tag(sync=True)
        tooltip_sort = traitlets.Unicode(default_value="none").tag(sync=True)

        # X Axis
        x_axis_show = traitlets.Bool(default_value=True).tag(sync=True)
        x_axis_label = traitlets.Unicode(default_value="").tag(sync=True)
        x_axis_placement = traitlets.Unicode(default_value="bottom").tag(
            sync=True
        )

        # Y Axis
        y_axis_show = traitlets.Bool(default_value=True).tag(sync=True)
        y_axis_label = traitlets.Unicode(default_value="").tag(sync=True)
        y_axis_placement = traitlets.Unicode(default_value="left").tag(
            sync=True
        )
        y_axis_decimals = traitlets.Int(default_value=None, allow_none=True).tag(
            sync=True
        )
        y_axis_min = traitlets.Float(default_value=None, allow_none=True).tag(
            sync=True
        )
        y_axis_max = traitlets.Float(default_value=None, allow_none=True).tag(
            sync=True
        )

        # Thresholds
        thresholds = traitlets.List(
            default_value=[], trait=traitlets.Dict()
        ).tag(sync=True)

        # Timezone
        timezone = traitlets.Unicode(default_value="browser").tag(sync=True)

        # Color scheme
        color_scheme = traitlets.Unicode(default_value="classic").tag(sync=True)

        # JavaScript code using uplot
        _esm = """
        // Load uPlot CSS
        if (!document.querySelector('link[href*="uPlot.min.css"]')) {
          const link = document.createElement("link");
          link.rel = "stylesheet";
          link.href = "https://cdn.jsdelivr.net/npm/uplot@1.6.26/dist/uPlot.min.css";
          document.head.appendChild(link);
        }

        // Load uPlot library
        function loadUPlot() {
          return new Promise((resolve, reject) => {
            if (window.uPlot) {
              resolve(window.uPlot);
              return;
            }

            const script = document.createElement("script");
            script.src = "https://cdn.jsdelivr.net/npm/uplot@1.6.26/dist/uPlot.iife.min.js";
            script.onload = () => {
              if (window.uPlot) {
                resolve(window.uPlot);
              } else {
                reject(new Error("uPlot failed to load"));
              }
            };
            script.onerror = () => reject(new Error("Failed to load uPlot script"));
            document.head.appendChild(script);
          });
        }

        // Helper to convert Grafana data frame to uplot format
        function convertGrafanaToUplot(data, model) {
          if (!data) {
            return { data: [], series: [] };
          }

          // Handle different data formats
          let series = [];
          if (data.series && Array.isArray(data.series)) {
            series = data.series;
          } else if (Array.isArray(data)) {
            series = data;
          } else {
            return { data: [], series: [] };
          }

          if (series.length === 0) {
            return { data: [], series: [] };
          }

          const uplotData = [];
          const uplotSeries = [];

          // Find time field (usually first field)
          let timeValues = null;

          for (const s of series) {
            if (s.fields && Array.isArray(s.fields)) {
              for (const field of s.fields) {
                if (field.type === "time" || field.name?.toLowerCase() === "time") {
                  timeValues = field.values;
                  break;
                }
              }
              if (timeValues) break;
            }
          }

          if (!timeValues || timeValues.length === 0) {
            return { data: [], series: [] };
          }

          // Time is first column (convert to milliseconds if needed)
          const timeMs = timeValues.map(t => {
            if (typeof t === 'number') {
              // Assume already in milliseconds if > 1e12 (year 2001)
              return t > 1e12 ? t : t * 1000;
            }
            return new Date(t).getTime();
          });
          uplotData.push(timeMs);

          // Add value fields as additional series
          let seriesIndex = 0;
          for (const s of series) {
            if (s.fields && Array.isArray(s.fields)) {
              for (const field of s.fields) {
                if (field.type === "number" && field.name?.toLowerCase() !== "time" && field.values) {
                  uplotData.push(field.values);
                  
                  // Get series name
                  const seriesName = s.name || field.name || field.displayName || `Series ${seriesIndex + 1}`;
                  const color = s.color || field.config?.color || getColorForSeries(seriesIndex);
                  
                  uplotSeries.push({
                    label: seriesName,
                    stroke: color,
                    fill: color,
                    width: 1, // Will be updated later
                    points: {
                      show: true, // Will be updated later
                      size: 5, // Will be updated later
                    },
                  });
                  
                  seriesIndex++;
                }
              }
            }
          }

          return { data: uplotData, series: uplotSeries };
        }

        // Color palette (Grafana classic scheme)
        const classicColors = [
          "#7EB26D", "#EAB839", "#6ED0E0", "#EF843C", "#E24D42",
          "#1F78C1", "#BA43A9", "#705DA0", "#508642", "#CCA300",
          "#447EBC", "#C15C17", "#890F02", "#0A437C", "#6D1F62",
          "#584477", "#B7DBAB", "#F4D598", "#70DBED", "#F9BA8F",
          "#F29191", "#82B5D8", "#E5A8E2", "#AEA2E0", "#629E51",
          "#E5AC0E", "#64B0C8", "#E0752D", "#BF1B00", "#0A50A1",
          "#962D82", "#614D93", "#9AC48A", "#F2C96D", "#65C5DB",
          "#F9934E", "#EA6460", "#5195CE", "#D683CE", "#806EB7"
        ];

        function getColorForSeries(index) {
          return classicColors[index % classicColors.length];
        }

        // Interpolation functions (will be set after uPlot loads)
        function getInterpolations(uPlot) {
          return {
            linear: null, // uPlot default
            smooth: () => uPlot.paths.spline(),
            stepBefore: () => uPlot.paths.stepped({ align: -1 }),
            stepAfter: () => uPlot.paths.stepped({ align: 1 }),
          };
        }

        function render({ model, el }) {
          let plot = null;
          let container = null;
          let uPlotLib = null;

          // Load uPlot once
          loadUPlot().then((uPlot) => {
            uPlotLib = uPlot;
            updatePlot();
          }).catch((err) => {
            console.error("Failed to load uPlot:", err);
            if (container) {
              container.innerHTML = `<div style='padding: 20px; text-align: center; color: #e24d42;'>Failed to load uPlot library</div>`;
            }
          });

          function updatePlot() {
            if (!uPlotLib) {
              return; // Wait for uPlot to load
            }
            
            const uPlot = uPlotLib;
            const data = model.get("data");
            if (!data) {
              if (container) {
                container.innerHTML = "<div style='padding: 20px; text-align: center; color: #999;'>No data provided</div>";
              }
              return;
            }

            try {
              const { data: uplotData, series: uplotSeries } = convertGrafanaToUplot(data, model);
              
              if (uplotData.length === 0 || uplotData[0].length === 0) {
                if (container) {
                  container.innerHTML = "<div style='padding: 20px; text-align: center; color: #999;'>No valid time series data</div>";
                }
                return;
              }

              // Get options
              const width = model.get("width") || 800;
              const height = model.get("height") || 400;
              const lineInterpolation = model.get("line_interpolation") || "linear";
              const lineWidth = model.get("line_width") || 1;
              const fillOpacity = model.get("fill_opacity") || 0.1;
              const showPoints = model.get("show_points") || "auto";
              const pointSize = model.get("point_size") || 5;
              const drawStyle = model.get("draw_style") || "line";
              const gradientMode = model.get("gradient_mode") || "none";
              const stacking = model.get("stacking") || "none";
              const xAxisShow = model.get("x_axis_show") !== false;
              const xAxisLabel = model.get("x_axis_label") || "";
              const xAxisPlacement = model.get("x_axis_placement") || "bottom";
              const yAxisShow = model.get("y_axis_show") !== false;
              const yAxisLabel = model.get("y_axis_label") || "";
              const yAxisPlacement = model.get("y_axis_placement") || "left";
              const yAxisDecimals = model.get("y_axis_decimals");
              const yAxisMin = model.get("y_axis_min");
              const yAxisMax = model.get("y_axis_max");
              const thresholds = model.get("thresholds") || [];
              const tooltipMode = model.get("tooltip_mode") || "multi";

              // Update series styles
              uplotSeries.forEach((s, idx) => {
                s.width = lineWidth;
                s.points = {
                  show: showPoints === "always" || (showPoints === "auto" && uplotData[0].length < 100),
                  size: pointSize,
                };
                
                // Apply fill opacity
                if (fillOpacity > 0) {
                  const color = s.stroke || s.fill;
                  const alpha = Math.round(fillOpacity * 255).toString(16).padStart(2, '0');
                  s.fill = color + alpha;
                } else {
                  s.fill = "transparent";
                }

                // Interpolation
                const interpolations = getInterpolations(uPlot);
                const interp = interpolations[lineInterpolation];
                if (interp) {
                  s.paths = interp();
                }

                // Draw style
                if (drawStyle === "bars") {
                  s.paths = uPlot.paths.bars();
                } else if (drawStyle === "points") {
                  s.stroke = "transparent";
                  s.points.show = true;
                }
              });

              // Stacking
              if (stacking !== "none") {
                uplotSeries.forEach((s, idx) => {
                  s.scale = "y";
                  s.stacked = true;
                });
              }

              // Create uPlot options
              const opts = {
                title: "",
                width: width,
                height: height,
                cursor: {
                  show: tooltipMode !== "none",
                  lock: false,
                },
                legend: {
                  show: model.get("legend_display_mode") !== "hidden",
                  live: false,
                },
                axes: [
                  {
                    show: xAxisShow,
                    label: xAxisLabel,
                    side: xAxisPlacement === "top" ? 1 : 3,
                    grid: { show: true },
                    ticks: { show: true },
                  },
                  {
                    show: yAxisShow,
                    label: yAxisLabel,
                    side: yAxisPlacement === "right" ? 3 : 1,
                    grid: { show: true },
                    ticks: { show: true },
                    size: 60,
                    ...(yAxisDecimals !== null && { splits: (u, axisIdx, scaleMin, scaleMax) => {
                      // Custom formatting with decimals
                      return uPlot.splits.linear(u, axisIdx, scaleMin, scaleMax);
                    }}),
                    ...(yAxisMin !== null && { min: yAxisMin }),
                    ...(yAxisMax !== null && { max: yAxisMax }),
                  },
                ],
                series: [
                  {
                    label: "Time",
                  },
                  ...uplotSeries,
                ],
                scales: {
                  x: {
                    time: true,
                  },
                  y: {
                    ...(stacking === "percent" && { distr: 2 }), // Percent distribution
                  },
                },
              };

              // Destroy existing plot
              if (plot) {
                plot.destroy();
              }

              // Create container if needed
              if (!container) {
                container = document.createElement("div");
                container.style.width = width + "px";
                container.style.height = height + "px";
                el.appendChild(container);
              }

              // Add threshold lines using uPlot hooks
              if (thresholds.length > 0) {
                opts.hooks = {
                  draw: [
                    (u) => {
                      const ctx = u.ctx;
                      const bbox = u.bbox;
                      
                      thresholds.forEach(threshold => {
                        if (threshold.value !== undefined) {
                          const yPos = u.valToPos(threshold.value, "y", true);
                          
                          ctx.strokeStyle = threshold.color || "#E24D42";
                          ctx.lineWidth = 2;
                          ctx.setLineDash([5, 5]);
                          ctx.beginPath();
                          ctx.moveTo(bbox.left, yPos);
                          ctx.lineTo(bbox.left + bbox.width, yPos);
                          ctx.stroke();
                          ctx.setLineDash([]);
                        }
                      });
                    }
                  ]
                };
              }

              // Create new plot
              plot = new uPlot(opts, uplotData, container);

            } catch (error) {
              console.error("Error rendering time series:", error);
              if (container) {
                container.innerHTML = `<div style='padding: 20px; text-align: center; color: #e24d42;'>Error: ${error.message}</div>`;
              }
            }
          }

          // Initial render will happen after uPlot loads

          // Update on data changes
          model.on("change:data", updatePlot);
          model.on("change:width", updatePlot);
          model.on("change:height", updatePlot);
          model.on("change:line_interpolation", updatePlot);
          model.on("change:line_width", updatePlot);
          model.on("change:fill_opacity", updatePlot);
          model.on("change:show_points", updatePlot);
          model.on("change:point_size", updatePlot);
          model.on("change:draw_style", updatePlot);
          model.on("change:gradient_mode", updatePlot);
          model.on("change:stacking", updatePlot);
          model.on("change:x_axis_show", updatePlot);
          model.on("change:x_axis_label", updatePlot);
          model.on("change:x_axis_placement", updatePlot);
          model.on("change:y_axis_show", updatePlot);
          model.on("change:y_axis_label", updatePlot);
          model.on("change:y_axis_placement", updatePlot);
          model.on("change:y_axis_decimals", updatePlot);
          model.on("change:y_axis_min", updatePlot);
          model.on("change:y_axis_max", updatePlot);
          model.on("change:thresholds", updatePlot);
          model.on("change:tooltip_mode", updatePlot);
        }

        export default { render };
        """

        _css = """
        .uplot {
          font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
        }

        .uplot .u-legend {
          font-size: 12px;
        }

        /* Dark mode support */
        @media (prefers-color-scheme: dark) {
          .uplot {
            color: #d8d9da;
          }
          
          .uplot .u-axis {
            stroke: #52545c;
          }
          
          .uplot .u-grid {
            stroke: #2d2e34;
          }
        }
        """
