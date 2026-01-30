"""Omada-style chart theme helpers for pyRevit output charts.

Provides a modern dark dashboard palette and sensible Chart.js v2 defaults
for legends, titles, and tooltip styling. Designed to work with
pyrevit.coreutils.charts.PyRevitOutputChart.
"""
from __future__ import print_function
import json
import time


# Palette inspired by TP-Link Omada dark dashboard
_OMADA_DARK_SEGMENTS = [
    "#AEEBFF",  # teal/cyan
    "#6A4FB2",  # purple
    "#F0ABFF",  # lilac
    "#FF4BBF",  # magenta
    "#88979E",  # neutral grey
]

_TITLE_COLOR = "#e6e6e6"
_LABEL_COLOR = "#cfd8dc"
_BORDER_COLOR = "#141414"
_HOVER_BORDER_COLOR = "#e0e0e0"

# Palettes matching Omada sample (tests/demos/model-health/Omada-ModelChecker-Sample.html)
MBLUES   = ['#F0ABFF','#F5C2FF','#FAD6FF','#FFE6FF','#FFF0FF']
MTEALS   = ['#AEEBFF','#B7F5FF','#C2F8FF','#D0FBFF','#E6FDFF']
MAMBERS  = ['#3B2A5A','#4A3873','#5A4790','#6A4FB2','#7B62C8']
MDANGER  = ['#FF9EE1','#FF7FD5','#FF61C9','#FF4BBF','#FF37B6']
MNEUTRAL = ['#B0BEC5','#9AA7AE','#88979E','#6F8690','#5D7480']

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


# ---- Inline Chart.js HTML helpers -----------------------------------------
def _new_canvas_id(prefix="chart"):
    """Return a unique canvas id.

    Combine a millisecond timestamp with an incrementing counter to avoid
    collisions when multiple charts are created in the same tick.
    """
    counter = getattr(_new_canvas_id, "counter", 0)
    counter = (counter + 1) % 1000000
    _new_canvas_id.counter = counter
    return "%s%s%s" % (prefix, int(time.time() * 1000), counter)


# One-time Chart.js defaults snippet to normalize typography/colors
_CHART_DEFAULTS_SNIPPET = (
    "try{if(window.Chart&&Chart.defaults&&Chart.defaults.global){"
    "var d=Chart.defaults.global;"
    "d.defaultFontFamily='Segoe UI, Arial, sans-serif';"
    "d.defaultFontColor='#cfd8dc';"
    "d.defaultFontSize=10;"
    "}}catch(e){}"
)


def _default_options(title_text=None, legend_position="right", show_legend=True, aspect_ratio=1.8):
    return {
        "responsive": True,
        "tooltips": {
            "enabled": True,
            "intersect": True,
            "backgroundColor": "rgba(0,0,0,0.85)",
            "displayColors": True,
            "caretSize": 6,
            "titleFontSize": 11,
            "bodyFontSize": 10,
            "footerFontSize": 9,
        },
        "maintainAspectRatio": False,
        "aspectRatio": aspect_ratio,
        "layout": {"padding": {"left": 6, "right": 12, "top": 2, "bottom": 2}},
        "title": {
            "display": bool(title_text),
            "text": title_text or "",
            "fontSize": 14,
            "fontColor": _TITLE_COLOR,
            "fontStyle": "bold",
            "position": "top",
            "fullWidth": True,
            "padding": 8,
        },
        "legend": {
            "display": bool(show_legend),
            "position": legend_position,
            "fullWidth": False,
            "labels": {
                "fontColor": _LABEL_COLOR,
                "boxWidth": 10,
                "padding": 8,
                "fontSize": 10,
                "usePointStyle": True,
            },
        },
        "scales": {
            "xAxes": [{
                "ticks": {"autoSkip": True, "maxRotation": 0, "minRotation": 0, "fontSize": 10, "padding": 2, "maxTicksLimit": 5}
            }],
            "yAxes": [{
                "ticks": {"autoSkip": True, "fontSize": 10, "padding": 2, "maxTicksLimit": 5}
            }]
        },
    }


def inline_doughnut_chart_html(title, labels, data, colors=None, show_legend=False):
    cid = _new_canvas_id("chart")
    ds = {
        "label": "Series",
        "data": list(data or []),
        "backgroundColor": colors or segment_colors_for(len(data or [])),
        "borderColor": _BORDER_COLOR,
        "borderWidth": 1,
        "hoverBorderColor": _HOVER_BORDER_COLOR,
    }
    opts = _default_options(title_text=title, legend_position="right", show_legend=show_legend, aspect_ratio=2.1)
    html = ["<div class='chart-item'>", "<canvas id='{}'></canvas>".format(cid), "<script>"]
    html.append("var ctx=document.getElementById('{}').getContext('2d');".format(cid))
    html.append(_CHART_DEFAULTS_SNIPPET)
    obj = {
        "type": "doughnut",
        "data": {"labels": list(labels or []), "datasets": [ds]},
        "options": opts,
    }
    html.append("var chart=new Chart(ctx, {});".format(json.dumps(obj)))
    html.append("</script>")
    html.append("</div>")
    return "".join(html)


def inline_line_chart_html(title, labels, series_label, series, color="#26C6DA", aspect_ratio=3.0, show_legend=False):
    cid = _new_canvas_id("chart")
    ds = {
        "label": series_label or "Series",
        "data": list(series or []),
        "backgroundColor": color,
        "borderColor": color,
        "fill": False,
        "pointRadius": 0,
    }
    opts = _default_options(title_text=title, legend_position="right", show_legend=show_legend, aspect_ratio=aspect_ratio)
    # Hide axes for sparkline-like charts if no title
    if not title:
        opts["title"]["display"] = False
        opts["legend"]["display"] = False
        opts["layout"] = {"padding": {"left": 0, "right": 0, "top": 0, "bottom": 0}}
        opts["scales"] = {"xAxes": [{"display": False}], "yAxes": [{"display": False}]}
    html = ["<div class='chart-item'>", "<canvas id='{}'></canvas>".format(cid), "<script>"]
    html.append("var ctx=document.getElementById('{}').getContext('2d');".format(cid))
    html.append(_CHART_DEFAULTS_SNIPPET)
    obj = {
        "type": "line",
        "data": {"labels": list(labels or []), "datasets": [ds]},
        "options": opts,
    }
    html.append("var chart=new Chart(ctx, {});".format(json.dumps(obj)))
    html.append("</script>")
    if not title and series_label:
        html.append("<div class='spark-caption'>" + (series_label or "") + "</div>")
    html.append("</div>")
    return "".join(html)


def inline_bar_chart_html(title, labels, series_label, data, color=None, show_legend=True):
    cid = _new_canvas_id("chart")
    ds = {
        "label": series_label or "Series",
        "data": list(data or []),
        "backgroundColor": color or segment_colors_for(len(data or [])),
    }
    opts = _default_options(title_text=title, legend_position="right", show_legend=show_legend, aspect_ratio=2.1)
    opts["scales"] = {
        "xAxes": [{
            "gridLines": {"color": "#333", "borderDash": [4, 2]},
            "ticks": {"autoSkip": True, "maxRotation": 0, "fontSize": 11, "maxTicksLimit": 6}
        }],
        "yAxes": [{
            "gridLines": {"color": "#333", "borderDash": [4, 2]},
            "ticks": {"autoSkip": True, "fontSize": 11, "maxTicksLimit": 6}
        }],
    }
    opts["elements"] = {"rectangle": {"borderSkipped": "left"}}
    opts["barPercentage"] = 0.7
    opts["categoryPercentage"] = 0.7
    html = ["<div class='chart-item'>", "<canvas id='{}'></canvas>".format(cid), "<script>"]
    html.append("var ctx=document.getElementById('{}').getContext('2d');".format(cid))
    html.append(_CHART_DEFAULTS_SNIPPET)
    obj = {
        "type": "bar",
        "data": {"labels": list(labels or []), "datasets": [ds]},
        "options": opts,
    }
    html.append("var chart=new Chart(ctx, {});".format(json.dumps(obj)))
    html.append("</script>")
    html.append("</div>")
    return "".join(html)


def inline_horizontal_bar_chart_html(title, labels, series_label, data, color=None, show_legend=True):
    cid = _new_canvas_id("chart")
    ds = {
        "label": series_label or "Series",
        "data": list(data or []),
        "backgroundColor": color or segment_colors_for(len(data or [])),
    }
    opts = _default_options(title_text=title, legend_position="right", show_legend=show_legend, aspect_ratio=2.1)
    opts["scales"] = {
        "xAxes": [{
            "gridLines": {"color": "#333", "borderDash": [4, 2]},
            "ticks": {"autoSkip": True, "fontSize": 10, "maxTicksLimit": 5}
        }],
        "yAxes": [{
            "gridLines": {"color": "#333", "borderDash": [4, 2]},
            "ticks": {"autoSkip": True, "fontSize": 10, "maxTicksLimit": 5}
        }],
    }
    opts["barPercentage"] = 0.7
    opts["categoryPercentage"] = 0.7
    html = ["<div class='chart-item'>", "<canvas id='{}'></canvas>".format(cid), "<script>"]
    html.append("var ctx=document.getElementById('{}').getContext('2d');".format(cid))
    html.append(_CHART_DEFAULTS_SNIPPET)
    obj = {
        "type": "horizontalBar",
        "data": {"labels": list(labels or []), "datasets": [ds]},
        "options": opts,
    }
    html.append("var chart=new Chart(ctx, {});".format(json.dumps(obj)))
    html.append("</script>")
    html.append("</div>")
    return "".join(html)


def inline_horizontal_bar_with_target_html(title, labels, series_label, data, target, color=None, target_color="#F0ABFF", show_legend=True):
    """Render a horizontal bar chart with an overlaid target line.

    - Bars show the ranked values per label
    - A dashed line overlays at the same target value for all categories
    """
    cid = _new_canvas_id("chart")
    bar_ds = {
        "label": series_label or "Series",
        "data": list(data or []),
        "backgroundColor": color or segment_colors_for(len(data or [])),
    }
    # Line overlay at constant target across categories
    tgt_vals = [float(target or 0)] * len(list(labels or []))
    line_ds = {
        "type": "line",
        "label": "Target",
        "data": tgt_vals,
        "fill": False,
        "borderColor": target_color or "#F0ABFF",
        "backgroundColor": "rgba(0,0,0,0)",
        "borderWidth": 2,
        "pointRadius": 0,
        "borderDash": [6, 4],
        "showLine": True,
        "spanGaps": True,
        "order": 99,
        "yAxisID": "y-axis-0",
        "xAxisID": "x-axis-0",
    }
    opts = _default_options(title_text=title, legend_position="right", show_legend=show_legend, aspect_ratio=2.2)
    opts["scales"] = {
        "xAxes": [{
            "gridLines": {"color": "#333", "borderDash": [4, 2]},
            "ticks": {"autoSkip": True, "fontSize": 10, "maxTicksLimit": 5}
        }],
        "yAxes": [{
            "gridLines": {"color": "#333", "borderDash": [4, 2]},
            "ticks": {"autoSkip": True, "fontSize": 10, "maxTicksLimit": 5}
        }],
    }
    opts["elements"] = {"rectangle": {"borderSkipped": "left"}, "line": {"tension": 0}}
    opts["barPercentage"] = 0.7
    opts["categoryPercentage"] = 0.7
    html = ["<div class='chart-item'>", "<canvas id='{}'></canvas>".format(cid), "<script>"]
    html.append("var ctx=document.getElementById('{}').getContext('2d');".format(cid))
    html.append(_CHART_DEFAULTS_SNIPPET)
    obj = {
        "type": "horizontalBar",
        "data": {"labels": list(labels or []), "datasets": [bar_ds, line_ds]},
        "options": opts,
    }
    html.append("var chart=new Chart(ctx, {});".format(json.dumps(obj)))
    html.append("</script>")
    html.append("</div>")
    return "".join(html)

def inline_bubble_chart_html(title, series_label, points, color="rgba(174,235,255,0.35)", show_legend=True):
    """Render a bubble chart inline using provided points [{x,y,r}]."""
    cid = _new_canvas_id("chart")
    ds = {
        "label": series_label or "Series",
        "data": list(points or []),
        "backgroundColor": color,
    }
    opts = _default_options(title_text=title, legend_position="right", show_legend=show_legend, aspect_ratio=2.0)
    opts["scales"] = {
        "xAxes": [{"ticks": {"beginAtZero": True, "autoSkip": True, "maxTicksLimit": 5, "fontSize": 11}, "gridLines": {"color": "#333", "borderDash": [4, 2]}}],
        "yAxes": [{"ticks": {"beginAtZero": True, "autoSkip": True, "maxTicksLimit": 5, "fontSize": 11}, "gridLines": {"color": "#333", "borderDash": [4, 2]}}],
    }
    html = ["<div class='chart-item'>", "<canvas id='{}'></canvas>".format(cid), "<script>"]
    html.append("var ctx=document.getElementById('{}').getContext('2d');".format(cid))
    html.append(_CHART_DEFAULTS_SNIPPET)
    obj = {
        "type": "bubble",
        "data": {"datasets": [ds]},
        "options": opts,
    }
    html.append("var chart=new Chart(ctx, {});".format(json.dumps(obj)))
    html.append("</script>")
    if not title and series_label:
        html.append("<div class='spark-caption'>" + (series_label or "") + "</div>")
    html.append("</div>")
    return "".join(html)


def inline_stacked_bar_chart_html(title, labels, datasets, show_legend=True):
    """Render a stacked bar chart inline.

    datasets: list of dicts [{label, data, color}]
    """
    cid = _new_canvas_id("chart")
    ds_objs = []
    for s in (datasets or []):
        ds_objs.append({
            "label": s.get("label", "Series"),
            "data": list(s.get("data", [])),
            "backgroundColor": s.get("color") or segment_colors_for(len(labels or [])),
        })
    opts = _default_options(title_text=title, legend_position="right", show_legend=show_legend, aspect_ratio=2.1)
    opts["scales"] = {
        "xAxes": [{"stacked": True, "gridLines": {"color": "#333", "borderDash": [4, 2]}}],
        "yAxes": [{"stacked": True, "gridLines": {"color": "#333", "borderDash": [4, 2]}}],
    }
    html = ["<div class='chart-item'>", "<canvas id='{}'></canvas>".format(cid), "<script>"]
    html.append("var ctx=document.getElementById('{}').getContext('2d');".format(cid))
    html.append(_CHART_DEFAULTS_SNIPPET)
    obj = {
        "type": "bar",
        "data": {"labels": list(labels or []), "datasets": ds_objs},
        "options": opts,
    }
    html.append("var chart=new Chart(ctx, {});".format(json.dumps(obj)))
    html.append("</script>")
    html.append("</div>")
    return "".join(html)
