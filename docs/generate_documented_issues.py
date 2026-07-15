"""Generate docs/documented-issues.html from Documented_Issues_v1.xml.

The Help Index button (extensions/JPC Config.extension/Vega.tab/Config.panel/
Help Index.pushbutton) opens documented-issues.html as its primary target.
That file is static: it embeds the XML data as JSON at generation time so it
works when opened via file:// without hitting local-fetch/CORS restrictions.

Re-run this script whenever Documented_Issues_v1.xml changes:

    python docs/generate_documented_issues.py

Optional arguments let you point at a different source XML or output path,
e.g. for testing:

    python docs/generate_documented_issues.py --xml path\\to\\other.xml --out path\\to\\out.html
"""
import argparse
import json
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

DOCS_DIR = Path(__file__).parent
DEFAULT_XML_PATH = DOCS_DIR / "Documented_Issues_v1.xml"
DEFAULT_OUT_PATH = DOCS_DIR / "documented-issues.html"

# Maps the XML's `color` attribute to the existing `.omada-card` variant
# classes defined in vega-outputstyles.css (info/warn/fail/ok).
COLOR_TO_VARIANT = {"purple": "ok", "pink": "warn"}

PAGE_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Vega Documented Issues</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="stylesheet" href="vega-outputstyles.css">
    <style>
        .vega-page {{ box-sizing: border-box; margin: 0 auto; max-width: 1480px; padding: 0 18px 24px; width: 100%; }}
        .vega-page *, .vega-page *:before, .vega-page *:after {{ box-sizing: inherit; }}
        .header {{ display: flex; flex-wrap: wrap; align-items: baseline; gap: 12px; padding: 14px 18px; border-bottom: 1px solid rgba(255,255,255,0.24); }}
        .header .title {{ font-size: 22px; font-weight: 700; color: var(--text-primary); }}
        .header .stats {{ color: var(--text-secondary); font-size: 12px; }}
        .toolbar {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin: 16px 18px; }}
        .toolbar input[type="search"] {{
            flex: 1 1 260px; background: #121212; border: 1px solid #2a2a2a; border-radius: 8px;
            color: var(--text-primary); padding: 8px 12px; font-size: 13px;
        }}
        .toolbar input[type="search"]:focus {{ outline: none; border-color: var(--accent-pink); }}
        .group-filters {{ display: flex; flex-wrap: wrap; gap: 6px; }}
        .group-filters button {{
            background: #121212; border: 1px solid #2a2a2a; border-radius: 20px; color: var(--text-secondary);
            padding: 6px 14px; font-size: 12px; cursor: pointer; transition: all 0.15s ease;
        }}
        .group-filters button:hover {{ border-color: var(--accent-cyan); color: var(--text-primary); }}
        .group-filters button.active {{ background: var(--accent-purple); color: #fff; border-color: var(--accent-purple); }}
        .omada-card {{ cursor: default; width: 100%; }}
        .omada-card .comment-link {{ display: inline-block; margin-top: 6px; font-size: 11px; color: var(--accent-cyan); text-decoration: none; }}
        .omada-card .comment-link:hover {{ text-decoration: underline; }}
        .omada-card .comment-text {{ margin-top: 6px; font-size: 11px; color: #9aa5ad; }}
        .issues-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 10px; margin: 10px 18px 14px; }}
        .empty-message {{ color: #9aa5ad; padding: 24px 18px; text-align: center; }}
        footer {{ text-align: center; color: #9aa5ad; font-size: 11px; padding: 16px; border-top: 1px solid rgba(255,255,255,0.16); }}
    </style>
</head>
<body>
    <div class="vega-page">
        <div class="header">
            <div class="title">Vega Documented Issues</div>
            <div class="stats" id="stats-line">Loading...</div>
        </div>

        <div class="toolbar">
            <input type="search" id="search-input" placeholder="Search issue text or notes..." autocomplete="off">
            <div class="group-filters" id="group-filters"></div>
        </div>

        <div class="issues-grid" id="issues-grid">
            <div class="empty-message">Loading documented issues...</div>
        </div>

        <footer>
            <p>Generated: {generated} | Source: Documented_Issues_v1.xml | {count} entries</p>
        </footer>
    </div>

    <script id="issues-data" type="application/json">
{issues_json}
    </script>
    <script id="groups-data" type="application/json">{groups_json}</script>

    <script>
    document.addEventListener('DOMContentLoaded', function () {{
        var grid = document.getElementById('issues-grid');
        var statsLine = document.getElementById('stats-line');
        var searchInput = document.getElementById('search-input');
        var groupFiltersEl = document.getElementById('group-filters');

        var issues = JSON.parse(document.getElementById('issues-data').textContent);
        var groups = JSON.parse(document.getElementById('groups-data').textContent);
        var activeGroup = 'All';

        function buildGroupFilters() {{
            var allGroups = ['All'].concat(groups);
            groupFiltersEl.innerHTML = '';
            allGroups.forEach(function (group) {{
                var btn = document.createElement('button');
                btn.textContent = group;
                if (group === activeGroup) btn.className = 'active';
                btn.addEventListener('click', function () {{
                    activeGroup = group;
                    buildGroupFilters();
                    render();
                }});
                groupFiltersEl.appendChild(btn);
            }});
        }}

        function escapeHtml(str) {{
            var div = document.createElement('div');
            div.textContent = str;
            return div.innerHTML;
        }}

        function isUrl(value) {{
            return /^https?:\\/\\//i.test(value || '');
        }}

        function render() {{
            var query = searchInput.value.trim().toLowerCase();
            var filtered = issues.filter(function (issue) {{
                var matchesGroup = activeGroup === 'All' || issue.group === activeGroup;
                var matchesQuery = !query ||
                    issue.text.toLowerCase().indexOf(query) !== -1 ||
                    (issue.comment || '').toLowerCase().indexOf(query) !== -1;
                return matchesGroup && matchesQuery;
            }});

            statsLine.textContent = filtered.length + ' of ' + issues.length + ' documented issues';

            if (filtered.length === 0) {{
                grid.innerHTML = '<div class="empty-message">No documented issues match your search.</div>';
                return;
            }}

            grid.innerHTML = filtered.map(function (issue) {{
                var commentHtml = isUrl(issue.comment)
                    ? '<a class="comment-link" href="' + escapeHtml(issue.comment) + '" target="_blank" rel="noopener noreferrer">View source &#8594;</a>'
                    : (issue.comment ? '<div class="comment-text">' + escapeHtml(issue.comment) + '</div>' : '');
                return (
                    '<div class="omada-card ' + issue.variant + '">' +
                        '<h4>' + escapeHtml(issue.group || 'Uncategorized') + '</h4>' +
                        '<div class="value" style="font-size:14px; font-weight:600; line-height:1.4;">' + escapeHtml(issue.text) + '</div>' +
                        commentHtml +
                    '</div>'
                );
            }}).join('');
        }}

        searchInput.addEventListener('input', render);
        buildGroupFilters();
        render();
    }});
    </script>
</body>
</html>
"""


def parse_issues(xml_path):
    """Parse SearchText entries from the AnalyseDoc XML into plain dicts."""
    tree = ET.parse(xml_path)
    root = tree.getroot()
    items = []
    for el in root.findall("SearchText"):
        color = el.get("color", "")
        items.append({
            "text": (el.text or "").strip(),
            "color": color,
            "variant": COLOR_TO_VARIANT.get(color, "info"),
            "comment": el.get("comment", ""),
            "group": el.get("group", ""),
        })
    return items


def build_html(items):
    """Render the page template with the parsed issues embedded as JSON."""
    groups = sorted(set(i["group"] for i in items if i["group"]))
    return PAGE_TEMPLATE.format(
        generated=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        count=len(items),
        issues_json=json.dumps(items, ensure_ascii=False, indent=2),
        groups_json=json.dumps(groups, ensure_ascii=False),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--xml", type=Path, default=DEFAULT_XML_PATH,
                         help="Source AnalyseDoc XML (default: docs/Documented_Issues_v1.xml)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_PATH,
                         help="Output HTML path (default: docs/documented-issues.html)")
    args = parser.parse_args()

    items = parse_issues(args.xml)
    html = build_html(items)
    args.out.write_text(html, encoding="utf-8")
    groups = sorted(set(i["group"] for i in items if i["group"]))
    print("Wrote {} with {} issues across groups: {}".format(args.out, len(items), groups))


if __name__ == "__main__":
    main()
