# -*- coding: utf-8 -*-
"""Unified styled output helpers for pyRevit tools.

Injects a lightweight CSS header once per session and provides convenience
functions for consistent status banners, phase lines, tables, and emphasis.

Usage:
    from pyrevit import script
    from ui.output_style import ensure_css, banner, status, table

    output = script.get_output()
    ensure_css(output)               # inject style block (safe to call repeatedly)
    banner(output, 'Preflight Complete', kind='success')
    status(output, 'Worksharing', 'Enabled', kind='done')

The styling uses dark theme colors aligned with WindowBackground / Accent brushes.
Falls back gracefully if HTML is not interpreted; Markdown still readable.
"""

import os
from pyrevit import script
from pyrevit import output as pyrevit_output

# Core palette (kept simple; could read from XAML in future)
COLORS = {
    'bg': '#0f0f12',
    'fg': '#F2F2F2',
    'accent': "#F0ABFF",      # lilac
    'pending': '#88979E',      # neutral
    'active': '#AEEBFF',       # teal/cyan
    'done': "#6A4FB2",        # purple
    'fail': '#FF4BBF',         # danger magenta
    'dim': '#9AA7AE',
}

_INJECTED = False

CSS_BLOCK = """
<style id='vega-output-style'>
  .vega-out { font-family: Segoe UI, Arial, sans-serif; font-size:12px; line-height:1.4; color:%(fg)s; }
  .vega-out h3 { margin:12px 0 6px; font-size:14px; font-weight:600; color:%(accent)s; }
  .vega-banner { padding:10px 14px; border-radius:6px; margin:16px 0; font-weight:600; }
    .vega-banner.success { background:%(done)s22; border:1px solid %(done)s; color:%(done)s; }
    .vega-banner.fail { background:%(fail)s22; border:1px solid %(fail)s; color:%(fail)s; }
    .vega-banner.info { background:%(active)s22; border:1px solid %(active)s; color:%(active)s; }
    .vega-status-line { display:flex; align-items:center; gap:8px; padding:4px 8px; border-left:4px solid %(pending)s; background:#111; margin:2px 0; }
  .vega-status-line.pending { border-color:%(pending)s; }
  .vega-status-line.active { border-color:%(active)s; }
  .vega-status-line.done { border-color:%(done)s; }
  .vega-status-line.fail { border-color:%(fail)s; }
  .vega-status-label { min-width:120px; font-weight:600; }
  .vega-table { border-collapse:collapse; margin:10px 0; }
  .vega-table th { text-align:left; padding:4px 8px; background:#111; color:%(accent)s; font-weight:600; border-bottom:1px solid #222; }
  .vega-table td { padding:4px 8px; border-bottom:1px solid #222; }
  .vega-badge { display:inline-block; padding:2px 6px; border-radius:4px; font-size:11px; font-weight:600; }
    .vega-badge.pending { background:%(pending)s; color:#000; }
    .vega-badge.active { background:%(active)s; color:#000; }
    .vega-badge.done { background:%(done)s; color:#000; }
    .vega-badge.fail { background:%(fail)s; color:#000; }
</style>
""" % COLORS


def ensure_css(output=None):
    """Ensure external stylesheet is applied; avoid inline CSS injection.

    Safe to call repeatedly.
    """
    global _INJECTED
    if _INJECTED:
        return
    try:
        # Prefer global external stylesheet for exported HTML
        applied = apply_vega_output_theme()
        # Mark injected to avoid redundant work
        _INJECTED = True if applied else True
    except Exception:
        _INJECTED = True


def banner(output, text, kind='info'):
    ensure_css(output)
    kind = kind if kind in ('success','fail','info') else 'info'
    html = "<div class='vega-out vega-banner %s'>%s</div>" % (kind, _escape(text))
    try:
        output.print_html(html)
    except Exception:
        output.print_md('**[%s]** %s' % (kind.upper(), text))


def status(output, label, value, kind='pending'):
    """Render a status line with colored border."""
    ensure_css(output)
    kind = kind if kind in ('pending','active','done','fail') else 'pending'
    html = (
        "<div class='vega-out vega-status-line %s'><span class='vega-status-label'>%s</span>" % (kind, _escape(label)) +
        "<span>%s</span><span class='vega-badge %s'>%s</span></div>" % (_escape(value), kind, kind.upper())
    )
    try:
        output.print_html(html)
    except Exception:
        output.print_md('*%s:* %s (%s)' % (label, value, kind.upper()))


def table(output, headers, rows):
    """Render a simple table.
    headers: list[str]; rows: iterable[list[str]]
    Fallback to markdown if HTML not available.
    """
    ensure_css(output)
    try:
        thead = ''.join('<th>%s</th>' % _escape(h) for h in headers)
        tbody = ''.join('<tr>%s</tr>' % ''.join('<td>%s</td>' % _escape(c) for c in r) for r in rows)
        html = "<table class='vega-out vega-table'><thead><tr>%s</tr></thead><tbody>%s</tbody></table>" % (thead, tbody)
        output.print_html(html)
    except Exception:
        # Markdown fallback
        md = '| ' + ' | '.join(headers) + ' |\n'
        md += '| ' + ' | '.join(['---'] * len(headers)) + ' |\n'
        for r in rows:
            md += '| ' + ' | '.join(r) + ' |\n'
        output.print_md(md)


def raw_html(output, html):
    ensure_css(output)
    try:
        output.print_html("<div class='vega-out'>%s</div>" % html)
    except Exception:
        output.print_md(html)


def _escape(text):
    try:
        return (text or '').replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')
    except Exception:
        return ''


def phase_block(output, title, lines, kind='active'):
    """Multi-line phase block with heading."""
    ensure_css(output)
    kind = kind if kind in ('pending','active','done','fail') else 'active'
    try:
        inner = ''.join('<div>%s</div>' % _escape(l) for l in lines)
        output.print_html('<div class="vega-out"><h3>%s</h3>%s</div>' % (_escape(title), inner))
    except Exception:
        output.print_md('### %s\n%s' % (title, '\n'.join(lines)))


def divider(output):
    ensure_css(output)
    try:
        output.print_html('<hr style="border:0;border-top:1px solid #222;margin:16px 0;"/>')
    except Exception:
        output.print_md('---')


def apply_vega_output_theme():
    """Set the Vega dark theme as the global pyRevit output stylesheet."""
    try:
        # Get the path to our custom stylesheet
        this_dir = os.path.dirname(__file__)
        stylesheet_path = os.path.join(this_dir, 'vega-outputstyles.css')
        
        if os.path.exists(stylesheet_path):
            pyrevit_output.set_stylesheet(stylesheet_path)
            return True
    except Exception:
        pass
    return False


# Auto-apply theme on import (safe - won't break if pyRevit not available)
try:
    apply_vega_output_theme()
except Exception:
    pass  # Gracefully ignore if pyRevit environment not available


__all__ = ['ensure_css','banner','status','table','raw_html','phase_block','divider','apply_vega_output_theme']
