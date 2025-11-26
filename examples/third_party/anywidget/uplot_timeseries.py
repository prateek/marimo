# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "marimo",
#     "anywidget>=0.9.0",
#     "traitlets>=5.0.0",
#     "pandas",
#     "numpy",
# ]
# ///
"""
uPlot Time Series Widget for Marimo

A high-performance time series visualization widget using uPlot (the same library
Grafana uses). Provides Grafana-like customization options for time series data.

Features:
- High performance rendering (handles 100k+ points)
- Multiple series with individual styling
- Interactive zoom, pan, and cursor
- Thresholds and annotations
- Multiple Y-axes
- Legend with live values
- Grafana-style theming options

Usage:
    import marimo as mo
    from uplot_timeseries import TimeSeriesWidget

    # Create sample data
    timestamps = [...] # Unix timestamps in seconds
    values = [[...], [...]]  # List of series data

    widget = mo.ui.anywidget(TimeSeriesWidget(
        timestamps=timestamps,
        series=[
            {"label": "CPU", "data": values[0], "stroke": "#ff0000"},
            {"label": "Memory", "data": values[1], "stroke": "#00ff00"},
        ],
        title="System Metrics",
    ))
"""

from __future__ import annotations

from typing import Any, Literal

import anywidget
import traitlets

# TypeAlias for better documentation
DrawStyle = Literal["line", "bars", "points", "staircase", "smooth"]
LegendMode = Literal["list", "table", "hidden"]
TooltipMode = Literal["single", "all", "hidden"]
AxisPlacement = Literal["left", "right", "hidden"]
ScaleDistribution = Literal["linear", "log", "symlog"]
GradientMode = Literal["none", "opacity", "hue", "scheme"]


class TimeSeriesWidget(anywidget.AnyWidget):
    """
    A high-performance time series widget using uPlot.

    This widget provides Grafana-like visualization options for time series data,
    using the same underlying library (uPlot) that powers Grafana's time series panels.

    Attributes:
        timestamps: Unix timestamps in seconds (x-axis data)
        series: List of series configurations with data and styling options
        title: Chart title
        width: Chart width in pixels (or "auto" for responsive)
        height: Chart height in pixels
        theme: Color theme ("light" or "dark")
        show_legend: Whether to show the legend
        legend_mode: Legend display mode
        tooltip_mode: Tooltip display mode
        show_grid: Whether to show grid lines
        timezone: IANA timezone name for date formatting
        time_format: Custom time format string
        thresholds: List of threshold configurations
        annotations: List of annotation configurations
    """

    # JavaScript ESM module - uPlot integration
    _esm = """
    // Load uPlot from CDN
    const UPLOT_VERSION = "1.6.31";
    const UPLOT_CSS_URL = `https://unpkg.com/uplot@${UPLOT_VERSION}/dist/uPlot.min.css`;
    const UPLOT_JS_URL = `https://unpkg.com/uplot@${UPLOT_VERSION}/dist/uPlot.iife.min.js`;

    // Cache for uPlot loading
    let uPlotLoaded = null;

    async function loadUPlot() {
        if (uPlotLoaded) return uPlotLoaded;

        uPlotLoaded = new Promise((resolve, reject) => {
            // Load CSS
            if (!document.querySelector(`link[href="${UPLOT_CSS_URL}"]`)) {
                const link = document.createElement("link");
                link.rel = "stylesheet";
                link.href = UPLOT_CSS_URL;
                document.head.appendChild(link);
            }

            // Load JS
            if (window.uPlot) {
                resolve(window.uPlot);
                return;
            }

            const script = document.createElement("script");
            script.src = UPLOT_JS_URL;
            script.onload = () => resolve(window.uPlot);
            script.onerror = reject;
            document.head.appendChild(script);
        });

        return uPlotLoaded;
    }

    // Path builders for different draw styles
    function getPathBuilder(uPlot, style, smooth) {
        switch (style) {
            case "bars":
                return uPlot.paths.bars({ size: [0.6, 100] });
            case "points":
                return () => null; // Points only, no lines
            case "staircase":
                return uPlot.paths.stepped({ align: 1 });
            case "smooth":
                return uPlot.paths.spline();
            case "line":
            default:
                return smooth ? uPlot.paths.spline() : uPlot.paths.linear();
        }
    }

    // Format bytes to human readable
    function formatBytes(bytes, decimals = 2) {
        if (bytes === 0) return '0 B';
        const k = 1024;
        const dm = decimals < 0 ? 0 : decimals;
        const sizes = ['B', 'KB', 'MB', 'GB', 'TB', 'PB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
    }

    // Format duration
    function formatDuration(seconds) {
        if (seconds < 60) return seconds.toFixed(1) + 's';
        if (seconds < 3600) return (seconds / 60).toFixed(1) + 'm';
        if (seconds < 86400) return (seconds / 3600).toFixed(1) + 'h';
        return (seconds / 86400).toFixed(1) + 'd';
    }

    // Format percent
    function formatPercent(val) {
        return val.toFixed(1) + '%';
    }

    // Get value formatter based on unit
    function getValueFormatter(unit) {
        switch (unit) {
            case "bytes": return formatBytes;
            case "duration": return formatDuration;
            case "percent": return formatPercent;
            case "short":
                return (val) => {
                    if (Math.abs(val) >= 1e9) return (val / 1e9).toFixed(1) + 'B';
                    if (Math.abs(val) >= 1e6) return (val / 1e6).toFixed(1) + 'M';
                    if (Math.abs(val) >= 1e3) return (val / 1e3).toFixed(1) + 'K';
                    return val.toFixed(2);
                };
            default:
                return (val) => val.toFixed(2);
        }
    }

    // Create threshold plugin
    function thresholdsPlugin(thresholds, theme) {
        return {
            hooks: {
                drawClear: (u) => {
                    if (!thresholds || thresholds.length === 0) return;

                    const ctx = u.ctx;
                    const { left, top, width, height } = u.bbox;

                    // Sort thresholds by value
                    const sorted = [...thresholds].sort((a, b) => a.value - b.value);

                    sorted.forEach((threshold, i) => {
                        const y = u.valToPos(threshold.value, "y", true);
                        if (y < top || y > top + height) return;

                        // Draw fill region if specified
                        if (threshold.fill) {
                            ctx.save();
                            ctx.fillStyle = threshold.fill;
                            const nextY = i < sorted.length - 1
                                ? u.valToPos(sorted[i + 1].value, "y", true)
                                : top;
                            ctx.fillRect(left, Math.min(y, nextY), width, Math.abs(y - nextY));
                            ctx.restore();
                        }

                        // Draw line
                        if (threshold.line !== false) {
                            ctx.save();
                            ctx.strokeStyle = threshold.color || (theme === "dark" ? "#ff5555" : "#cc0000");
                            ctx.lineWidth = threshold.lineWidth || 1;
                            if (threshold.dash) {
                                ctx.setLineDash(threshold.dash);
                            }
                            ctx.beginPath();
                            ctx.moveTo(left, y);
                            ctx.lineTo(left + width, y);
                            ctx.stroke();
                            ctx.restore();
                        }

                        // Draw label
                        if (threshold.label) {
                            ctx.save();
                            ctx.fillStyle = threshold.color || (theme === "dark" ? "#ff5555" : "#cc0000");
                            ctx.font = "11px system-ui, sans-serif";
                            ctx.textAlign = threshold.labelPosition === "right" ? "right" : "left";
                            const labelX = threshold.labelPosition === "right" ? left + width - 4 : left + 4;
                            ctx.fillText(threshold.label, labelX, y - 4);
                            ctx.restore();
                        }
                    });
                }
            }
        };
    }

    // Create annotations plugin
    function annotationsPlugin(annotations, theme) {
        return {
            hooks: {
                draw: (u) => {
                    if (!annotations || annotations.length === 0) return;

                    const ctx = u.ctx;
                    const { left, top, width, height } = u.bbox;

                    annotations.forEach(annotation => {
                        const x = u.valToPos(annotation.time, "x", true);
                        if (x < left || x > left + width) return;

                        ctx.save();

                        // Draw vertical line
                        ctx.strokeStyle = annotation.color || (theme === "dark" ? "#ffaa00" : "#cc8800");
                        ctx.lineWidth = annotation.lineWidth || 1;
                        if (annotation.dash) {
                            ctx.setLineDash(annotation.dash);
                        }
                        ctx.beginPath();
                        ctx.moveTo(x, top);
                        ctx.lineTo(x, top + height);
                        ctx.stroke();

                        // Draw marker
                        if (annotation.marker !== false) {
                            ctx.fillStyle = annotation.color || (theme === "dark" ? "#ffaa00" : "#cc8800");
                            ctx.beginPath();
                            ctx.moveTo(x, top);
                            ctx.lineTo(x - 6, top - 10);
                            ctx.lineTo(x + 6, top - 10);
                            ctx.closePath();
                            ctx.fill();
                        }

                        // Draw text
                        if (annotation.text) {
                            ctx.fillStyle = theme === "dark" ? "#ffffff" : "#000000";
                            ctx.font = "11px system-ui, sans-serif";
                            ctx.textAlign = "center";
                            ctx.fillText(annotation.text, x, top - 14);
                        }

                        ctx.restore();
                    });
                }
            }
        };
    }

    // Create zoom/selection plugin with sync support
    function zoomPlugin(onZoom) {
        return {
            hooks: {
                setSelect: (u) => {
                    const { left, width } = u.select;
                    if (width > 0) {
                        const xMin = u.posToVal(left, "x");
                        const xMax = u.posToVal(left + width, "x");
                        onZoom({ min: xMin, max: xMax });
                    }
                }
            }
        };
    }

    // Create tooltip plugin
    function tooltipPlugin(tooltipMode, theme, unit, series) {
        let tooltip = null;

        return {
            hooks: {
                init: (u) => {
                    tooltip = document.createElement("div");
                    tooltip.className = "uplot-tooltip";
                    tooltip.style.cssText = `
                        display: none;
                        position: absolute;
                        padding: 8px 12px;
                        border-radius: 4px;
                        font-size: 12px;
                        font-family: system-ui, sans-serif;
                        pointer-events: none;
                        z-index: 1000;
                        box-shadow: 0 2px 8px rgba(0,0,0,0.15);
                        max-width: 300px;
                        background: ${theme === "dark" ? "#1f1f1f" : "#ffffff"};
                        color: ${theme === "dark" ? "#e0e0e0" : "#333333"};
                        border: 1px solid ${theme === "dark" ? "#333" : "#ddd"};
                    `;
                    u.root.appendChild(tooltip);
                },
                setCursor: (u) => {
                    if (tooltipMode === "hidden" || !tooltip) {
                        if (tooltip) tooltip.style.display = "none";
                        return;
                    }

                    const { idx } = u.cursor;
                    if (idx == null) {
                        tooltip.style.display = "none";
                        return;
                    }

                    const timestamp = u.data[0][idx];
                    const date = new Date(timestamp * 1000);
                    const timeStr = date.toLocaleString();

                    const formatter = getValueFormatter(unit);
                    let html = `<div style="margin-bottom:4px;font-weight:500;border-bottom:1px solid ${theme === "dark" ? "#444" : "#ddd"};padding-bottom:4px">${timeStr}</div>`;

                    const seriesToShow = tooltipMode === "all"
                        ? u.series.slice(1)
                        : [u.series[u.cursor.idxs?.findIndex((v, i) => i > 0 && v != null) ?? 1]];

                    seriesToShow.forEach((s, i) => {
                        if (!s || !s.show) return;
                        const seriesIdx = tooltipMode === "all" ? i + 1 : u.series.indexOf(s);
                        const val = u.data[seriesIdx]?.[idx];
                        if (val == null) return;

                        const seriesConfig = series[seriesIdx - 1] || {};
                        const color = s.stroke || "#888";
                        html += `
                            <div style="display:flex;align-items:center;gap:6px;margin-top:2px">
                                <span style="width:10px;height:10px;border-radius:50%;background:${color}"></span>
                                <span style="flex:1">${s.label || `Series ${seriesIdx}`}</span>
                                <span style="font-weight:500">${formatter(val)}</span>
                            </div>
                        `;
                    });

                    tooltip.innerHTML = html;
                    tooltip.style.display = "block";

                    // Position tooltip
                    const { left, top } = u.cursor;
                    const rect = u.root.getBoundingClientRect();
                    const tooltipRect = tooltip.getBoundingClientRect();

                    let tooltipLeft = left + 15;
                    let tooltipTop = top + 15;

                    if (tooltipLeft + tooltipRect.width > rect.width) {
                        tooltipLeft = left - tooltipRect.width - 15;
                    }
                    if (tooltipTop + tooltipRect.height > rect.height) {
                        tooltipTop = top - tooltipRect.height - 15;
                    }

                    tooltip.style.left = tooltipLeft + "px";
                    tooltip.style.top = tooltipTop + "px";
                },
                destroy: () => {
                    if (tooltip) tooltip.remove();
                }
            }
        };
    }

    // Create crosshair sync plugin
    function cursorSyncPlugin(syncKey) {
        return {
            hooks: {
                init: (u) => {
                    // Register with sync group
                    if (syncKey) {
                        const sync = uPlot.sync(syncKey);
                        sync.sub(u);
                    }
                }
            }
        };
    }

    function render({ model, el }) {
        let chart = null;
        let container = null;

        async function createChart() {
            const uPlot = await loadUPlot();

            // Clean up existing chart
            if (chart) {
                chart.destroy();
                chart = null;
            }
            if (container) {
                container.remove();
            }

            // Get model values
            const timestamps = model.get("timestamps") || [];
            const seriesConfig = model.get("series") || [];
            const title = model.get("title") || "";
            const widthVal = model.get("width") || "auto";
            const height = model.get("height") || 300;
            const theme = model.get("theme") || "light";
            const showLegend = model.get("show_legend") !== false;
            const legendMode = model.get("legend_mode") || "list";
            const tooltipMode = model.get("tooltip_mode") || "all";
            const showGrid = model.get("show_grid") !== false;
            const timezone = model.get("timezone") || undefined;
            const thresholds = model.get("thresholds") || [];
            const annotations = model.get("annotations") || [];
            const unit = model.get("unit") || "";
            const yAxisConfig = model.get("y_axis") || {};
            const xAxisConfig = model.get("x_axis") || {};
            const syncKey = model.get("sync_key") || null;
            const zoomEnabled = model.get("zoom_enabled") !== false;

            if (timestamps.length === 0) {
                el.innerHTML = '<div style="padding:20px;color:#888;text-align:center">No data</div>';
                return;
            }

            // Create container
            container = document.createElement("div");
            container.className = `uplot-container uplot-theme-${theme}`;
            container.style.cssText = `
                width: 100%;
                background: ${theme === "dark" ? "#111217" : "#ffffff"};
                border-radius: 4px;
                padding: 8px;
            `;
            el.innerHTML = "";
            el.appendChild(container);

            // Calculate width
            const actualWidth = widthVal === "auto"
                ? container.clientWidth || 600
                : parseInt(widthVal);

            // Build data array [timestamps, ...seriesData]
            const data = [timestamps];
            seriesConfig.forEach(s => {
                data.push(s.data || []);
            });

            // Build series options
            const seriesOpts = [
                { label: "Time" }, // x-axis series
                ...seriesConfig.map((s, i) => {
                    const valueFormatter = getValueFormatter(s.unit || unit);
                    return {
                        label: s.label || `Series ${i + 1}`,
                        stroke: s.stroke || s.color || `hsl(${i * 137.5 % 360}, 70%, 50%)`,
                        fill: s.fill || (s.fillOpacity ? s.stroke + Math.round(s.fillOpacity * 255).toString(16).padStart(2, '0') : undefined),
                        width: s.lineWidth ?? s.width ?? 2,
                        dash: s.dash,
                        points: s.showPoints ? { show: true, size: s.pointSize || 4 } : { show: false },
                        paths: getPathBuilder(uPlot, s.drawStyle || "line", s.lineInterpolation === "smooth"),
                        scale: s.yAxis || "y",
                        show: s.show !== false,
                        spanGaps: s.spanNulls ?? true,
                        value: (u, val) => val == null ? "-" : valueFormatter(val),
                    };
                })
            ];

            // Build scales
            const scales = {
                x: { time: true },
                y: {
                    auto: yAxisConfig.auto !== false,
                    range: yAxisConfig.min != null && yAxisConfig.max != null
                        ? [yAxisConfig.min, yAxisConfig.max]
                        : undefined,
                    distr: yAxisConfig.scaleDistribution === "log" ? 3 : 1,
                }
            };

            // Check for secondary y-axis
            const hasSecondaryY = seriesConfig.some(s => s.yAxis === "y2");
            if (hasSecondaryY) {
                scales.y2 = {
                    auto: true,
                    side: 1, // right side
                };
            }

            // Build axes
            const valueFormatter = getValueFormatter(unit);
            const axes = [
                {
                    // X-axis (time)
                    stroke: theme === "dark" ? "#888" : "#666",
                    grid: {
                        show: showGrid,
                        stroke: theme === "dark" ? "#333" : "#eee",
                        width: 1,
                    },
                    ticks: {
                        stroke: theme === "dark" ? "#444" : "#ddd",
                        width: 1,
                    },
                    label: xAxisConfig.label,
                    labelSize: xAxisConfig.label ? 20 : 0,
                    size: xAxisConfig.size || 50,
                },
                {
                    // Y-axis
                    stroke: theme === "dark" ? "#888" : "#666",
                    grid: {
                        show: showGrid,
                        stroke: theme === "dark" ? "#333" : "#eee",
                        width: 1,
                    },
                    ticks: {
                        stroke: theme === "dark" ? "#444" : "#ddd",
                        width: 1,
                    },
                    label: yAxisConfig.label,
                    labelSize: yAxisConfig.label ? 20 : 0,
                    size: yAxisConfig.size || 60,
                    values: (u, vals) => vals.map(v => valueFormatter(v)),
                    side: yAxisConfig.placement === "right" ? 1 : 3,
                    show: yAxisConfig.placement !== "hidden",
                }
            ];

            // Add secondary y-axis if needed
            if (hasSecondaryY) {
                const y2Config = model.get("y2_axis") || {};
                const y2Formatter = getValueFormatter(y2Config.unit || unit);
                axes.push({
                    scale: "y2",
                    side: 1,
                    stroke: theme === "dark" ? "#888" : "#666",
                    grid: { show: false },
                    ticks: {
                        stroke: theme === "dark" ? "#444" : "#ddd",
                        width: 1,
                    },
                    label: y2Config.label,
                    labelSize: y2Config.label ? 20 : 0,
                    size: y2Config.size || 60,
                    values: (u, vals) => vals.map(v => y2Formatter(v)),
                });
            }

            // Build plugins
            const plugins = [];

            if (thresholds.length > 0) {
                plugins.push(thresholdsPlugin(thresholds, theme));
            }

            if (annotations.length > 0) {
                plugins.push(annotationsPlugin(annotations, theme));
            }

            plugins.push(tooltipPlugin(tooltipMode, theme, unit, seriesConfig));

            if (syncKey) {
                plugins.push(cursorSyncPlugin(syncKey));
            }

            if (zoomEnabled) {
                plugins.push(zoomPlugin((range) => {
                    model.set("zoom_range", range);
                    model.save_changes();
                }));
            }

            // Chart options
            const opts = {
                title: title,
                width: actualWidth,
                height: height,
                tzDate: timezone ? (ts) => uPlot.tzDate(new Date(ts * 1000), timezone) : undefined,
                series: seriesOpts,
                scales: scales,
                axes: axes,
                plugins: plugins,
                legend: {
                    show: showLegend && legendMode !== "hidden",
                    live: true,
                    isolate: true,
                },
                cursor: {
                    sync: syncKey ? { key: syncKey } : undefined,
                    focus: { prox: 30 },
                    drag: {
                        x: zoomEnabled,
                        y: false,
                        setScale: true,
                    },
                },
                select: {
                    show: zoomEnabled,
                },
                hooks: {
                    setSeries: [(u, seriesIdx, opts) => {
                        // Sync series visibility back to Python
                        const visibility = u.series.slice(1).map(s => s.show);
                        model.set("series_visibility", visibility);
                        model.save_changes();
                    }],
                    setScale: [(u, key) => {
                        if (key === "x") {
                            const range = u.scales.x;
                            model.set("visible_range", { min: range.min, max: range.max });
                            model.save_changes();
                        }
                    }]
                }
            };

            // Apply theme-specific styling
            if (theme === "dark") {
                opts.axes = opts.axes.map(axis => ({
                    ...axis,
                    font: "12px system-ui, sans-serif",
                    labelFont: "bold 12px system-ui, sans-serif",
                }));
            }

            // Create chart
            chart = new uPlot(opts, data, container);

            // Handle resize
            const resizeObserver = new ResizeObserver(entries => {
                if (chart && widthVal === "auto") {
                    const newWidth = entries[0].contentRect.width;
                    if (newWidth > 0 && Math.abs(newWidth - chart.width) > 10) {
                        chart.setSize({ width: newWidth, height: height });
                    }
                }
            });
            resizeObserver.observe(container);

            // Store observer for cleanup
            container._resizeObserver = resizeObserver;
        }

        // Initial render
        createChart();

        // Watch for changes
        const watchProps = [
            "timestamps", "series", "title", "width", "height", "theme",
            "show_legend", "legend_mode", "tooltip_mode", "show_grid",
            "timezone", "thresholds", "annotations", "unit", "y_axis",
            "x_axis", "y2_axis", "sync_key", "zoom_enabled"
        ];

        watchProps.forEach(prop => {
            model.on(`change:${prop}`, () => createChart());
        });

        // Cleanup
        return () => {
            if (chart) {
                chart.destroy();
            }
            if (container?._resizeObserver) {
                container._resizeObserver.disconnect();
            }
        };
    }

    export default { render };
    """

    # CSS styles
    _css = """
    .uplot-container {
        font-family: system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    }

    .uplot-theme-dark .u-title {
        color: #e0e0e0 !important;
    }

    .uplot-theme-light .u-title {
        color: #333333 !important;
    }

    .uplot-theme-dark .u-legend {
        color: #c0c0c0 !important;
    }

    .uplot-theme-dark .u-legend .u-series:first-child {
        display: none;
    }

    .uplot-theme-light .u-legend .u-series:first-child {
        display: none;
    }

    .u-legend {
        text-align: left !important;
        padding: 8px !important;
        font-size: 12px !important;
    }

    .u-legend .u-series {
        padding: 2px 8px !important;
    }

    .u-legend .u-marker {
        width: 12px !important;
        height: 12px !important;
        border-radius: 2px !important;
    }

    .u-legend .u-value {
        font-variant-numeric: tabular-nums;
        min-width: 60px;
        display: inline-block;
        text-align: right;
    }

    .u-select {
        background: rgba(100, 150, 255, 0.15) !important;
    }

    .uplot-theme-dark .u-select {
        background: rgba(100, 150, 255, 0.25) !important;
    }

    .u-cursor-x, .u-cursor-y {
        border-color: rgba(128, 128, 128, 0.5) !important;
    }
    """

    # Traitlets - sync'd properties between Python and JavaScript

    # Data
    timestamps = traitlets.List([], help="Unix timestamps in seconds").tag(sync=True)
    series = traitlets.List([], help="List of series configurations").tag(sync=True)

    # Layout
    title = traitlets.Unicode("", help="Chart title").tag(sync=True)
    width = traitlets.Union([traitlets.Unicode(), traitlets.Int()], default_value="auto",
                            help="Chart width (pixels or 'auto')").tag(sync=True)
    height = traitlets.Int(300, help="Chart height in pixels").tag(sync=True)

    # Appearance
    theme = traitlets.Unicode("light", help="Color theme: 'light' or 'dark'").tag(sync=True)
    show_legend = traitlets.Bool(True, help="Show legend").tag(sync=True)
    legend_mode = traitlets.Unicode("list", help="Legend mode: 'list', 'table', or 'hidden'").tag(sync=True)
    tooltip_mode = traitlets.Unicode("all", help="Tooltip mode: 'single', 'all', or 'hidden'").tag(sync=True)
    show_grid = traitlets.Bool(True, help="Show grid lines").tag(sync=True)

    # Time handling
    timezone = traitlets.Unicode("", help="IANA timezone name").tag(sync=True)
    time_format = traitlets.Unicode("", help="Custom time format").tag(sync=True)

    # Units and formatting
    unit = traitlets.Unicode("", help="Value unit: 'bytes', 'percent', 'duration', 'short', or ''").tag(sync=True)

    # Axes configuration
    x_axis = traitlets.Dict({}, help="X-axis configuration").tag(sync=True)
    y_axis = traitlets.Dict({}, help="Y-axis configuration").tag(sync=True)
    y2_axis = traitlets.Dict({}, help="Secondary Y-axis configuration").tag(sync=True)

    # Overlays
    thresholds = traitlets.List([], help="Threshold line configurations").tag(sync=True)
    annotations = traitlets.List([], help="Annotation configurations").tag(sync=True)

    # Interactivity
    sync_key = traitlets.Unicode("", help="Sync key for cursor sync across charts").tag(sync=True)
    zoom_enabled = traitlets.Bool(True, help="Enable zoom/pan").tag(sync=True)

    # State (read-only outputs from widget)
    zoom_range = traitlets.Dict({}, help="Current zoom range").tag(sync=True)
    visible_range = traitlets.Dict({}, help="Current visible range").tag(sync=True)
    series_visibility = traitlets.List([], help="Series visibility states").tag(sync=True)

    def __init__(
        self,
        timestamps: list[float] | None = None,
        series: list[dict[str, Any]] | None = None,
        *,
        title: str = "",
        width: int | str = "auto",
        height: int = 300,
        theme: Literal["light", "dark"] = "light",
        show_legend: bool = True,
        legend_mode: LegendMode = "list",
        tooltip_mode: TooltipMode = "all",
        show_grid: bool = True,
        timezone: str = "",
        unit: str = "",
        x_axis: dict[str, Any] | None = None,
        y_axis: dict[str, Any] | None = None,
        y2_axis: dict[str, Any] | None = None,
        thresholds: list[dict[str, Any]] | None = None,
        annotations: list[dict[str, Any]] | None = None,
        sync_key: str = "",
        zoom_enabled: bool = True,
        **kwargs,
    ):
        """
        Create a time series chart widget.

        Args:
            timestamps: Unix timestamps in seconds for the x-axis
            series: List of series configurations. Each series dict can contain:
                - data: List of values (required)
                - label: Series name
                - stroke/color: Line color (CSS color string)
                - fill: Fill color (for area charts)
                - fillOpacity: Fill opacity (0-1)
                - lineWidth/width: Line width in pixels
                - dash: Line dash pattern [dashLength, gapLength]
                - drawStyle: "line", "bars", "points", "staircase", "smooth"
                - lineInterpolation: "linear" or "smooth"
                - showPoints: Whether to show data points
                - pointSize: Size of data points in pixels
                - yAxis: "y" (left) or "y2" (right) axis
                - unit: Override unit for this series
                - show: Whether series is visible (default True)
                - spanNulls: Connect points across null values

            title: Chart title
            width: Chart width in pixels or "auto" for responsive
            height: Chart height in pixels
            theme: "light" or "dark"
            show_legend: Show the legend
            legend_mode: "list", "table", or "hidden"
            tooltip_mode: "single" (focused series), "all", or "hidden"
            show_grid: Show grid lines
            timezone: IANA timezone name (e.g., "America/New_York")
            unit: Value unit for formatting: "bytes", "percent", "duration", "short"
            x_axis: X-axis config dict:
                - label: Axis label
                - size: Axis size in pixels
            y_axis: Y-axis config dict:
                - label: Axis label
                - min: Minimum value (auto if not set)
                - max: Maximum value (auto if not set)
                - placement: "left", "right", or "hidden"
                - scaleDistribution: "linear" or "log"
                - size: Axis size in pixels
            y2_axis: Secondary Y-axis config (same options as y_axis)
            thresholds: List of threshold configs:
                - value: Threshold value (required)
                - color: Line/label color
                - label: Threshold label
                - labelPosition: "left" or "right"
                - fill: Fill color for region
                - line: Show line (default True)
                - lineWidth: Line width
                - dash: Line dash pattern
            annotations: List of annotation configs:
                - time: Unix timestamp (required)
                - text: Annotation text
                - color: Line/marker color
                - marker: Show marker (default True)
                - lineWidth: Line width
                - dash: Line dash pattern
            sync_key: Key for syncing cursor across multiple charts
            zoom_enabled: Enable zoom and pan interaction
        """
        super().__init__(**kwargs)

        self.timestamps = list(timestamps) if timestamps else []
        self.series = list(series) if series else []
        self.title = title
        self.width = width
        self.height = height
        self.theme = theme
        self.show_legend = show_legend
        self.legend_mode = legend_mode
        self.tooltip_mode = tooltip_mode
        self.show_grid = show_grid
        self.timezone = timezone
        self.unit = unit
        self.x_axis = x_axis or {}
        self.y_axis = y_axis or {}
        self.y2_axis = y2_axis or {}
        self.thresholds = thresholds or []
        self.annotations = annotations or []
        self.sync_key = sync_key
        self.zoom_enabled = zoom_enabled

    def set_data(
        self,
        timestamps: list[float],
        series_data: list[list[float]] | None = None,
    ) -> None:
        """
        Update the chart data.

        Args:
            timestamps: New timestamps
            series_data: Optional list of data arrays for each series.
                        If provided, updates each series' data in order.
        """
        self.timestamps = list(timestamps)
        if series_data:
            new_series = []
            for i, data in enumerate(series_data):
                if i < len(self.series):
                    s = dict(self.series[i])
                    s["data"] = list(data)
                    new_series.append(s)
                else:
                    new_series.append({"data": list(data)})
            self.series = new_series

    def add_series(
        self,
        data: list[float],
        label: str = "",
        color: str = "",
        **kwargs,
    ) -> None:
        """
        Add a new series to the chart.

        Args:
            data: Series values
            label: Series label
            color: Line color
            **kwargs: Additional series options (fill, lineWidth, drawStyle, etc.)
        """
        series_config = {"data": list(data)}
        if label:
            series_config["label"] = label
        if color:
            series_config["stroke"] = color
        series_config.update(kwargs)
        self.series = self.series + [series_config]

    def add_threshold(
        self,
        value: float,
        color: str = "#ff0000",
        label: str = "",
        fill: str = "",
        **kwargs,
    ) -> None:
        """
        Add a threshold line to the chart.

        Args:
            value: Threshold value
            color: Line/label color
            label: Threshold label
            fill: Fill color for region above threshold
            **kwargs: Additional options (lineWidth, dash, labelPosition)
        """
        threshold = {"value": value, "color": color}
        if label:
            threshold["label"] = label
        if fill:
            threshold["fill"] = fill
        threshold.update(kwargs)
        self.thresholds = self.thresholds + [threshold]

    def add_annotation(
        self,
        time: float,
        text: str = "",
        color: str = "#ff8800",
        **kwargs,
    ) -> None:
        """
        Add an annotation marker to the chart.

        Args:
            time: Unix timestamp for the annotation
            text: Annotation text
            color: Line/marker color
            **kwargs: Additional options (marker, lineWidth, dash)
        """
        annotation = {"time": time, "color": color}
        if text:
            annotation["text"] = text
        annotation.update(kwargs)
        self.annotations = self.annotations + [annotation]

    def reset_zoom(self) -> None:
        """Reset zoom to show all data."""
        self.zoom_range = {}
        self.visible_range = {}

    @classmethod
    def from_dataframe(
        cls,
        df,
        time_column: str | None = None,
        value_columns: list[str] | None = None,
        **kwargs,
    ) -> TimeSeriesWidget:
        """
        Create a TimeSeriesWidget from a pandas or polars DataFrame.

        Args:
            df: DataFrame with time series data
            time_column: Name of the timestamp column. If None, uses the index
                        or first datetime-like column.
            value_columns: List of columns to plot. If None, plots all numeric columns.
            **kwargs: Additional widget options

        Returns:
            TimeSeriesWidget instance
        """
        import numpy as np

        # Try to import pandas/polars
        try:
            import pandas as pd
            is_pandas = isinstance(df, pd.DataFrame)
        except ImportError:
            is_pandas = False

        try:
            import polars as pl
            is_polars = isinstance(df, pl.DataFrame)
        except ImportError:
            is_polars = False

        if is_polars:
            # Convert polars to pandas for uniform handling
            df = df.to_pandas()
            is_pandas = True

        if not is_pandas:
            raise ValueError("DataFrame must be a pandas or polars DataFrame")

        # Find time column
        if time_column:
            timestamps = df[time_column]
        elif df.index.dtype.kind in ['M', 'datetime64']:  # datetime index
            timestamps = df.index
        else:
            # Look for datetime column
            datetime_cols = df.select_dtypes(include=['datetime64']).columns
            if len(datetime_cols) > 0:
                time_column = datetime_cols[0]
                timestamps = df[time_column]
            else:
                raise ValueError("Could not find a datetime column. Please specify time_column.")

        # Convert timestamps to unix seconds
        if hasattr(timestamps, 'astype'):
            ts_values = timestamps.astype('int64') / 1e9
        else:
            ts_values = [t.timestamp() for t in timestamps]
        ts_list = list(ts_values)

        # Find value columns
        if value_columns is None:
            # Use all numeric columns except time column
            numeric_df = df.select_dtypes(include=[np.number])
            value_columns = [c for c in numeric_df.columns if c != time_column]

        # Build series configs
        series = []
        for col in value_columns:
            data = df[col].tolist()
            # Replace NaN with None for proper gap handling
            data = [None if (isinstance(v, float) and np.isnan(v)) else v for v in data]
            series.append({
                "label": col,
                "data": data,
            })

        return cls(timestamps=ts_list, series=series, **kwargs)


# Convenience function for creating the widget
def timeseries(
    data=None,
    *,
    timestamps: list[float] | None = None,
    series: list[dict[str, Any]] | None = None,
    time_column: str | None = None,
    value_columns: list[str] | None = None,
    **kwargs,
) -> TimeSeriesWidget:
    """
    Create a time series visualization widget.

    This is a convenience function that can accept either:
    1. A DataFrame with time series data
    2. Explicit timestamps and series data

    Args:
        data: Optional DataFrame (pandas or polars)
        timestamps: Unix timestamps in seconds (if not using DataFrame)
        series: Series configurations (if not using DataFrame)
        time_column: Name of time column in DataFrame
        value_columns: Columns to plot from DataFrame
        **kwargs: Additional widget options (title, theme, height, etc.)

    Returns:
        TimeSeriesWidget instance ready for use with mo.ui.anywidget()

    Example:
        # From DataFrame
        widget = mo.ui.anywidget(timeseries(df, title="My Chart"))

        # From arrays
        widget = mo.ui.anywidget(timeseries(
            timestamps=[1700000000, 1700000060, 1700000120],
            series=[
                {"label": "CPU", "data": [10, 25, 15], "stroke": "#ff0000"},
                {"label": "Memory", "data": [50, 55, 52], "stroke": "#00ff00"},
            ],
            title="System Metrics"
        ))
    """
    if data is not None:
        return TimeSeriesWidget.from_dataframe(
            data,
            time_column=time_column,
            value_columns=value_columns,
            **kwargs,
        )
    else:
        return TimeSeriesWidget(
            timestamps=timestamps,
            series=series,
            **kwargs,
        )


# ============================================================================
# DEMO / EXAMPLE CODE
# ============================================================================

import marimo

__generated_with = "0.15.5"
app = marimo.App(width="medium")


@app.cell
def _():
    from datetime import datetime, timedelta

    import numpy as np
    import pandas as pd

    import marimo as mo
    return datetime, mo, np, pd, timedelta


@app.cell(hide_code=True)
def _(mo) -> None:
    mo.md("""
    # uPlot Time Series Widget Demo

    This notebook demonstrates the **uPlot Time Series Widget** - a high-performance
    time series visualization using the same library that powers Grafana's charts.

    ## Features
    - 🚀 High performance (handles 100k+ data points)
    - 📊 Multiple series with individual styling
    - 🎨 Light and dark themes
    - 📏 Thresholds and annotations
    - 🔍 Interactive zoom and pan
    - 📱 Responsive sizing
    - 🔗 Cursor sync across charts
    """)
    return


@app.cell
def _(datetime, np, timedelta):
    # Generate sample time series data
    np.random.seed(42)

    # Create timestamps (last 24 hours, 1-minute intervals)
    end_time = datetime.now()
    start_time = end_time - timedelta(hours=24)
    n_points = 24 * 60  # 1440 points

    timestamps = [
        (start_time + timedelta(minutes=i)).timestamp()
        for i in range(n_points)
    ]

    # Generate synthetic metrics data
    t = np.linspace(0, 24, n_points)

    # CPU usage: oscillating pattern with noise
    cpu_base = 30 + 20 * np.sin(t * np.pi / 12)  # Daily pattern
    cpu_noise = np.random.normal(0, 5, n_points)
    cpu_spikes = np.random.choice([0, 30], n_points, p=[0.98, 0.02])
    cpu_usage = np.clip(cpu_base + cpu_noise + cpu_spikes, 0, 100)

    # Memory usage: slowly increasing with some variation
    memory_base = 45 + t * 0.5
    memory_noise = np.random.normal(0, 2, n_points)
    memory_usage = np.clip(memory_base + memory_noise, 0, 100)

    # Network traffic: bursty pattern
    network_base = 50 + 30 * np.sin(t * np.pi / 6)
    network_bursts = np.random.exponential(10, n_points)
    network_traffic = network_base + network_bursts

    # Disk I/O: random with occasional spikes
    disk_io = np.random.exponential(20, n_points)
    disk_spikes = np.random.choice([0, 100], n_points, p=[0.95, 0.05])
    disk_io = disk_io + disk_spikes

    return (
        cpu_base,
        cpu_noise,
        cpu_spikes,
        cpu_usage,
        disk_io,
        disk_spikes,
        end_time,
        memory_base,
        memory_noise,
        memory_usage,
        n_points,
        network_base,
        network_bursts,
        network_traffic,
        start_time,
        t,
        timestamps,
    )


@app.cell(hide_code=True)
def _(mo) -> None:
    mo.md("## Basic Time Series Chart")
    return


@app.cell
def _(TimeSeriesWidget, cpu_usage, memory_usage, mo, timestamps):
    # Basic chart with two series
    basic_chart = mo.ui.anywidget(TimeSeriesWidget(
        timestamps=timestamps,
        series=[
            {
                "label": "CPU Usage",
                "data": cpu_usage.tolist(),
                "stroke": "#ef4444",  # Red
                "fill": "#ef444420",
                "lineWidth": 2,
            },
            {
                "label": "Memory Usage",
                "data": memory_usage.tolist(),
                "stroke": "#3b82f6",  # Blue
                "lineWidth": 2,
            },
        ],
        title="System Resources",
        height=300,
        unit="percent",
        theme="light",
    ))
    basic_chart
    return (basic_chart,)


@app.cell
def _(basic_chart, mo) -> None:
    mo.md(f"""
    **Interactive Features:**
    - Click and drag to zoom into a region
    - Double-click to reset zoom
    - Hover to see values
    - Click legend items to toggle series

    **Current State:**
    - Visible range: `{basic_chart.visible_range}`
    - Zoom range: `{basic_chart.zoom_range}`
    """)
    return


@app.cell(hide_code=True)
def _(mo) -> None:
    mo.md("## Dark Theme with Thresholds")
    return


@app.cell
def _(TimeSeriesWidget, cpu_usage, mo, timestamps):
    # Dark theme chart with thresholds
    dark_chart = mo.ui.anywidget(TimeSeriesWidget(
        timestamps=timestamps,
        series=[
            {
                "label": "CPU Usage",
                "data": cpu_usage.tolist(),
                "stroke": "#22c55e",
                "fill": "#22c55e30",
                "lineWidth": 2,
            },
        ],
        title="CPU Monitoring (Dark Theme)",
        height=280,
        theme="dark",
        unit="percent",
        thresholds=[
            {
                "value": 80,
                "color": "#f97316",
                "label": "Warning",
                "fill": "#f9731615",
            },
            {
                "value": 90,
                "color": "#ef4444",
                "label": "Critical",
                "fill": "#ef444420",
            },
        ],
        y_axis={
            "min": 0,
            "max": 100,
            "label": "Usage %",
        },
    ))
    dark_chart
    return (dark_chart,)


@app.cell(hide_code=True)
def _(mo) -> None:
    mo.md("## Multiple Axes and Draw Styles")
    return


@app.cell
def _(TimeSeriesWidget, disk_io, memory_usage, mo, network_traffic, timestamps):
    # Chart with multiple y-axes and different draw styles
    multi_axis_chart = mo.ui.anywidget(TimeSeriesWidget(
        timestamps=timestamps,
        series=[
            {
                "label": "Memory",
                "data": memory_usage.tolist(),
                "stroke": "#8b5cf6",
                "lineWidth": 2,
                "yAxis": "y",
                "unit": "percent",
            },
            {
                "label": "Network",
                "data": network_traffic.tolist(),
                "stroke": "#06b6d4",
                "drawStyle": "smooth",
                "lineWidth": 2,
                "yAxis": "y2",
            },
            {
                "label": "Disk I/O",
                "data": disk_io.tolist(),
                "stroke": "#f59e0b",
                "drawStyle": "bars",
                "yAxis": "y2",
            },
        ],
        title="Multi-Metric Dashboard",
        height=350,
        y_axis={
            "label": "Memory %",
            "min": 0,
            "max": 100,
        },
        y2_axis={
            "label": "MB/s",
        },
    ))
    multi_axis_chart
    return (multi_axis_chart,)


@app.cell(hide_code=True)
def _(mo) -> None:
    mo.md("## Annotations and Events")
    return


@app.cell
def _(TimeSeriesWidget, cpu_usage, mo, timestamps):
    # Chart with annotations marking important events
    annotated_chart = mo.ui.anywidget(TimeSeriesWidget(
        timestamps=timestamps,
        series=[
            {
                "label": "CPU",
                "data": cpu_usage.tolist(),
                "stroke": "#ec4899",
                "fill": "#ec489920",
                "lineWidth": 2,
            },
        ],
        title="CPU with Deployment Events",
        height=280,
        unit="percent",
        annotations=[
            {
                "time": timestamps[360],  # 6 hours in
                "text": "Deploy v1.2",
                "color": "#22c55e",
            },
            {
                "time": timestamps[720],  # 12 hours in
                "text": "Config Change",
                "color": "#f59e0b",
            },
            {
                "time": timestamps[1080],  # 18 hours in
                "text": "Hotfix",
                "color": "#ef4444",
            },
        ],
        thresholds=[
            {"value": 75, "color": "#f97316", "dash": [5, 5]},
        ],
    ))
    annotated_chart
    return (annotated_chart,)


@app.cell(hide_code=True)
def _(mo) -> None:
    mo.md("## Synchronized Charts")
    return


@app.cell
def _(
    TimeSeriesWidget,
    cpu_usage,
    memory_usage,
    mo,
    network_traffic,
    timestamps,
):
    # Multiple synchronized charts
    sync_key = "metrics-sync"

    chart1 = mo.ui.anywidget(TimeSeriesWidget(
        timestamps=timestamps,
        series=[{"label": "CPU", "data": cpu_usage.tolist(), "stroke": "#ef4444"}],
        title="CPU",
        height=150,
        unit="percent",
        sync_key=sync_key,
        show_legend=False,
    ))

    chart2 = mo.ui.anywidget(TimeSeriesWidget(
        timestamps=timestamps,
        series=[{"label": "Memory", "data": memory_usage.tolist(), "stroke": "#3b82f6"}],
        title="Memory",
        height=150,
        unit="percent",
        sync_key=sync_key,
        show_legend=False,
    ))

    chart3 = mo.ui.anywidget(TimeSeriesWidget(
        timestamps=timestamps,
        series=[{"label": "Network", "data": network_traffic.tolist(), "stroke": "#22c55e"}],
        title="Network",
        height=150,
        unit="short",
        sync_key=sync_key,
        show_legend=False,
    ))

    mo.vstack([
        mo.md("*Move your cursor over any chart - they're synchronized!*"),
        chart1,
        chart2,
        chart3,
    ])
    return chart1, chart2, chart3, sync_key


@app.cell(hide_code=True)
def _(mo) -> None:
    mo.md("## From DataFrame")
    return


@app.cell
def _(datetime, mo, np, pd, timedelta, timeseries):
    # Create a sample DataFrame
    df_timestamps = pd.date_range(
        start=datetime.now() - timedelta(hours=6),
        periods=360,
        freq='1min'
    )

    sample_df = pd.DataFrame({
        'timestamp': df_timestamps,
        'temperature': 20 + 5 * np.sin(np.linspace(0, 4 * np.pi, 360)) + np.random.normal(0, 0.5, 360),
        'humidity': 60 + 10 * np.cos(np.linspace(0, 4 * np.pi, 360)) + np.random.normal(0, 1, 360),
        'pressure': 1013 + 5 * np.sin(np.linspace(0, 2 * np.pi, 360)) + np.random.normal(0, 0.3, 360),
    })

    # Create chart from DataFrame
    df_chart = mo.ui.anywidget(timeseries(
        sample_df,
        time_column='timestamp',
        value_columns=['temperature', 'humidity'],
        title="Weather Data (from DataFrame)",
        height=280,
        theme="light",
    ))

    mo.vstack([
        mo.md("**Source DataFrame:**"),
        sample_df.head(),
        mo.md("**Resulting Chart:**"),
        df_chart,
    ])
    return df_chart, df_timestamps, sample_df


@app.cell(hide_code=True)
def _(mo) -> None:
    mo.md("""
    ## Configuration Reference

    ### Series Options

    | Option | Type | Description |
    |--------|------|-------------|
    | `data` | list | Series values (required) |
    | `label` | str | Series name in legend |
    | `stroke` / `color` | str | Line color (CSS) |
    | `fill` | str | Fill color for area |
    | `fillOpacity` | float | Fill opacity (0-1) |
    | `lineWidth` / `width` | int | Line width in pixels |
    | `dash` | list | Dash pattern [on, off] |
    | `drawStyle` | str | "line", "bars", "points", "staircase", "smooth" |
    | `showPoints` | bool | Show data point markers |
    | `pointSize` | int | Point marker size |
    | `yAxis` | str | "y" (left) or "y2" (right) |
    | `spanNulls` | bool | Connect across null values |

    ### Widget Options

    | Option | Type | Default | Description |
    |--------|------|---------|-------------|
    | `title` | str | "" | Chart title |
    | `width` | int/str | "auto" | Width in pixels or "auto" |
    | `height` | int | 300 | Height in pixels |
    | `theme` | str | "light" | "light" or "dark" |
    | `show_legend` | bool | True | Show legend |
    | `legend_mode` | str | "list" | "list", "table", "hidden" |
    | `tooltip_mode` | str | "all" | "single", "all", "hidden" |
    | `show_grid` | bool | True | Show grid lines |
    | `timezone` | str | "" | IANA timezone name |
    | `unit` | str | "" | "bytes", "percent", "duration", "short" |
    | `sync_key` | str | "" | Key for cursor sync |
    | `zoom_enabled` | bool | True | Enable zoom/pan |
    """)
    return


if __name__ == "__main__":
    app.run()
