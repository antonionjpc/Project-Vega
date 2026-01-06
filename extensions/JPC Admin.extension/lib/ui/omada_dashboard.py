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


def warnings_summary(output, total_warnings, critical_count, top_label=None, top_count=None, print_actions=True):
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

    if print_actions:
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
    """Render Optimization section in a four-column row-grid.

    Columns: Actions (Recommended), Legend (sizes), Bar chart, Doughnut chart
    """
    # Recommended actions (static suggestions to match sample layout)
    rec_actions = [
        "Purge unused families and groups",
        "Review hidden elements in views",
        "Disable analytical model for non-structural",
        "Consolidate Enscape assets where possible",
    ]
    legend_steps = ["{}: {} MB".format(l, v) for l, v in zip(labels, sizes_mb)]

    output.print_html("<div class='row-grid'>")
    try:
        actions(output, "Optimization Actions", rec_actions)
    except Exception:
        pass
    try:
        actions(output, "Optimization Legend", legend_steps)
    except Exception:
        pass
    # Bar chart (column 3)
    try:
        output.print_html("<div class='chart-item'>")
        make_bar_chart(output, 'Component File Sizes (MB)', labels, [
            {"label": "Size (MB)", "data": sizes_mb, "color": segment_colors_for(len(sizes_mb))[2] if isinstance(segment_colors_for(3), list) else None}
        ])
        output.print_html("</div>")
    except Exception:
        pass
    # Doughnut chart (column 4)
    try:
        output.print_html("<div class='chart-item'>")
        make_doughnut(output, 'Optimization Size Share', labels, sizes_mb)
        output.print_html("</div>")
    except Exception:
        pass
    output.print_html("</div>")
