"""Omada-style dashboard helpers for actionable model checker output."""

from __future__ import print_function

from .chart_theme import make_bar_chart, make_doughnut, segment_colors_for

try:
    from pyrevit import coreutils
except Exception:
    class coreutils:
        @staticmethod
        def prepare_html_str(s):
            return s


def _card_html(title, value, subtext, variant="info"):
    return (
        "<div class='omada-card {variant}'>"
        "<h4>{title}</h4>"
        "<div class='value'>{value}</div>"
        "<div class='sub'>{sub}</div>"
        "</div>"
    ).format(variant=variant, title=title, value=value, sub=subtext)


def kpi_row(output, items):
    """Render a KPI row of Omada cards.

    items: list of dicts: {title, value, subtext, variant}
    variants: info|ok|warn|fail
    """
    html = ["<div class='omada-grid'>"]
    for it in items:
        html.append(_card_html(
            it.get("title", ""),
            it.get("value", "-"),
            it.get("subtext", ""),
            it.get("variant", "info")
        ))
    html.append("</div>")
    output.print_html(coreutils.prepare_html_str("".join(html)))


def actions(output, header, steps):
    """Render an actions box with bullet points."""
    html = [
        "<div class='omada-actions'>",
        "<h4>" + coreutils.prepare_html_str(header) + "</h4>",
        "<ul>"
    ]
    for s in steps:
        html.append("<li>" + coreutils.prepare_html_str(s) + "</li>")
    html.extend(["</ul>", "</div>"])
    output.print_html("".join(html))


def warnings_summary(output, total_warnings, critical_count, top_label=None, top_count=None):
    """Convenience renderer for warnings KPIs and actions."""
    items = [
        {
            "title": "Total Warnings",
            "value": str(total_warnings),
            "subtext": "Across all categories",
            "variant": "warn" if total_warnings else "ok",
        },
        {
            "title": "Critical Warnings",
            "value": str(critical_count),
            "subtext": "Requires immediate attention",
            "variant": "fail" if critical_count else "ok",
        },
    ]
    if top_label is not None and top_count is not None:
        items.append({
            "title": "Dominant Type",
            "value": str(top_count),
            "subtext": str(top_label),
            "variant": "info",
        })
    kpi_row(output, items)

    # Suggested actions
    steps = []
    if critical_count:
        steps.append("Resolve critical categories first (duplicates, overlaps, off-axis).")
    if total_warnings:
        steps.append("Use 'Review Warnings' in Revit to isolate and fix issues.")
        steps.append("Filter warnings by type and address highest frequency first.")
    else:
        steps.append("No warnings detected. Maintain model hygiene policies.")
    actions(output, "Recommended Actions", steps)


def optimization_section(output, labels, sizes_mb):
    """Render Optimization section charts (bar + doughnut) with legend-like labels.

    labels: list[str] of component categories
    sizes_mb: list[number] corresponding to labels
    """
    # Bar chart (horizontal if supported by downstream consumer)
    try:
        make_bar_chart(output, 'Component File Sizes (MB)', labels, [
            {"label": "Size (MB)", "data": sizes_mb, "color": segment_colors_for(len(sizes_mb))[2] if isinstance(segment_colors_for(3), list) else None}
        ])
    except Exception:
        pass
    # Doughnut share chart
    try:
        make_doughnut(output, 'Optimization Size Share', labels, sizes_mb)
    except Exception:
        pass
    # Pseudo-legend as actions box to keep alignment in pyRevit output
    steps = ["{}: {} MB".format(l, v) for l, v in zip(labels, sizes_mb)]
    actions(output, "Optimization Legend", steps)
