import os, sys

# Paths
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
UI_DIR = os.path.join(ROOT, 'extensions', 'JPC Admin.extension', 'lib', 'ui')
CSS_PATH = os.path.join(UI_DIR, 'vega-outputstyles.css')

if UI_DIR not in sys.path:
    sys.path.append(UI_DIR)

try:
    import chart_theme
except Exception as e:
    raise SystemExit('Failed to import chart_theme: %s' % e)

# Sample data across sections
summary_sparks = {
    'Model Size': [50,55,60,58,62,65,63,66,68,70],
    'Warnings': [40,42,45,44,48,50,49,52,53,55],
    'Views': [120,130,140,135,145,150,155,160,165,170],
    'Links': [4,5,6,6,7,7,8,8,9,10],
}
warnings_labels = ['Overlaps','Duplicates','Off-Axis','Unconstrained','Ambiguous']
warnings_counts = [42,35,27,18,12]
warnings_target = 50
links_labels = ['Host','Overlay']
links_counts = [8, 6]
views_disc = ['Arch','Str','MEP']
views_placement = ['On Sheets','Not on Sheets']
views_data = [
    {'label':'Arch-On', 'data':[60,], 'color':'#6A4FB2'},
]
views_stacked = [
    {'label':'Arch (On)','data':[60], 'color':'#6A4FB2'},
    {'label':'Arch (Not)','data':[20], 'color':'#F0ABFF'},
    {'label':'Str (On)','data':[50], 'color':'#6A4FB2'},
    {'label':'Str (Not)','data':[25], 'color':'#F0ABFF'},
    {'label':'MEP (On)','data':[40], 'color':'#6A4FB2'},
    {'label':'MEP (Not)','data':[30], 'color':'#F0ABFF'},
]
elem_top_labels = ['Materials','Families','Groups','3D Views','Schedules']
elem_top_values = [100, 360, 85, 95, 70]
worksets_top_labels = ['Active','Inactive','View-Only','Read-Only']
worksets_top_values = [12, 4, 3, 6]

# Read unified CSS and inline
try:
    with open(CSS_PATH, 'r', encoding='utf-8') as f:
        css = f.read()
except Exception:
    css = 'body{background:#0c0c0c;color:#e6e6e6;font-family:Segoe UI, Arial, sans-serif;margin:20px;}'

parts = []
parts.append('<!DOCTYPE html>')
parts.append('<html><head><meta charset="utf-8">')
parts.append('<style>%s</style>' % css)
parts.append('<script src="https://cdn.jsdelivr.net/npm/chart.js@2.9.4/dist/Chart.min.js"></script>')
parts.append('</head><body>')

# Summary
parts.append('<div class="section"><a id="summary"></a><h2>Summary</h2>')
# KPI cards
cards = [
    {"title":"Warnings","value":str(sum(warnings_counts)),"subtext":"", "variant":"warn"},
    {"title":"Links","value":str(sum(links_counts)),"subtext":"", "variant":"info"},
    {"title":"Views","value":str(60+20+50+25+40+30),"subtext":"", "variant":"info"},
]
parts.append('<div class="card-wrap"><div class="omada-grid">')
for c in cards:
    parts.append('<div class="omada-card %s"><h4>%s</h4><div class="value">%s</div><div class="sub">%s</div></div>' % (c['variant'], c['title'], c['value'], c['subtext']))
parts.append('</div></div>')
# Spark strip
parts.append('<div class="spark-strip">')
for lbl, series in summary_sparks.items():
    parts.append(chart_theme.inline_line_chart_html(None, list(range(1,len(series)+1)), lbl, series, color="#AEEBFF", aspect_ratio=3.0, show_legend=False))
parts.append('</div>')
parts.append('</div>')

# Warnings
parts.append('<div class="section"><a id="warnings"></a><h2>Warnings</h2>')
# Actions + Legend
parts.append('<div class="row-grid">')
parts.append('<div class="omada-actions"><h4>Actions</h4><ul><li>Resolve critical categories first.</li><li>Filter by type and fix highest frequency.</li></ul></div>')
# Legend
cols = chart_theme.segment_colors_for(len(warnings_labels))
legend = ['<div class="omada-legend"><h4>Legend</h4><ul>']
for lbl, clr in zip(warnings_labels, cols):
    legend.append('<li><span class="swatch" style="background:%s"></span><span class="lbl">%s</span></li>' % (clr, lbl))
legend.append('<li><span class="swatch" style="background:transparent;border:2px dashed #F0ABFF"></span><span class="lbl">Target (%s)</span></li>' % warnings_target)
legend.append('</ul></div>')
parts.append(''.join(legend))
# Charts
parts.append(chart_theme.inline_doughnut_chart_html('Warning Count by Type', warnings_labels, warnings_counts, cols, show_legend=False))
parts.append(chart_theme.inline_horizontal_bar_with_target_html('Warnings by Type (Ranked)', warnings_labels, 'Count', warnings_counts, warnings_target, color='#6A4FB2', target_color='#F0ABFF', show_legend=True))
parts.append('</div>')
parts.append('</div>')

# Optimization
parts.append('<div class="section"><a id="optimization"></a><h2>Optimization</h2>')
labels_opt = ['Links','Families','Groups','3D Views','Views (Hidden)','Analytical Model','Materials','Enscape Assets']
sizes_mb = [520,360,130,95,70,55,100,180]
# KPI cards
total_size = sum(sizes_mb)
largest_idx = max(range(len(sizes_mb)), key=lambda i: sizes_mb[i])
largest_label, largest_val = labels_opt[largest_idx], sizes_mb[largest_idx]
heavy_components = [(l, v) for l, v in zip(labels_opt, sizes_mb) if v >= 100]
parts.append('<div class="card-wrap"><div class="omada-grid">')
parts.append('<div class="omada-card info"><h4>Total Size (MB)</h4><div class="value">%s</div><div class="sub">Components sum</div></div>' % total_size)
parts.append('<div class="omada-card %s"><h4>Largest Component</h4><div class="value">%s</div><div class="sub">%s</div></div>' % ('fail' if largest_val>=100 else 'warn', largest_val, largest_label))
parts.append('<div class="omada-card %s"><h4>Heavy Components</h4><div class="value">%s</div><div class="sub">&gt;=100MB</div></div>' % ('fail' if len(heavy_components)>=1 else 'ok', len(heavy_components)))
hidden_val = sizes_mb[labels_opt.index('Views (Hidden)')]
parts.append('<div class="omada-card %s"><h4>Hidden Views (MB)</h4><div class="value">%s</div><div class="sub">Reduce where possible</div></div>' % ('warn' if hidden_val<50 else 'fail', hidden_val))
parts.append('</div></div>')
# Actions + Legend + Charts
parts.append('<div class="row-grid">')
parts.append('<div class="omada-actions"><h4>Actions</h4><ul>')
for name, val in sorted(heavy_components, key=lambda x: x[1], reverse=True)[:3]:
    if name in ("Families","Groups"):
        parts.append('<li>Purge unused %s</li>' % name.lower())
    elif name == 'Links':
        parts.append('<li>Audit and unload stale links</li>')
    elif name == 'Views (Hidden)':
        parts.append('<li>Review hidden elements across views</li>')
    elif name == 'Analytical Model':
        parts.append('<li>Disable analytical model where not needed</li>')
    elif name == 'Enscape Assets':
        parts.append('<li>Consolidate Enscape assets and proxies</li>')
    else:
        parts.append('<li>Optimize %s size/usage</li>' % name.lower())
parts.append('</ul></div>')
opt_cols = chart_theme.segment_colors_for(len(sizes_mb))
lg = ['<div class="omada-legend"><h4>Components</h4><ul>']
for l, c in zip(labels_opt, opt_cols):
    lg.append('<li><span class="swatch" style="background:%s"></span><span class="lbl">%s</span></li>' % (c, l))
lg.append('</ul></div>')
parts.append(''.join(lg))
parts.append(chart_theme.inline_bar_chart_html('Component File Sizes (MB)', labels_opt, 'Size', sizes_mb, color=None, show_legend=True))
parts.append(chart_theme.inline_doughnut_chart_html('Size Share', labels_opt, sizes_mb, colors=opt_cols, show_legend=False))
parts.append('</div>')
parts.append('</div>')

# Links
parts.append('<div class="section"><a id="links"></a><h2>Links</h2>')
parts.append('<div class="row-grid">')
parts.append('<div class="omada-actions"><h4>Actions</h4><ul><li>Pin host links; minimize overlays.</li><li>Unload unused links.</li></ul></div>')
parts.append('<div class="omada-legend"><h4>Legend</h4><ul><li><span class="swatch" style="background:#AEEBFF"></span><span class="lbl">Host</span></li><li><span class="swatch" style="background:#6A4FB2"></span><span class="lbl">Overlay</span></li></ul></div>')
parts.append(chart_theme.inline_doughnut_chart_html('Link Modes', links_labels, links_counts, ['#AEEBFF','#6A4FB2'], show_legend=False))
parts.append(chart_theme.inline_horizontal_bar_chart_html('Link Ages (Buckets)', ['<7d','7-30d','30-90d','>90d'], 'Count', [2,4,5,3], color='#6A4FB2', show_legend=True))
parts.append('</div>')
parts.append('</div>')

# Views
parts.append('<div class="section"><a id="views"></a><h2>Views</h2>')
parts.append('<div class="row-grid">')
parts.append('<div class="omada-actions"><h4>Actions</h4><ul><li>Place key views on sheets.</li><li>Reduce not-on-sheet views.</li></ul></div>')
parts.append('<div class="omada-legend"><h4>Legend</h4><ul><li><span class="swatch" style="background:#6A4FB2"></span><span class="lbl">On Sheets</span></li><li><span class="swatch" style="background:#F0ABFF"></span><span class="lbl">Not on Sheets</span></li></ul></div>')
parts.append(chart_theme.inline_stacked_bar_chart_html('Views by Discipline & Placement', ['Arch','Str','MEP'], [
    {'label':'On Sheets','data':[60,50,40],'color':'#6A4FB2'},
    {'label':'Not on Sheets','data':[20,25,30],'color':'#F0ABFF'},
], show_legend=True))
parts.append(chart_theme.inline_doughnut_chart_html('Readiness', ['Ready','Needs Work'], [140, 75], ['#AEEBFF','#FF4BBF'], show_legend=False))
parts.append('</div>')
parts.append('</div>')

# Elements
parts.append('<div class="section"><a id="elements"></a><h2>Elements</h2>')
parts.append('<div class="row-grid">')
parts.append('<div class="omada-actions"><h4>Actions</h4><ul><li>Reduce heavy materials and families.</li><li>Consolidate groups and assets.</li></ul></div>')
parts.append('<div class="omada-legend"><h4>Legend</h4><ul><li><span class="swatch" style="background:#6A4FB2"></span><span class="lbl">Primary</span></li><li><span class="swatch" style="background:#AEEBFF"></span><span class="lbl">Secondary</span></li></ul></div>')
parts.append(chart_theme.inline_doughnut_chart_html('Elements Breakdown', ['Materials','Families','Groups'], [100,360,85], ['#AEEBFF','#6A4FB2','#F0ABFF'], show_legend=False))
parts.append(chart_theme.inline_horizontal_bar_chart_html('Top Categories (Ranked)', elem_top_labels, 'Count', elem_top_values, color='#6A4FB2', show_legend=True))
parts.append('</div>')
parts.append('</div>')

# Worksets
parts.append('<div class="section"><a id="worksets"></a><h2>Worksets</h2>')
parts.append('<div class="row-grid">')
parts.append('<div class="omada-actions"><h4>Actions</h4><ul><li>Deactivate inactive worksets.</li><li>Review view-only access.</li></ul></div>')
parts.append('<div class="omada-legend"><h4>Legend</h4><ul><li><span class="swatch" style="background:#6A4FB2"></span><span class="lbl">Active</span></li><li><span class="swatch" style="background:#AEEBFF"></span><span class="lbl">Inactive</span></li></ul></div>')
parts.append(chart_theme.inline_doughnut_chart_html('Workset Activity', ['Active','Inactive'], [12,7], ['#6A4FB2','#AEEBFF'], show_legend=False))
parts.append(chart_theme.inline_horizontal_bar_chart_html('Top Worksets (Ranked)', worksets_top_labels, 'Count', worksets_top_values, color='#6A4FB2', show_legend=True))
parts.append('</div>')
parts.append('</div>')

parts.append('</body></html>')

OUT = os.path.join(os.path.dirname(__file__), 'vega-full-layout-demo.html')
with open(OUT, 'w', encoding='utf-8') as f:
    f.write(''.join(parts))
print('Wrote:', OUT)
