# -*- coding: utf-8 -*-

"""Omada-style chart theme helpers for pyRevit output charts.

Provides a modern dark dashboard palette and sensible Chart.js v2 defaults
for legends, titles, and tooltip styling. Designed to work with
pyrevit.coreutils.charts.PyRevitOutputChart.
"""
from __future__ import print_function
import math
import os.path as op


# Palette inspired by TP-Link Omada dark dashboard
_OMADA_DARK_SEGMENTS = [
    "#7EE6FF",  # bright cyan
    "#00C2FF",  # azure
    "#FF5CA8",  # vivid rose
    "#AA7BFF",  # amethyst
    "#FFD166",  # amber
    "#7FE38E",  # mint
    "#FF934F",  # orange
    "#5D8CFF",  # cobalt
    "#F7E27F",  # soft gold
    "#D0D9E0",  # cool neutral
]

_TITLE_COLOR = "#e6e6e6"
_LABEL_COLOR = "#cfd8dc"
_BORDER_COLOR = "#141414"
_HOVER_BORDER_COLOR = "#e0e0e0"
_CHARTJS_VERSION = "2.8.0"
_GRID_LINE_COLOR = "rgba(255,255,255,0.18)"
_MINOR_GRID_LINE_COLOR = "rgba(255,255,255,0.09)"
_AXIS_LINE_COLOR = "rgba(255,255,255,0.32)"
_TICK_LABEL_COLOR = "#dce5ea"
_AXIS_LABEL_COLOR = "#f2f6f8"

# Palettes matching Omada sample (tests/demos/model-health/Omada-ModelChecker-Sample.html)
MBLUES   = ['#FFE3F5','#FFB8E4','#FF8DD3','#FF5CA8','#E23C82']
MTEALS   = ['#E5FCFF','#A8F5FF','#64EAFF','#00D0FF','#0098D8']
MAMBERS  = ['#FFF0C2','#FFE08A','#FFD166','#FFB347','#FF934F']
MDANGER  = ['#FFD0E9','#FFA3D1','#FF74B8','#FF4C95','#E22D73']
MNEUTRAL = ['#E6EEF2','#CDD8DF','#AEBBC5','#8797A4','#61727E']

def get_palette(name):
    """Return a named palette list matching the sample."""
    name = (name or '').upper()
    return {
        'MBLUES': MBLUES,
        'MTEALS': MTEALS,
        'MAMBERS': MAMBERS,
        'MDANGER': MDANGER,
        'MNEUTRAL': MNEUTRAL,
    }.get(name, MTEALS)


def segment_colors_for(count):
    """Return a list of `count` segment colors using the Omada palette.

    Colors repeat when `count` exceeds the palette size.
    """
    if count <= 0:
        return []
    colors = []
    # Use unified Omada palette by default
    base = _OMADA_DARK_SEGMENTS
    for i in range(count):
        colors.append(base[i % len(base)])
    return colors


def apply_omada_defaults(chart, title_text=None, legend_position="right"):
    """Apply Omada-style defaults to a chart.

    - Title: shown at top, bold, light color
    - Legend: shown on the right by default with light labels
    - Tooltips: enabled with a dark background
    - Aspect: allow flexible height/width (maintainAspectRatio False)
    """
    # Title
    chart.options.title = {
        "display": bool(title_text),
        "text": title_text or "",
        "fontSize": 16,
        "fontColor": _TITLE_COLOR,
        "fontStyle": "bold",
        "position": "top",
        "fullWidth": True,
        "padding": 10,
    }

    # Legend
    chart.options.legend = {
        "display": True,
        "position": legend_position,
        "fullWidth": False,
        "labels": {
            "fontColor": _LABEL_COLOR,
            "boxWidth": 10,
            "padding": 12,
            "fontSize": 11,
            "usePointStyle": True,
        },
    }

    # Tooltips
    chart.options.tooltips = {
        "enabled": True,
        "intersect": True,
        "backgroundColor": "rgba(0,0,0,0.85)",
        "displayColors": True,
        "caretSize": 6,
        "titleFontSize": 14,
        "bodyFontSize": 13,
        "footerFontSize": 12,
    }

    # General
    chart.options.maintainAspectRatio = False
    chart.options.aspectRatio = 2.0
    # Layout padding to prevent legend overlap on the right
    chart.options.layout = {
        "padding": {"left": 4, "right": 16, "top": 0, "bottom": 0}
    }

def hex_to_rgba(hex_color, alpha=0.5):
    """Convert #RRGGBB to rgba(R,G,B,alpha)."""
    try:
        hex_color = hex_color.lstrip('#')
        r = int(hex_color[0:2], 16)
        g = int(hex_color[2:4], 16)
        b = int(hex_color[4:6], 16)
        return "rgba({},{},{},{})".format(r, g, b, alpha)
    except Exception:
        return "rgba(120,144,156,0.5)"  # blue grey fallback


def style_doughnut_dataset(dataset):
    """Apply ring borders for doughnut/pie segments."""
    dataset.borderColor = _BORDER_COLOR
    dataset.borderWidth = 1
    dataset.hoverBorderColor = _HOVER_BORDER_COLOR


def make_bar_chart(output, title, labels, series):
    """Create a bar chart with Omada defaults.

    series: list of dicts [{label, data, color}]
    Returns chart after drawing.
    """
    chart = output.make_bar_chart()
    apply_omada_defaults(chart, title_text=title, legend_position="right")
    chart.data.labels = labels
    for s in series:
        ds = chart.data.new_dataset(s.get("label", "Series"))
        ds.data = s.get("data", [])
        ds.backgroundColor = s.get("color") or segment_colors_for(len(ds.data))
    # Dotted grids for compact look
    chart.options.scales = {
        "xAxes": [{"gridLines": {"color": "#333", "borderDash": [4, 2]}}],
        "yAxes": [{"gridLines": {"color": "#333", "borderDash": [4, 2]}}],
    }
    chart.draw()
    return chart


def make_line_chart(output, title, labels, series):
    """Create a line chart with Omada defaults.

    series: list of dicts [{label, data, color}]
    Returns chart after drawing.
    """
    chart = output.make_line_chart()
    apply_omada_defaults(chart, title_text=title, legend_position="right")
    chart.data.labels = labels
    for s in series:
        ds = chart.data.new_dataset(s.get("label", "Series"))
        ds.data = s.get("data", [])
        ds.backgroundColor = s.get("color") or "#26C6DA"
        ds.borderColor = s.get("color") or "#26C6DA"
        ds.fill = False
    chart.options.scales = {
        "xAxes": [{"gridLines": {"color": "#333", "borderDash": [4, 2]}}],
        "yAxes": [{"gridLines": {"color": "#333", "borderDash": [4, 2]}}],
    }
    chart.draw()
    return chart


def make_waterfall_chart(output, title, labels, deltas, start=0):
    """Create a waterfall-style chart using stacked bars and a cumulative line overlay.

    deltas: list of numeric changes contributing to the total
    Returns chart after drawing.
    """
    chart = output.make_bar_chart()
    apply_omada_defaults(chart, title_text=title, legend_position="right")
    chart.options.scales = {
        "xAxes": [{"stacked": True, "gridLines": {"color": "#333", "borderDash": [4, 2]}}],
        "yAxes": [{"stacked": True, "gridLines": {"color": "#333", "borderDash": [4, 2]}}]
    }
    chart.data.labels = labels

    # Build baseline for stacking and delta bars with color coding
    cumulative = []
    cur = start
    baseline = []
    delta_abs = []
    colors = []
    for d in deltas:
        baseline.append(cur)
        cur += d
        cumulative.append(cur)
        delta_abs.append(abs(d))
        colors.append("#66BB6A" if d >= 0 else "#E57373")

    base = chart.data.new_dataset("Baseline")
    base.data = baseline
    base.backgroundColor = "rgba(0,0,0,0)"

    delta = chart.data.new_dataset("Change")
    delta.data = delta_abs
    delta.backgroundColor = colors

    # Overlay cumulative line (mixed chart)
    cum = chart.data.new_dataset("Cumulative")
    cum.type = "line"
    cum.data = cumulative
    cum.borderColor = "#42A5F5"
    cum.backgroundColor = "rgba(0,0,0,0)"
    cum.fill = False

    chart.draw()
    return chart


def make_bubble_groups_chart(output, title, series):
    """Create a bubble chart with grouped datasets.

    series: list of dicts [{label, points: [{x,y,r}], color}]
    Returns chart after drawing.
    """
    chart = output.make_bubble_chart()
    apply_omada_defaults(chart, title_text=title, legend_position="right")
    chart.options.scales = {
        "xAxes": [{"ticks": {"beginAtZero": True}, "gridLines": {"color": "#333", "borderDash": [4, 2]}}],
        "yAxes": [{"ticks": {"beginAtZero": True}, "gridLines": {"color": "#333", "borderDash": [4, 2]}}]
    }
    for s in series:
        ds = chart.data.new_dataset(s.get("label", "Group"))
        ds.data = s.get("points", [])
        color = s.get("color") or "#26A69A"
        ds.backgroundColor = hex_to_rgba(color, 0.5)
    chart.draw()
    return chart

def make_doughnut(output, title, labels, data, colors=None):
    """Create a styled doughnut chart with optional custom segment colors."""
    chart = output.make_doughnut_chart()
    apply_omada_defaults(chart, title_text=title, legend_position="right")
    chart.data.labels = labels
    ds = chart.data.new_dataset("Series")
    ds.data = data
    ds.backgroundColor = colors or segment_colors_for(len(data))
    style_doughnut_dataset(ds)
    chart.draw()
    return chart

def make_sparkline(output, label, series, color="#26C6DA"):
    """Create a compact line chart for sparkline strips (no axes/title)."""
    chart = output.make_line_chart()
    # Apply defaults then override for compact view
    apply_omada_defaults(chart, title_text=None, legend_position="right")
    chart.data.labels = list(range(1, len(series)+1))
    ds = chart.data.new_dataset(label or "Series")
    ds.data = series
    ds.borderColor = color
    ds.backgroundColor = "rgba(0,0,0,0)"
    ds.fill = False
    ds.pointRadius = 0
    # Hide legend/axes and tighten padding
    chart.options.title = {"display": False}
    chart.options.legend = {"display": False}
    chart.options.layout = {"padding": {"left": 0, "right": 0, "top": 0, "bottom": 0}}
    chart.options.scales = {"xAxes": [{"display": False}], "yAxes": [{"display": False}]}
    chart.options.aspectRatio = 3.0
    chart.draw()
    return chart


def print_legend(output, labels, colors, title=None):
    """Print a separate HTML legend block using provided labels and colors."""
    try:
        items = []
        for lbl, clr in zip(labels or [], colors or []):
            items.append("<li><span class='swatch' style='background:{}'></span><span class='lbl'>{}</span></li>".format(clr, lbl))
        html = ["<div class='omada-legend'>"]
        if title:
            html.append("<h4>{}</h4>".format(title))
        html.append("<ul>")
        html.extend(items)
        html.append("</ul></div>")
        output.print_html("".join(html))
    except Exception:
        pass


def ensure_chartjs(output, version=None):
    """Inject a local Chart.js runtime once when a vendored copy exists.

    Model Health charts now render as static SVG, so this is only needed for
    other optional consumers that still rely on Chart.js.
    """
    try:
        if not output:
            return False
        requested_version = version or _CHARTJS_VERSION
        if requested_version != _CHARTJS_VERSION:
            return False
        chartjs_path = op.join(op.dirname(__file__), "vendor", "Chart.min.js")
        if not op.exists(chartjs_path):
            return False
        chartjs_url = _to_file_url(chartjs_path)
        try:
            current_head = output.get_head_html() or ""
        except Exception:
            current_head = ""
        if chartjs_url not in current_head:
            output.inject_script("", {"src": chartjs_url})
        return True
    except Exception:
        return False


def _to_file_url(path):
    try:
        normalized = op.abspath(path).replace("\\", "/").replace(" ", "%20")
        if len(normalized) > 1 and normalized[1] == ":":
            return "file:///{}".format(normalized)
        return "file://{}".format(normalized)
    except Exception:
        return path


def _escape_html_text(text):
    try:
        return ("" if text is None else str(text)).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    except Exception:
        return ""


def _coerce_float(value, default=None):
    try:
        if value is None or value == "":
            return default
        return float(value)
    except Exception:
        return default


def _format_number(value):
    number = _coerce_float(value)
    if number is None:
        return _escape_html_text(value)
    rounded = int(round(number))
    if abs(number - rounded) < 0.0001:
        return str(rounded)
    if abs(number) >= 100:
        return str(int(round(number)))
    if abs(number) >= 10:
        return ("{:.1f}".format(number)).rstrip("0").rstrip(".")
    return ("{:.2f}".format(number)).rstrip("0").rstrip(".")


def _format_value_with_suffix(value, suffix=""):
    text = _format_number(value)
    return "{}{}".format(text, suffix or "")


def _nice_step(value, round_result=False):
    value = abs(_coerce_float(value, 0.0) or 0.0)
    if value <= 0:
        return 1.0
    exponent = math.floor(math.log10(value))
    fraction = value / (10 ** exponent)
    if round_result:
        if fraction < 1.5:
            nice_fraction = 1.0
        elif fraction < 2.25:
            nice_fraction = 2.0
        elif fraction < 3.5:
            nice_fraction = 2.5
        elif fraction < 7.5:
            nice_fraction = 5.0
        else:
            nice_fraction = 10.0
    else:
        if fraction <= 1.0:
            nice_fraction = 1.0
        elif fraction <= 2.0:
            nice_fraction = 2.0
        elif fraction <= 2.5:
            nice_fraction = 2.5
        elif fraction <= 5.0:
            nice_fraction = 5.0
        else:
            nice_fraction = 10.0
    return nice_fraction * (10 ** exponent)


def _positive_axis_ticks(max_value, target_major_steps=4, minor_divisions=5):
    upper_bound = max(1.0, _coerce_float(max_value, 0.0) or 0.0)
    major_step = _nice_step(upper_bound / float(max(1, target_major_steps)), round_result=False)
    axis_max = major_step * max(1, int(math.ceil(upper_bound / float(major_step))))
    minor_step = _nice_step(major_step / float(max(2, minor_divisions)), round_result=True)
    if minor_step <= 0 or minor_step >= major_step:
        minor_step = max(major_step / 5.0, 1.0)

    major_count = int(round(axis_max / float(major_step)))
    major_ticks = [major_step * index for index in range(major_count + 1)]

    minor_ticks = []
    if minor_step > 0 and minor_step < major_step:
        minor_count = int(round(axis_max / float(minor_step)))
        for index in range(1, minor_count):
            tick_value = minor_step * index
            if abs((tick_value / float(major_step)) - round(tick_value / float(major_step))) > 0.0001:
                minor_ticks.append(tick_value)

    return {
        "max": axis_max,
        "major_step": major_step,
        "major_ticks": major_ticks,
        "minor_step": minor_step,
        "minor_ticks": minor_ticks,
    }


def _repeat_colors(colors, count):
    if count <= 0:
        return []
    if isinstance(colors, (list, tuple)):
        palette = list(colors)
    elif colors:
        palette = [colors]
    else:
        palette = segment_colors_for(count)
    if not palette:
        palette = ["#6A4FB2"]
    repeated = []
    for index in range(count):
        repeated.append(palette[index % len(palette)])
    return repeated


def _truncate_label(label, limit=18):
    text = "" if label is None else str(label)
    if len(text) <= limit:
        return text
    return text[:max(1, limit - 3)] + "..."


def _rgba_fill(color, alpha=0.4):
    try:
        if not color:
            return "rgba(106,79,178,{})".format(alpha)
        if str(color).startswith("rgba"):
            return color
        if str(color).startswith("rgb("):
            return str(color).replace("rgb(", "rgba(").replace(")", ",{})".format(alpha))
        if str(color).startswith("#") and len(str(color)) == 7:
            red = int(color[1:3], 16)
            green = int(color[3:5], 16)
            blue = int(color[5:7], 16)
            return "rgba({},{},{},{})".format(red, green, blue, alpha)
    except Exception:
        pass
    return color or "#6A4FB2"


def _legend_html(items):
    if not items:
        return ""
    html = ["<ul class='chart-inline-legend'>"]
    for item in items:
        color = item.get("color") or "#6A4FB2"
        label = _escape_html_text(item.get("label"))
        kind = item.get("kind")
        if kind == "line":
            swatch = "<span class='chart-inline-swatch line' style='border-color:{}'></span>".format(color)
        else:
            swatch = "<span class='chart-inline-swatch' style='background:{}'></span>".format(color)
        html.append("<li>{}<span>{}</span></li>".format(swatch, label))
    html.append("</ul>")
    return "".join(html)


def _svg_chart_html(title, svg_markup, legend_items=None, caption=None):
    html = ["<div class='chart-item chart-svg'>"]
    if title:
        html.append("<div class='chart-inline-title'>{}</div>".format(_escape_html_text(title)))
    if legend_items:
        html.append(_legend_html(legend_items))
    html.append(svg_markup)
    if caption:
        html.append("<div class='spark-caption'>{}</div>".format(_escape_html_text(caption)))
    html.append("</div>")
    return "".join(html)


def _empty_svg(width, height, message):
    svg = [
        "<svg class='chart-svg-canvas' viewBox='0 0 {0} {1}' preserveAspectRatio='xMidYMid meet'>".format(width, height),
        "<rect x='0' y='0' width='{0}' height='{1}' rx='12' ry='12' fill='rgba(255,255,255,0.02)'/>".format(width, height),
        "<text x='{0}' y='{1}' text-anchor='middle' fill='#9aa5ad' font-size='13'>{2}</text>".format(width / 2.0, height / 2.0, _escape_html_text(message)),
        "</svg>",
    ]
    return "".join(svg)


def inline_doughnut_chart_html(title, labels, data, colors=None, show_legend=False, center_suffix=""):
    values = [max(0.0, _coerce_float(item, 0.0)) for item in list(data or [])]
    palette = _repeat_colors(colors, len(values))
    total = sum(values)
    width = 640
    height = 280
    center_x = width / 2.0
    center_y = 142.0
    radius = 84.0
    stroke = 34.0
    circumference = 2.0 * math.pi * radius
    offset = 0.0
    svg = [
        "<svg class='chart-svg-canvas' viewBox='0 0 {0} {1}' preserveAspectRatio='xMidYMid meet'>".format(width, height),
        "<circle cx='{0}' cy='{1}' r='{2}' fill='none' stroke='rgba(255,255,255,0.08)' stroke-width='{3}'/>".format(center_x, center_y, radius, stroke),
    ]
    if total > 0:
        for value, color in zip(values, palette):
            if value <= 0:
                continue
            dash = (value / float(total)) * circumference
            gap = max(circumference - dash, 0.0)
            svg.append(
                "<circle cx='{0}' cy='{1}' r='{2}' fill='none' stroke='{3}' stroke-width='{4}' stroke-linecap='butt' stroke-dasharray='{5} {6}' stroke-dashoffset='-{7}' transform='rotate(-90 {0} {1})'/>".format(
                    center_x, center_y, radius, color, stroke, dash, gap, offset
                )
            )
            offset += dash
    svg.append("<text x='{0}' y='{1}' text-anchor='middle' fill='#e6e6e6' font-size='30' font-weight='700'>{2}</text>".format(center_x, center_y - 2, _format_value_with_suffix(total, center_suffix)))
    svg.append("<text x='{0}' y='{1}' text-anchor='middle' fill='#9aa5ad' font-size='12'>total</text>".format(center_x, center_y + 20))
    svg.append("</svg>")
    legend = None
    if show_legend:
        legend = []
        for label, color in zip(list(labels or []), palette):
            legend.append({"label": label, "color": color})
    return _svg_chart_html(title, "".join(svg), legend_items=legend)


def inline_line_chart_html(title, labels, series_label, series, color="#26C6DA", aspect_ratio=3.0, show_legend=False):
    values = [_coerce_float(item) for item in list(series or [])]
    valid_points = [(index, value) for index, value in enumerate(values) if value is not None]
    width = 640
    label_count = len(list(labels or []))
    point_count = max(len(values), label_count)
    chart_ratio = max(1.0, _coerce_float(aspect_ratio, 3.0) or 3.0)
    height = max(180, int(round(width / float(chart_ratio)))) if title else 84
    if not valid_points:
        return _svg_chart_html(title, _empty_svg(width, height, "No trend data"), caption=None if title else series_label)
    plot_left = 42.0 if title else 8.0
    plot_right = 16.0 if title else 8.0
    plot_top = 16.0 if title else 8.0
    plot_bottom = 34.0 if title else 8.0
    plot_width = width - plot_left - plot_right
    plot_height = height - plot_top - plot_bottom
    numeric_values = [point[1] for point in valid_points]
    min_value = min(numeric_values)
    max_value = max(numeric_values)
    if abs(max_value - min_value) < 0.0001:
        padding = max(1.0, abs(max_value) * 0.1)
        min_value -= padding
        max_value += padding
    span = max_value - min_value
    points = []
    for index, value in valid_points:
        if point_count > 1:
            x_pos = plot_left + (plot_width * index / float(point_count - 1))
        else:
            x_pos = plot_left + (plot_width / 2.0)
        y_pos = plot_top + ((max_value - value) / float(span)) * plot_height
        points.append((x_pos, y_pos))
    svg = ["<svg class='chart-svg-canvas' viewBox='0 0 {0} {1}' preserveAspectRatio='xMidYMid meet'>".format(width, height)]
    if title:
        for step in range(5):
            y_grid = plot_top + (plot_height * step / 4.0)
            svg.append("<line x1='{0}' y1='{1}' x2='{2}' y2='{1}' stroke='{3}' stroke-width='1'/>".format(plot_left, y_grid, plot_left + plot_width, _GRID_LINE_COLOR))
        svg.append("<line x1='{0}' y1='{1}' x2='{2}' y2='{1}' stroke='{3}' stroke-width='1.3'/>".format(plot_left, plot_top + plot_height, plot_left + plot_width, _AXIS_LINE_COLOR))
        svg.append("<line x1='{0}' y1='{1}' x2='{0}' y2='{2}' stroke='{3}' stroke-width='1.3'/>".format(plot_left, plot_top, plot_top + plot_height, _AXIS_LINE_COLOR))
    point_string = " ".join(["{0:.2f},{1:.2f}".format(x_pos, y_pos) for x_pos, y_pos in points])
    svg.append("<polyline fill='none' stroke='{0}' stroke-width='3' stroke-linecap='round' stroke-linejoin='round' points='{1}'/>".format(color or "#26C6DA", point_string))
    last_x, last_y = points[-1]
    svg.append("<circle cx='{0}' cy='{1}' r='4.5' fill='{2}' stroke='#0f0f12' stroke-width='2'/>".format(last_x, last_y, color or "#26C6DA"))
    svg.append("</svg>")
    caption = None if title else series_label
    legend = None
    if title and show_legend:
        legend = [{"label": series_label or "Series", "color": color or "#26C6DA"}]
    return _svg_chart_html(title, "".join(svg), legend_items=legend, caption=caption)


def inline_bar_chart_html(title, labels, series_label, data, color=None, show_legend=True, x_axis_label=None, y_axis_label=None, value_suffix=""):
    labels = list(labels or [])
    values = [max(0.0, _coerce_float(item, 0.0)) for item in list(data or [])]
    palette = _repeat_colors(color, len(values))
    width = 640
    height = 320
    if not values:
        return _svg_chart_html(title, _empty_svg(width, height, "No bar data"))
    plot_left = 52.0 if y_axis_label else 34.0
    plot_right = 18.0
    plot_top = 18.0
    plot_bottom = 74.0 if x_axis_label else 58.0
    plot_width = width - plot_left - plot_right
    plot_height = height - plot_top - plot_bottom
    max_value = max(values) if values else 1.0
    if max_value <= 0:
        max_value = 1.0
    slot_width = plot_width / float(max(1, len(values)))
    bar_width = min(56.0, max(14.0, slot_width * 0.64))
    svg = ["<svg class='chart-svg-canvas' viewBox='0 0 {0} {1}' preserveAspectRatio='xMidYMid meet'>".format(width, height)]
    for step in range(5):
        y_grid = plot_top + (plot_height * step / 4.0)
        y_value = max_value - ((max_value * step) / 4.0)
        svg.append("<line x1='{0}' y1='{1}' x2='{2}' y2='{1}' stroke='{3}' stroke-width='1'/>".format(plot_left, y_grid, plot_left + plot_width, _GRID_LINE_COLOR))
        svg.append("<text x='{0}' y='{1}' text-anchor='end' fill='{2}' font-size='10'>{3}</text>".format(plot_left - 8.0, y_grid + 4.0, _TICK_LABEL_COLOR, _format_number(y_value)))
    svg.append("<line x1='{0}' y1='{1}' x2='{2}' y2='{1}' stroke='{3}' stroke-width='1.3'/>".format(plot_left, plot_top + plot_height, plot_left + plot_width, _AXIS_LINE_COLOR))
    svg.append("<line x1='{0}' y1='{1}' x2='{0}' y2='{2}' stroke='{3}' stroke-width='1.3'/>".format(plot_left, plot_top, plot_top + plot_height, _AXIS_LINE_COLOR))
    for index, value in enumerate(values):
        x_pos = plot_left + (slot_width * index) + ((slot_width - bar_width) / 2.0)
        bar_height = (value / float(max_value)) * plot_height
        y_pos = plot_top + plot_height - bar_height
        svg.append("<rect x='{0}' y='{1}' width='{2}' height='{3}' rx='6' ry='6' fill='{4}'/>".format(x_pos, y_pos, bar_width, max(bar_height, 2.0 if value > 0 else 0.0), palette[index]))
        svg.append("<text x='{0}' y='{1}' text-anchor='middle' fill='#e6e6e6' font-size='11'>{2}</text>".format(x_pos + (bar_width / 2.0), max(plot_top + 12.0, y_pos - 6.0), _format_value_with_suffix(value, value_suffix)))
        label = _escape_html_text(_truncate_label(labels[index] if index < len(labels) else "", 11))
        svg.append("<text x='{0}' y='{1}' text-anchor='middle' fill='#cfd8dc' font-size='11'>{2}</text>".format(x_pos + (bar_width / 2.0), height - (30.0 if x_axis_label else 18.0), label))
    if x_axis_label:
        svg.append("<text x='{0}' y='{1}' text-anchor='middle' fill='{2}' font-size='11' font-weight='600'>{3}</text>".format(plot_left + (plot_width / 2.0), height - 6.0, _AXIS_LABEL_COLOR, _escape_html_text(x_axis_label)))
    if y_axis_label:
        svg.append("<text x='18' y='{0}' text-anchor='middle' fill='{1}' font-size='11' font-weight='600' transform='rotate(-90 18 {0})'>{2}</text>".format(plot_top + (plot_height / 2.0), _AXIS_LABEL_COLOR, _escape_html_text(y_axis_label)))
    svg.append("</svg>")
    legend = None
    if show_legend and series_label:
        legend = [{"label": series_label, "color": palette[0] if palette else "#6A4FB2"}]
    return _svg_chart_html(title, "".join(svg), legend_items=legend)


def inline_horizontal_bar_chart_html(title, labels, series_label, data, color=None, show_legend=True, x_axis_label=None, y_axis_label=None, value_suffix=""):
    labels = list(labels or [])
    values = [max(0.0, _coerce_float(item, 0.0)) for item in list(data or [])]
    palette = _repeat_colors(color, len(values))
    width = 640
    height = max(210, 72 + (len(values) * 34))
    if not values:
        return _svg_chart_html(title, _empty_svg(width, height, "No ranked data"))
    plot_left = 190.0 if y_axis_label else 180.0
    plot_right = 48.0
    plot_top = 18.0
    plot_bottom = 40.0 if x_axis_label else 18.0
    plot_width = width - plot_left - plot_right
    plot_height = height - plot_top - plot_bottom
    row_height = plot_height / float(max(1, len(values)))
    max_value = max(values) if values else 1.0
    if max_value <= 0:
        max_value = 1.0
    svg = ["<svg class='chart-svg-canvas' viewBox='0 0 {0} {1}' preserveAspectRatio='xMidYMid meet'>".format(width, height)]
    for step in range(5):
        x_grid = plot_left + (plot_width * step / 4.0)
        x_value = (max_value * step) / 4.0
        svg.append("<line x1='{0}' y1='{1}' x2='{0}' y2='{2}' stroke='{3}' stroke-width='1'/>".format(x_grid, plot_top, plot_top + plot_height, _GRID_LINE_COLOR))
        svg.append("<text x='{0}' y='{1}' text-anchor='middle' fill='{2}' font-size='10'>{3}</text>".format(x_grid, height - (18.0 if x_axis_label else 6.0), _TICK_LABEL_COLOR, _format_number(x_value)))
    svg.append("<line x1='{0}' y1='{1}' x2='{0}' y2='{2}' stroke='{3}' stroke-width='1.3'/>".format(plot_left, plot_top, plot_top + plot_height, _AXIS_LINE_COLOR))
    for index, value in enumerate(values):
        y_pos = plot_top + (index * row_height) + 6.0
        bar_height = max(14.0, row_height - 12.0)
        width_value = (value / float(max_value)) * plot_width
        svg.append("<text x='{0}' y='{1}' text-anchor='end' fill='#cfd8dc' font-size='11'>{2}</text>".format(plot_left - 10.0, y_pos + (bar_height / 2.0) + 4.0, _escape_html_text(_truncate_label(labels[index] if index < len(labels) else "", 22))))
        svg.append("<rect x='{0}' y='{1}' width='{2}' height='{3}' rx='6' ry='6' fill='{4}'/>".format(plot_left, y_pos, max(width_value, 2.0 if value > 0 else 0.0), bar_height, palette[index]))
        svg.append("<text x='{0}' y='{1}' fill='#e6e6e6' font-size='11'>{2}</text>".format(min(width - 28.0, plot_left + width_value + 6.0), y_pos + (bar_height / 2.0) + 4.0, _format_value_with_suffix(value, value_suffix)))
    if x_axis_label:
        svg.append("<text x='{0}' y='{1}' text-anchor='middle' fill='{2}' font-size='11' font-weight='600'>{3}</text>".format(plot_left + (plot_width / 2.0), height - 4.0, _AXIS_LABEL_COLOR, _escape_html_text(x_axis_label)))
    if y_axis_label:
        svg.append("<text x='18' y='{0}' text-anchor='middle' fill='{1}' font-size='11' font-weight='600' transform='rotate(-90 18 {0})'>{2}</text>".format(plot_top + (plot_height / 2.0), _AXIS_LABEL_COLOR, _escape_html_text(y_axis_label)))
    svg.append("</svg>")
    legend = None
    if show_legend and series_label:
        legend = [{"label": series_label, "color": palette[0] if palette else "#6A4FB2"}]
    return _svg_chart_html(title, "".join(svg), legend_items=legend)


def inline_horizontal_bar_with_target_html(title, labels, series_label, data, target, color=None, target_color="#F0ABFF", show_legend=True, x_axis_label=None, y_axis_label=None, value_suffix=""):
    labels = list(labels or [])
    values = [max(0.0, _coerce_float(item, 0.0)) for item in list(data or [])]
    palette = _repeat_colors(color, len(values))
    target_value = max(0.0, _coerce_float(target, 0.0))
    width = 640
    height = max(220, 78 + (len(values) * 34))
    if not values:
        return _svg_chart_html(title, _empty_svg(width, height, "No ranked data"))
    plot_left = 190.0 if y_axis_label else 180.0
    plot_right = 48.0
    plot_top = 18.0
    plot_bottom = 40.0 if x_axis_label else 18.0
    plot_width = width - plot_left - plot_right
    plot_height = height - plot_top - plot_bottom
    row_height = plot_height / float(max(1, len(values)))
    max_value = max(values + [target_value, 1.0])
    target_x = plot_left + (target_value / float(max_value)) * plot_width
    svg = ["<svg class='chart-svg-canvas' viewBox='0 0 {0} {1}' preserveAspectRatio='xMidYMid meet'>".format(width, height)]
    for step in range(5):
        x_grid = plot_left + (plot_width * step / 4.0)
        x_value = (max_value * step) / 4.0
        svg.append("<line x1='{0}' y1='{1}' x2='{0}' y2='{2}' stroke='{3}' stroke-width='1'/>".format(x_grid, plot_top, plot_top + plot_height, _GRID_LINE_COLOR))
        svg.append("<text x='{0}' y='{1}' text-anchor='middle' fill='{2}' font-size='10'>{3}</text>".format(x_grid, height - (18.0 if x_axis_label else 6.0), _TICK_LABEL_COLOR, _format_number(x_value)))
    svg.append("<line x1='{0}' y1='{1}' x2='{0}' y2='{2}' stroke='{3}' stroke-width='1.3'/>".format(plot_left, plot_top, plot_top + plot_height, _AXIS_LINE_COLOR))
    svg.append("<line x1='{0}' y1='{1}' x2='{0}' y2='{2}' stroke='{3}' stroke-width='2' stroke-dasharray='7 5'/>".format(target_x, plot_top, plot_top + plot_height, target_color or "#F0ABFF"))
    for index, value in enumerate(values):
        y_pos = plot_top + (index * row_height) + 6.0
        bar_height = max(14.0, row_height - 12.0)
        width_value = (value / float(max_value)) * plot_width
        svg.append("<text x='{0}' y='{1}' text-anchor='end' fill='#cfd8dc' font-size='11'>{2}</text>".format(plot_left - 10.0, y_pos + (bar_height / 2.0) + 4.0, _escape_html_text(_truncate_label(labels[index] if index < len(labels) else "", 22))))
        svg.append("<rect x='{0}' y='{1}' width='{2}' height='{3}' rx='6' ry='6' fill='{4}'/>".format(plot_left, y_pos, max(width_value, 2.0 if value > 0 else 0.0), bar_height, palette[index]))
        svg.append("<text x='{0}' y='{1}' fill='#e6e6e6' font-size='11'>{2}</text>".format(min(width - 28.0, plot_left + width_value + 6.0), y_pos + (bar_height / 2.0) + 4.0, _format_value_with_suffix(value, value_suffix)))
    if x_axis_label:
        svg.append("<text x='{0}' y='{1}' text-anchor='middle' fill='{2}' font-size='11' font-weight='600'>{3}</text>".format(plot_left + (plot_width / 2.0), height - 4.0, _AXIS_LABEL_COLOR, _escape_html_text(x_axis_label)))
    if y_axis_label:
        svg.append("<text x='18' y='{0}' text-anchor='middle' fill='{1}' font-size='11' font-weight='600' transform='rotate(-90 18 {0})'>{2}</text>".format(plot_top + (plot_height / 2.0), _AXIS_LABEL_COLOR, _escape_html_text(y_axis_label)))
    svg.append("</svg>")
    legend = None
    if show_legend:
        legend = [{"label": "Target ≤ {}".format(_format_number(target_value)), "color": target_color or "#F0ABFF", "kind": "line"}]
        if series_label:
            legend.insert(0, {"label": series_label, "color": palette[0] if palette else "#6A4FB2"})
    return _svg_chart_html(title, "".join(svg), legend_items=legend)

def inline_bubble_chart_html(title, series_label, points, color="rgba(174,235,255,0.35)", show_legend=True, x_axis_label="Rank", y_axis_label="Count", point_labels=None, base_radius=6.0, radius_span=22.0):
    """Render a bubble chart inline using provided points [{x, y, r}]."""
    normalized = []
    for point in list(points or []):
        try:
            normalized.append({
                "x": _coerce_float(point.get("x"), 0.0),
                "y": _coerce_float(point.get("y"), 0.0),
                "r": max(0.0, _coerce_float(point.get("r"), 0.0)),
            })
        except Exception:
            pass
    width = 640
    height = 320
    if not normalized:
        return _svg_chart_html(title, _empty_svg(width, height, "No bubble data"), legend_items=None if not show_legend else [{"label": series_label or "Series", "color": color}])
    plot_left = 58.0
    plot_right = 18.0
    plot_top = 18.0
    plot_bottom = 52.0
    plot_width = width - plot_left - plot_right
    plot_height = height - plot_top - plot_bottom
    x_values = [point["x"] for point in normalized]
    y_values = [point["y"] for point in normalized]
    r_values = [point["r"] for point in normalized]
    bubble_colors = _repeat_colors(color, len(normalized))
    bubble_labels = list(point_labels or [])
    x_min = min([0.0] + x_values)
    x_max = max([1.0] + x_values)
    y_min = min([0.0] + y_values)
    y_max = max([1.0] + y_values)
    if abs(x_max - x_min) < 0.0001:
        x_max += 1.0
    if abs(y_max - y_min) < 0.0001:
        y_max += 1.0
    y_axis = _positive_axis_ticks(y_max) if y_min >= 0 else None
    y_scale_min = 0.0 if y_axis else y_min
    y_scale_max = y_axis["max"] if y_axis else y_max
    max_radius = max(r_values) if r_values else 1.0
    if max_radius <= 0:
        max_radius = 1.0
    svg = ["<svg class='chart-svg-canvas' viewBox='0 0 {0} {1}' preserveAspectRatio='xMidYMid meet'>".format(width, height)]
    if y_axis:
        for tick_value in y_axis["minor_ticks"]:
            y_grid = plot_top + ((y_scale_max - tick_value) / float(y_scale_max - y_scale_min)) * plot_height
            svg.append("<line x1='{0}' y1='{1}' x2='{2}' y2='{1}' stroke='{3}' stroke-width='0.7' stroke-dasharray='3 5'/>".format(plot_left, y_grid, plot_left + plot_width, _MINOR_GRID_LINE_COLOR))
        for tick_value in y_axis["major_ticks"]:
            y_grid = plot_top + ((y_scale_max - tick_value) / float(y_scale_max - y_scale_min)) * plot_height
            svg.append("<line x1='{0}' y1='{1}' x2='{2}' y2='{1}' stroke='{3}' stroke-width='1'/>".format(plot_left, y_grid, plot_left + plot_width, _GRID_LINE_COLOR))
            svg.append("<text x='{0}' y='{1}' text-anchor='end' fill='{2}' font-size='10'>{3}</text>".format(plot_left - 8.0, y_grid + 4.0, _TICK_LABEL_COLOR, _format_number(tick_value)))
    else:
        for step in range(5):
            y_grid = plot_top + (plot_height * step / 4.0)
            y_value = y_max - ((y_max - y_min) * step / 4.0)
            svg.append("<line x1='{0}' y1='{1}' x2='{2}' y2='{1}' stroke='{3}' stroke-width='1'/>".format(plot_left, y_grid, plot_left + plot_width, _GRID_LINE_COLOR))
            svg.append("<text x='{0}' y='{1}' text-anchor='end' fill='{2}' font-size='10'>{3}</text>".format(plot_left - 8.0, y_grid + 4.0, _TICK_LABEL_COLOR, _format_number(y_value)))
    for step in range(5):
        x_grid = plot_left + (plot_width * step / 4.0)
        x_value = x_min + ((x_max - x_min) * step / 4.0)
        svg.append("<line x1='{0}' y1='{1}' x2='{0}' y2='{2}' stroke='{3}' stroke-width='1'/>".format(x_grid, plot_top, plot_top + plot_height, _GRID_LINE_COLOR))
        svg.append("<text x='{0}' y='{1}' text-anchor='middle' fill='{2}' font-size='10'>{3}</text>".format(x_grid, plot_top + plot_height + 18.0, _TICK_LABEL_COLOR, _format_number(x_value)))
    svg.append("<line x1='{0}' y1='{1}' x2='{2}' y2='{1}' stroke='{3}' stroke-width='1.4'/>".format(plot_left, plot_top + plot_height, plot_left + plot_width, _AXIS_LINE_COLOR))
    svg.append("<line x1='{0}' y1='{1}' x2='{0}' y2='{2}' stroke='{3}' stroke-width='1.4'/>".format(plot_left, plot_top, plot_top + plot_height, _AXIS_LINE_COLOR))
    for index, point in enumerate(normalized):
        x_pos = plot_left + ((point["x"] - x_min) / float(x_max - x_min)) * plot_width
        y_pos = plot_top + ((y_scale_max - point["y"]) / float(y_scale_max - y_scale_min)) * plot_height
        radius = max(0.0, base_radius) + ((point["r"] / float(max_radius)) * max(0.0, radius_span) if max_radius else 0.0)
        point_color = bubble_colors[index] if index < len(bubble_colors) else (color or "#AEEBFF")
        svg.append("<circle cx='{0}' cy='{1}' r='{2}' fill='{3}' stroke='{4}' stroke-width='1.5'/>".format(x_pos, y_pos, radius, _rgba_fill(point_color, 0.35), point_color or "#AEEBFF"))
    svg.append("<text x='{0}' y='{1}' text-anchor='middle' fill='{2}' font-size='11' font-weight='600'>{3}</text>".format(plot_left + (plot_width / 2.0), height - 6.0, _AXIS_LABEL_COLOR, _escape_html_text(x_axis_label)))
    svg.append("<text x='18' y='{0}' text-anchor='middle' fill='{1}' font-size='11' font-weight='600' transform='rotate(-90 18 {0})'>{2}</text>".format(plot_top + (plot_height / 2.0), _AXIS_LABEL_COLOR, _escape_html_text(y_axis_label)))
    svg.append("</svg>")
    legend = None
    if show_legend:
        if bubble_labels:
            legend = []
            for index, label in enumerate(bubble_labels):
                legend.append({
                    "label": label,
                    "color": bubble_colors[index] if index < len(bubble_colors) else (color or "#AEEBFF"),
                })
        else:
            legend = [{"label": series_label or "Series", "color": bubble_colors[0] if bubble_colors else (color or "#AEEBFF")}]
    return _svg_chart_html(title, "".join(svg), legend_items=legend)


def inline_stacked_bar_chart_html(title, labels, datasets, show_legend=True, x_axis_label=None, y_axis_label=None, value_suffix=""):
    """Render a stacked bar chart inline.

    datasets: list of dicts [{label, data, color}]
    """
    labels = list(labels or [])
    datasets = list(datasets or [])
    width = 640
    height = 320
    if not labels or not datasets:
        return _svg_chart_html(title, _empty_svg(width, height, "No stacked data"))
    values_per_label = []
    for label_index in range(len(labels)):
        total = 0.0
        for dataset in datasets:
            data_points = list(dataset.get("data", []))
            total += max(0.0, _coerce_float(data_points[label_index] if label_index < len(data_points) else 0.0, 0.0))
        values_per_label.append(total)
    max_total = max(values_per_label) if values_per_label else 1.0
    if max_total <= 0:
        max_total = 1.0
    plot_left = 52.0 if y_axis_label else 34.0
    plot_right = 18.0
    plot_top = 18.0
    plot_bottom = 74.0 if x_axis_label else 58.0
    plot_width = width - plot_left - plot_right
    plot_height = height - plot_top - plot_bottom
    slot_width = plot_width / float(max(1, len(labels)))
    bar_width = min(56.0, max(16.0, slot_width * 0.64))
    svg = ["<svg class='chart-svg-canvas' viewBox='0 0 {0} {1}' preserveAspectRatio='xMidYMid meet'>".format(width, height)]
    for step in range(5):
        y_grid = plot_top + (plot_height * step / 4.0)
        y_value = max_total - ((max_total * step) / 4.0)
        svg.append("<line x1='{0}' y1='{1}' x2='{2}' y2='{1}' stroke='{3}' stroke-width='1'/>".format(plot_left, y_grid, plot_left + plot_width, _GRID_LINE_COLOR))
        svg.append("<text x='{0}' y='{1}' text-anchor='end' fill='{2}' font-size='10'>{3}</text>".format(plot_left - 8.0, y_grid + 4.0, _TICK_LABEL_COLOR, _format_number(y_value)))
    svg.append("<line x1='{0}' y1='{1}' x2='{2}' y2='{1}' stroke='{3}' stroke-width='1.3'/>".format(plot_left, plot_top + plot_height, plot_left + plot_width, _AXIS_LINE_COLOR))
    svg.append("<line x1='{0}' y1='{1}' x2='{0}' y2='{2}' stroke='{3}' stroke-width='1.3'/>".format(plot_left, plot_top, plot_top + plot_height, _AXIS_LINE_COLOR))
    legend = []
    for dataset_index, dataset in enumerate(datasets):
        dataset_color = dataset.get("color") or _repeat_colors(None, len(datasets))[dataset_index % max(1, len(datasets))]
        legend.append({"label": dataset.get("label", "Series"), "color": dataset_color})
    for label_index, total in enumerate(values_per_label):
        x_pos = plot_left + (slot_width * label_index) + ((slot_width - bar_width) / 2.0)
        current_height = 0.0
        for dataset_index, dataset in enumerate(datasets):
            values = list(dataset.get("data", []))
            value = max(0.0, _coerce_float(values[label_index] if label_index < len(values) else 0.0, 0.0))
            if value <= 0:
                continue
            segment_height = (value / float(max_total)) * plot_height
            y_pos = plot_top + plot_height - current_height - segment_height
            dataset_color = dataset.get("color") or legend[dataset_index]["color"]
            svg.append("<rect x='{0}' y='{1}' width='{2}' height='{3}' fill='{4}'/>".format(x_pos, y_pos, bar_width, max(segment_height, 2.0), dataset_color))
            current_height += segment_height
        svg.append("<text x='{0}' y='{1}' text-anchor='middle' fill='#e6e6e6' font-size='11'>{2}</text>".format(x_pos + (bar_width / 2.0), max(plot_top + 12.0, plot_top + plot_height - current_height - 6.0), _format_value_with_suffix(total, value_suffix)))
        svg.append("<text x='{0}' y='{1}' text-anchor='middle' fill='#cfd8dc' font-size='11'>{2}</text>".format(x_pos + (bar_width / 2.0), height - (30.0 if x_axis_label else 18.0), _escape_html_text(_truncate_label(labels[label_index], 11))))
    if x_axis_label:
        svg.append("<text x='{0}' y='{1}' text-anchor='middle' fill='{2}' font-size='11' font-weight='600'>{3}</text>".format(plot_left + (plot_width / 2.0), height - 6.0, _AXIS_LABEL_COLOR, _escape_html_text(x_axis_label)))
    if y_axis_label:
        svg.append("<text x='18' y='{0}' text-anchor='middle' fill='{1}' font-size='11' font-weight='600' transform='rotate(-90 18 {0})'>{2}</text>".format(plot_top + (plot_height / 2.0), _AXIS_LABEL_COLOR, _escape_html_text(y_axis_label)))
    svg.append("</svg>")
    return _svg_chart_html(title, "".join(svg), legend_items=legend if show_legend else None)
