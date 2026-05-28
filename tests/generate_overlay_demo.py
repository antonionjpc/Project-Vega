import os, sys
import json

# Point Python to the UI helpers folder
UI_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, 'extensions', 'JPC Admin.extension', 'lib', 'ui'))
if UI_DIR not in sys.path:
    sys.path.append(UI_DIR)

try:
    import chart_theme
except Exception as e:
    raise SystemExit("Failed to import chart_theme from {}: {}".format(UI_DIR, e))

# Sample data to mirror 'Warnings by Type (Ranked)'
labels = [
    'Overlapping Elements',
    'Duplicate Instances',
    'Off-Axis Geometry',
    'Unconstrained Elements',
    'Ambiguous Constraints',
]
values = [42, 35, 27, 18, 12]
TARGET = 50  # sample threshold (warningsTres)

html_parts = []
html_parts.append("<!DOCTYPE html>")
html_parts.append("<html><head><meta charset='utf-8'>")
# Minimal embedded CSS for legend + card demo
html_parts.append("<style>body{background:#0c0c0c;color:#e6e6e6;font-family:Segoe UI, Arial, sans-serif;margin:20px;} .chart-item{background:#111;border:1px solid #333;border-radius:6px;padding:10px;margin:8px 0;} .omada-legend{background:#111;border:1px solid #333;border-radius:6px;padding:10px;margin:8px 0;} .omada-legend h4{margin:0 0 8px;} .omada-legend ul{list-style:none;padding:0;margin:0;display:flex;flex-wrap:wrap;gap:10px;} .omada-legend li{display:flex;align-items:center;gap:6px;} .swatch{display:inline-block;width:12px;height:12px;border-radius:2px;border:1px solid #222;} .row-grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;align-items:start;} .spark-caption{font-size:10px;color:#cfd8dc;margin-top:4px;}</style>")
# Chart.js CDN
html_parts.append("<script src='https://cdn.jsdelivr.net/npm/chart.js@2.9.4/dist/Chart.min.js'></script>")
html_parts.append("</head><body>")
html_parts.append("<h2>Warnings Demo: Ranked Bar with Target Overlay</h2>")
html_parts.append("<div class='row-grid'>")
html_parts.append("<div class='omada-actions'><h4>Actions</h4><ul><li>Resolve critical warning types first.</li><li>Use Review Warnings to isolate and fix issues.</li><li>Filter by type; address highest frequency.</li></ul></div>")

# External legend block to show segment labels + target swatch
palette = chart_theme.segment_colors_for(len(labels))
legend_html = ["<div class='omada-legend'><h4>Legend</h4><ul>"]
for lbl, clr in zip(labels, palette):
    legend_html.append("<li><span class='swatch' style='background:{}'></span><span class='lbl'>{}</span></li>".format(clr, lbl))
legend_html.append("<li><span class='swatch' style='background:transparent;border:2px dashed #F0ABFF'></span><span class='lbl'>Target ({})</span></li>".format(TARGET))
legend_html.append("</ul></div>")
html_parts.append("".join(legend_html))

# Chart block using helper
html_parts.append(chart_theme.inline_horizontal_bar_with_target_html(
    title="Warnings by Type (Ranked)",
    labels=labels,
    series_label="Count",
    data=values,
    target=TARGET,
    color="#6A4FB2",
    target_color="#F0ABFF",
    show_legend=True,
))
html_parts.append("</div>")
html_parts.append("</body></html>")

OUT_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), 'vega-overlay-demo.html'))
with open(OUT_PATH, 'w', encoding='utf-8') as f:
    f.write("".join(html_parts))

print("Wrote:", OUT_PATH)
