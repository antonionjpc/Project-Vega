"""Omada-style chart theme helpers for pyRevit output charts.

Provides a modern dark dashboard palette and sensible Chart.js v2 defaults
for legends, titles, and tooltip styling. Designed to work with
pyrevit.coreutils.charts.PyRevitOutputChart.
"""
from __future__ import print_function

# Palette inspired by TP-Link Omada dark dashboard
_OMADA_DARK_SEGMENTS = [
    "#26C6DA",  # cyan
    "#42A5F5",  # blue
    "#7E57C2",  # purple
    "#AB47BC",  # magenta
    "#FF7043",  # orange
    "#FFCA28",  # amber
    "#66BB6A",  # green
    "#26A69A",  # teal
    "#8D6E63",  # brown
    "#78909C",  # blue grey
    "#EC407A",  # pink
    "#9CCC65",  # light green
]

_TITLE_COLOR = "#e6e6e6"
_LABEL_COLOR = "#cfd8dc"
_BORDER_COLOR = "#141414"
_HOVER_BORDER_COLOR = "#e0e0e0"


def segment_colors_for(count):
    """Return a list of `count` segment colors using the Omada palette.

    Colors repeat when `count` exceeds the palette size.
    """
    if count <= 0:
        return []
    colors = []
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
        "fontSize": 20,
        "fontColor": _TITLE_COLOR,
        "fontStyle": "bold",
        "position": "top",
        "fullWidth": True,
        "padding": 12,
    }

    # Legend
    chart.options.legend = {
        "display": True,
        "position": legend_position,
        "fullWidth": False,
        "labels": {
            "fontColor": _LABEL_COLOR,
            "boxWidth": 12,
            "padding": 16,
            "fontSize": 13,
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
    chart.options.maintainAspectRatio = True
    chart.options.aspectRatio = 2.1

def hex_to_rgba(hex_color, alpha=0.5):
    try:
        hex_color = hex_color.lstrip('#')
        r = int(hex_color[0:2], 16)
        g = int(hex_color[2:4], 16)
        b = int(hex_color[4:6], 16)
        return "rgba({},{},{},{})".format(r, g, b, alpha)
    except Exception:
        return "rgba(120,144,156,0.5)"

def style_doughnut_dataset(dataset):
    """Apply ring borders for doughnut/pie segments."""
    dataset.borderColor = _BORDER_COLOR
    dataset.borderWidth = 1
    dataset.hoverBorderColor = _HOVER_BORDER_COLOR
    
def make_bar_chart(output, title, labels, series):
    chart = output.make_bar_chart()
    apply_omada_defaults(chart, title_text=title, legend_position="right")
    chart.data.labels = labels
    for s in series:
        ds = chart.data.new_dataset(s.get("label", "Series"))
        ds.data = s.get("data", [])
        ds.backgroundColor = s.get("color") or segment_colors_for(len(ds.data))
    chart.options.scales = {
        "xAxes": [{"gridLines": {"color": "#333", "borderDash": [4, 2]}}],
        "yAxes": [{"gridLines": {"color": "#333", "borderDash": [4, 2]}}],
    }
    chart.draw()
    return chart

def make_line_chart(output, title, labels, series):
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
    chart = output.make_bar_chart()
    apply_omada_defaults(chart, title_text=title, legend_position="right")
    chart.options.scales = {
        "xAxes": [{"stacked": True, "gridLines": {"color": "#333", "borderDash": [4, 2]}}],
        "yAxes": [{"stacked": True, "gridLines": {"color": "#333", "borderDash": [4, 2]}}]
    }
    chart.data.labels = labels
    cumulative, baseline, delta_abs, colors = [], [], [], []
    cur = start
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
    cum = chart.data.new_dataset("Cumulative")
    cum.type = "line"
    cum.data = cumulative
    cum.borderColor = "#42A5F5"
    cum.backgroundColor = "rgba(0,0,0,0)"
    cum.fill = False
    chart.draw()
    return chart

def make_bubble_groups_chart(output, title, series):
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
