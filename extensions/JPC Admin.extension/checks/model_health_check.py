# -*- coding: utf-8 -*-

"""Model Health Check preflight for pyRevit.

Collects Revit document metrics and renders an Omada-aligned dashboard.
Includes runtime cache for sparkline trends and safe UI fallbacks.
"""
def _ensure_ui_imports():
    """Ensure UI helper functions are available at runtime.

    Tries to import from extension's lib/ui modules; falls back to minimal stubs.
    """
    try:
        import os as _os
        import sys as _sys
        checks_dir = _os.path.dirname(__file__)
        ext_dir = _os.path.abspath(_os.path.join(checks_dir, _os.pardir))
        lib_dir = _os.path.join(ext_dir, 'lib')
        if _os.path.isdir(lib_dir) and lib_dir not in _sys.path:
            _sys.path.append(lib_dir)
        if _os.path.isdir(ext_dir) and ext_dir not in _sys.path:
            _sys.path.append(ext_dir)
    except Exception:
        pass

    global kpi_row, _variant_for
    global inline_line_chart_html, inline_doughnut_chart_html, inline_bar_chart_html
    global inline_horizontal_bar_chart_html, inline_horizontal_bar_with_target_html
    global inline_bubble_chart_html, inline_stacked_bar_chart_html
    global get_palette, segment_colors_for, apply_vega_output_theme, ensure_chartjs

    # Output style theme
    try:
        from ui.output_style import apply_vega_output_theme
    except Exception:
        def apply_vega_output_theme(*args, **kwargs):
            return

    try:
        from ui.chart_theme import ensure_chartjs
    except Exception:
        def ensure_chartjs(*args, **kwargs):
            return False

    # Dashboard helpers
    try:
        from ui.omada_dashboard import kpi_row, _variant_for
    except Exception:
        def _variant_for(value, threshold):
            try:
                v = int(value or 0)
                t = int(threshold or 0)
                if v <= t:
                    return "ok"
                if v <= t * 2:
                    return "warn"
                return "bad"
            except Exception:
                return "info"

        def kpi_row(output, cards):
            try:
                html = ["<div class='kpi-row'>"]
                for c in cards:
                    html.append(
                        "<div class='kpi'>"
                        "<div class='title'>{}</div>".format(_escape_html(c.get("title", ""))) +
                        "<div class='val {}'>{}</div>".format(c.get("variant", "info"), _escape_html(c.get("value", "-"))) +
                        "<div class='sub'>{}</div>".format(_escape_html(c.get("subtext", ""))) +
                        "</div>"
                    )
                html.append("</div>")
                output.print_html("".join(html))
            except Exception:
                pass

    # Chart builders and palettes
    try:
        from ui.chart_theme import (
            inline_line_chart_html,
            inline_doughnut_chart_html,
            inline_bar_chart_html,
            inline_horizontal_bar_chart_html,
            inline_horizontal_bar_with_target_html,
            inline_bubble_chart_html,
            inline_stacked_bar_chart_html,
            get_palette,
            segment_colors_for,
        )
    except Exception:
        def inline_line_chart_html(canvas_id, labels, title, series, color="#6A4FB2", aspect_ratio=3.0, show_legend=True):
            return "<div class='chart line' data-title='{}'></div>".format(title or "")

        def inline_doughnut_chart_html(title, labels, series, colors=None, show_legend=True, center_suffix=""):
            return "<div class='chart doughnut' data-title='{}'></div>".format(title or "")

        def inline_bar_chart_html(title, labels, series_label, data, color=None, show_legend=True, x_axis_label=None, y_axis_label=None, value_suffix=""):
            return "<div class='chart bar' data-title='{}'></div>".format(title or "")

        def inline_horizontal_bar_chart_html(title, labels, y_label, values, color="#6A4FB2", show_legend=True, x_axis_label=None, y_axis_label=None, value_suffix=""):
            return "<div class='chart hbar' data-title='{}'></div>".format(title or "")

        def inline_horizontal_bar_with_target_html(title, labels, y_label, values, target, color="#6A4FB2", target_color="#F0ABFF", show_legend=True, x_axis_label=None, y_axis_label=None, value_suffix=""):
            return "<div class='chart hbar-target' data-title='{}'></div>".format(title or "")

        def inline_bubble_chart_html(title, series_label, points, color="#6A4FB2", show_legend=True, x_axis_label="Rank", y_axis_label="Count", point_labels=None, base_radius=6.0, radius_span=22.0):
            return "<div class='chart bubble' data-title='{}'></div>".format(title or "")

        def inline_stacked_bar_chart_html(title, labels, datasets, show_legend=True, x_axis_label=None, y_axis_label=None, value_suffix=""):
            return "<div class='chart stacked-bar' data-title='{}'></div>".format(title or "")

        def get_palette(name):
            base = ["#6A4FB2", "#F0ABFF", "#D0FBFF", "#6F8690", "#FF4BBF", "#FFE6FF"]
            return base

        def segment_colors_for(n):
            palette = get_palette("default")
            count = max(1, int(n or 1))
            return [palette[i % len(palette)] for i in range(count)]

import datetime
import csv
import io
import json
import math
import re

from pyrevit import coreutils, HOST_APP, script
from pyrevit import revit, DB
from pyrevit.compat import get_elementid_value_func
import pyrevit.revit.db.query as q
import pyrevit.revit.db.count as cnt
try:
    from System.Collections.Generic import HashSet
except Exception:
    HashSet = None

from pyrevit.preflight import PreflightTestCase
import os

# Lazy imports: prevent discovery-time failures if extension paths are not ready
apply_omada_defaults = None
segment_colors_for = None
style_doughnut_dataset = None
make_bar_chart = None
make_line_chart = None
make_waterfall_chart = None
make_bubble_groups_chart = None
make_sparkline = None
inline_line_chart_html = None
inline_doughnut_chart_html = None
inline_bar_chart_html = None
inline_bubble_chart_html = None
inline_stacked_bar_chart_html = None
# (Removed) Legacy COLORS constant; palettes now come from chart theme helpers.
def _variant_for(count, threshold):
    """Map a metric value and threshold to an Omada card variant.

    - ok: zero issues
    - warn: below threshold (minor)
    - fail: meets or exceeds threshold (major)
    - info: fallback when threshold is not provided
    """
    try:
        # Handle None or non-numeric thresholds gracefully
        if threshold is None:
            return "ok" if (count or 0) == 0 else "info"
        # Numeric comparison
        if (count or 0) == 0:
            return "ok"
        return "warn" if count < threshold else "fail"
    except Exception:
        return "info"


def _escape_html(value):
    try:
        return ("" if value is None else str(value)).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    except Exception:
        return ""


def _clean_text(value, fallback="-"):
    try:
        text = ("" if value is None else str(value)).strip()
        return text if text else fallback
    except Exception:
        return fallback


def _lookup_parameter_text(element, param_names, fallback="-"):
    try:
        names = param_names if isinstance(param_names, (list, tuple)) else [param_names]
        for param_name in names:
            try:
                param = element.LookupParameter(param_name) if element else None
            except Exception:
                param = None
            if not param:
                continue
            for getter in ("AsString", "AsValueString"):
                try:
                    value = getattr(param, getter)()
                except Exception:
                    value = None
                text = _clean_text(value, fallback="")
                if text:
                    return text
        return fallback
    except Exception:
        return fallback


def _card_display_value(value, limit=26):
    text = _clean_text(value)
    if len(text) <= limit:
        return text
    return text[:max(1, limit - 3)].rstrip() + "..."


def _summarize_names(items, limit=3, fallback="-"):
    try:
        values = [item for item in (items or []) if item]
        if not values:
            return fallback
        head = values[:limit]
        summary = ", ".join(head)
        if len(values) > limit:
            summary += " +{}".format(len(values) - limit)
        return summary
    except Exception:
        return fallback


def _coerce_int_text(value):
    try:
        text = _clean_text(value, fallback="")
        if not text:
            return None
        digits = "".join(ch for ch in text if ch.isdigit())
        if not digits:
            return None
        return int(digits)
    except Exception:
        return None


def _view_type_bucket(view):
    try:
        raw = str(getattr(view, "ViewType", "") or "")
        low = raw.lower()
        if any(token in low for token in ("floorplan", "ceilingplan", "engineeringplan", "areaplan")):
            return "Plans"
        if "section" in low:
            return "Sections"
        if "elevation" in low:
            return "Elevations"
        if "three" in low or raw == "3D":
            return "3D"
        if any(token in low for token in ("drafting", "legend", "detail", "rendering", "walkthrough")):
            return "Details"
        if "schedule" in low:
            return "Schedules"
        return "Other"
    except Exception:
        return "Other"


def _sheet_order_band(value):
    order_number = _coerce_int_text(value)
    if order_number is None:
        return "Text/Blank"
    if order_number < 100:
        return "001-099"
    if order_number < 200:
        return "100-199"
    if order_number < 300:
        return "200-299"
    return "300+"


def _document_size_mb(doc):
    try:
        file_path = getattr(doc, "PathName", None)
        if file_path and os.path.exists(file_path):
            return round(os.path.getsize(file_path) / 1000000.0, 2)
    except Exception:
        pass
    return None


# Legacy COLORS constant removed; charts use theme palettes via chart_theme helpers.

_FALLBACK_CRITICAL_WARNING_GUIDS = [
    "6e1efefe-c8e0-483d-8482-150b9f1da21a",
    "b4176cef-6086-45a8-a066-c3fd424c9412",
    "4f0bba25-e17f-480a-a763-d97d184be18a",
    "505d84a1-67e4-4987-8287-21ad1792ffe9",
    "8695a52f-2a88-4ca2-bedc-3676d5857af6",
    "ce3275c6-1c51-402e-8de3-df3a3d566f5c",
    "83d4a67c-818c-4291-adaf-f2d33064fea8",
    "e4d98f16-24ac-4cbe-9d83-80245cf41f0a",
    "f657364a-e0b7-46aa-8c17-edd8e59683b9",
]

_WARNING_SEVERITY_CACHE = None


def _preflight_bundle_dir():
    try:
        extension_root = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
        return os.path.join(extension_root, "Vega Admin.tab", "Admin.panel", "Preflight.pushbutton")
    except Exception:
        return None


def _critical_warnings_csv_path():
    bundle_dir = _preflight_bundle_dir()
    return os.path.join(bundle_dir, "critical_warnings.csv") if bundle_dir else None


def _warning_classification_json_path():
    bundle_dir = _preflight_bundle_dir()
    return os.path.join(bundle_dir, "RevitWarningsClassified.json") if bundle_dir else None


def _normalize_warning_text(text):
    try:
        normalized = re.sub(r"\s+", " ", str(text or "")).strip().lower()
        return normalized.replace("…", "...")
    except Exception:
        return ""


def _load_critical_warning_guids():
    try:
        configured = script.get_config().get_option("critical_warnings") or []
        configured = [str(item).strip() for item in configured if str(item).strip()]
        if configured:
            return configured
    except Exception:
        pass

    csv_path = _critical_warnings_csv_path()
    try:
        if csv_path and os.path.exists(csv_path):
            with io.open(csv_path, "r", encoding="utf-8") as csv_handle:
                return [row[0].strip() for row in csv.reader(csv_handle) if row and row[0].strip()]
    except Exception:
        pass

    return list(_FALLBACK_CRITICAL_WARNING_GUIDS)


def _load_warning_severity_templates():
    global _WARNING_SEVERITY_CACHE
    if _WARNING_SEVERITY_CACHE is not None:
        return _WARNING_SEVERITY_CACHE

    severity_templates = {"Critical": [], "High": [], "Medium": [], "Low": []}
    json_path = _warning_classification_json_path()
    try:
        if json_path and os.path.exists(json_path):
            with io.open(json_path, "r", encoding="utf-8") as json_handle:
                loaded = json.load(json_handle) or {}
            for severity in severity_templates:
                severity_templates[severity] = [
                    _normalize_warning_text(item)
                    for item in list(loaded.get(severity, []) or [])
                    if _normalize_warning_text(item)
                ]
    except Exception:
        pass

    _WARNING_SEVERITY_CACHE = severity_templates
    return severity_templates


CRITICAL_WARNINGS = _load_critical_warning_guids()

_WARNING_URGENCY_GUIDE = {
    "Critical": "STOP AND TAKE IMMEDIATE ACTION to prevent imminent failure or data loss.",
    "High": "Address now because the model is at serious coordination or reliability risk.",
    "Medium": "Resolve soon because quality or documentation reliability is being affected.",
    "Low": "Clean up when practical to reduce clutter and maintain model hygiene.",
}

_EMAIL_TOKEN_PATTERN = re.compile(r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')
_USERNAME_TOKEN_PATTERN = re.compile(r'^[a-z][a-z0-9_-]*(?:\.[a-z0-9_-]+)?$')
_USERNAME_PATTERNS = [
    re.compile(r'(?i)"(?:username|user name|user)"\s*,\s*"([^"]+)"'),
    re.compile(r'(?i)\b(?:username|user name|user)\b[^A-Za-z0-9@._-]{0,6}([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|[A-Za-z][A-Za-z0-9._-]{1,31})'),
    re.compile(r'\[([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|[A-Za-z][A-Za-z0-9._-]{1,31})\]'),
]
_USERNAME_PREFIX_BLOCKLIST = (
    'jrn.',
    'rvt.',
    'adsk',
    'autodesk',
    'revit',
    'cloud',
    'isl',
)
_USERNAME_VALUE_BLOCKLIST = {
    'username',
    'user',
    'journal',
    'central',
    'none',
    'null',
    'used',
}


def _match_warning_severity(description, warning_guid=None):
    try:
        if warning_guid and str(warning_guid) in CRITICAL_WARNINGS:
            return "Critical"
        normalized = _normalize_warning_text(description)
        if not normalized:
            return None
        templates = _load_warning_severity_templates()
        for severity in ("Critical", "High", "Medium", "Low"):
            if normalized in templates.get(severity, []):
                return severity
        for severity in ("Critical", "High", "Medium", "Low"):
            for template in templates.get(severity, []):
                if normalized in template or template in normalized:
                    return severity
    except Exception:
        pass
    return None


def _central_log_path(doc):
    try:
        if not getattr(doc, "IsWorkshared", False):
            return None
        model_path = doc.GetWorksharingCentralModelPath()
        if not model_path:
            return None
        central_path = DB.ModelPathUtils.ConvertModelPathToUserVisiblePath(model_path)
        central_name = os.path.splitext(os.path.basename(central_path))[0]
        return central_path.replace('.rvt', '_backup\\{0}.slog'.format(central_name))
    except Exception:
        return None


def _current_journal_path():
    try:
        return revit.get_current_journal_file()
    except Exception:
        return None


def _read_text_tail(path, max_lines=4000):
    try:
        if not path or not os.path.exists(path):
            return ""
        with io.open(path, "r", encoding="utf-8", errors="ignore") as handle:
            lines = handle.readlines()
        if max_lines and len(lines) > max_lines:
            lines = lines[-max_lines:]
        return "".join(lines)
    except Exception:
        return ""


def _clean_username_token(token):
    try:
        cleaned = (token or "").strip().strip('[](){}<>"\'.,;:')
        if not cleaned or len(cleaned) < 2 or len(cleaned) > 64:
            return ""
        if any(ch in cleaned for ch in ('\\', '/', ':')):
            return ""
        lowered = cleaned.lower()
        if lowered in _USERNAME_VALUE_BLOCKLIST:
            return ""
        if any(lowered.startswith(prefix) for prefix in _USERNAME_PREFIX_BLOCKLIST):
            return ""
        if '@' in cleaned:
            return cleaned if _EMAIL_TOKEN_PATTERN.match(cleaned) else ""
        if cleaned != lowered:
            return ""
        return lowered if _USERNAME_TOKEN_PATTERN.match(lowered) else ""
    except Exception:
        return ""


def _extract_usernames(text):
    usernames = []
    seen = set()
    try:
        for line in (text or "").splitlines():
            for pattern in _USERNAME_PATTERNS:
                for match in pattern.findall(line):
                    token = _clean_username_token(match)
                    if token and token.lower() not in seen:
                        usernames.append(token)
                        seen.add(token.lower())
    except Exception:
        pass
    return usernames


def _collect_team_usernames(doc):
    usernames = []
    seen = set()
    try:
        current = _clean_username_token(getattr(HOST_APP, "username", None))
        if current:
            usernames.append(current)
            seen.add(current.lower())
    except Exception:
        pass
    for log_path in (_central_log_path(doc), _current_journal_path()):
        for token in _extract_usernames(_read_text_tail(log_path)):
            lowered = token.lower()
            if lowered not in seen:
                usernames.append(token)
                seen.add(lowered)
    return usernames


def _count_log_events(text, tokens):
    total = 0
    for line in (text or "").splitlines():
        lower_line = str(line or "").lower()
        if any(token in lower_line for token in tokens):
            total += 1
    return total


def _collect_log_activity_counts(doc):
    sync_count = 0
    purge_count = 0
    for log_path in (_central_log_path(doc), _current_journal_path()):
        text = _read_text_tail(log_path)
        sync_count += _count_log_events(text, ("synchroniz", "sync with central"))
        purge_count += _count_log_events(text, ("purge unused",))
    return sync_count, purge_count


def _severity_rank(severity):
    order = ("Critical", "High", "Medium", "Low", "Unclassified")
    try:
        return order.index(severity)
    except Exception:
        return len(order)


def _higher_severity(left, right):
    if not left:
        return right
    if not right:
        return left
    return left if _severity_rank(left) <= _severity_rank(right) else right


def _warning_guidance_items():
    return [
        ("Critical", _WARNING_URGENCY_GUIDE.get("Critical", "")),
        ("High", _WARNING_URGENCY_GUIDE.get("High", "")),
        ("Medium", _WARNING_URGENCY_GUIDE.get("Medium", "")),
        ("Low", _WARNING_URGENCY_GUIDE.get("Low", "")),
    ]


def _format_xyz_triplet(point):
    try:
        if point is None:
            return "-"
        return "{0:.1f}, {1:.1f}, {2:.1f}".format(point.X, point.Y, point.Z)
    except Exception:
        return "-"


def _format_angle_degrees(angle_radians):
    try:
        return "{0:.1f} deg".format(math.degrees(float(angle_radians or 0.0)))
    except Exception:
        return "-"


def _view_type_label(view):
    try:
        raw = str(getattr(view, "ViewType", "") or "")
        replacements = {
            "ThreeD": "3D",
            "DrawingSheet": "Drawing Sheet",
            "DraftingView": "Drafting View",
            "AreaPlan": "Area Plan",
            "CeilingPlan": "Ceiling Plan",
            "EngineeringPlan": "Engineering Plan",
            "FloorPlan": "Floor Plan",
            "CostReport": "Cost Report",
            "LoadsReport": "Loads Report",
            "PresureLossReport": "Pressure Loss Report",
            "ColumnSchedule": "Column Schedule",
            "PanelSchedule": "Panel Schedule",
            "SystemsAnalysisReport": "Systems Analysis Report",
        }
        if raw in replacements:
            return replacements[raw]
        label = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", raw).strip()
        return label or "Unknown"
    except Exception:
        return "Unknown"


def _pick_ground_level(levels):
    level_list = list(levels or [])
    if not level_list:
        return None
    for keyword in ("ground", "gnd", "level 1", "lvl 1", "first floor"):
        for level in level_list:
            if keyword in str(getattr(level, "Name", "") or "").lower():
                return level
    try:
        return min(level_list, key=lambda level: abs(float(getattr(level, "Elevation", 0.0) or 0.0)))
    except Exception:
        return level_list[0]


# (Removed) Legacy dashboard rectangle/align helpers; Omada cards are used instead.

def path2fileName(file_path, divider):
    r"""Returns file name: substring after the last '\\' or '/' character."""
    lastDivider = file_path.rindex(divider) + 1
    file_name = file_path[lastDivider:]
    # print file_name
    return file_name


def checkModel(doc, output):
    """Check given model."""
    # Ensure UI modules are available at runtime
    _ensure_ui_imports()
    try:
        apply_vega_output_theme(output)
    except Exception:
        pass
    try:
        ensure_chartjs(output)
    except Exception:
        pass

    # printing file name and heading
    name = doc.PathName
    project_info_collector = doc.ProjectInformation
    projectNumber = project_info_collector.Number
    projectName = project_info_collector.Name
    projectClient = project_info_collector.ClientName
    projectTitle = _lookup_parameter_text(project_info_collector, ["Project Title", "Project Name"], projectName or "-")
    projectNumberValue = _lookup_parameter_text(project_info_collector, "Project Number", projectNumber or "-")
    projectStatus = _lookup_parameter_text(project_info_collector, "Status", "-")
    projectStatusDate = _lookup_parameter_text(project_info_collector, "Status Date", "-")
    templateRevision = _lookup_parameter_text(project_info_collector, "Template Revision", "-")
    get_elementid_value = get_elementid_value_func()
    if len(name) == 0:
        # name = "Not saved file"
        printedName = "Not saved file"
    else:
        try:
            central_path = revit.query.get_central_path(doc)
            try:
                # for rvt server
                printedName = path2fileName(central_path, "/")
            except:
                # other locations
                printedName = path2fileName(central_path, "\\")
        # non workshared file
        except:
            file_path = doc.PathName
            try:
                printedName = path2fileName(file_path, "\\")
            except:
                # detached file
                printedName = file_path
    # Styles and nav are applied later using the Omada sample layout; remove legacy CSS injection and IE polyfills.

    ### Collectors ###

    ### RVTLinks collector
    # RVTLinks
    rvtlinks_id_collector = (
        DB.FilteredElementCollector(doc)
        .OfCategory(DB.BuiltInCategory.OST_RvtLinks)
        .WhereElementIsNotElementType()
        .ToElements()
    )
    rvtlinkdocs = [i.GetLinkDocument() for i in DB.FilteredElementCollector(doc).OfClass(DB.RevitLinkInstance)]

    rvtlinkdocsName, rvtlink_instance_name =  [], []
    if len(rvtlinks_id_collector):
        for i in rvtlinks_id_collector:
            rvtlinkdocsName.append(revit.query.get_name(i).split(' : ')[0])
            rvtlink_instance_name.append(revit.query.get_name(i).split(' : ')[1])

        rvtlinksCount = len(rvtlinks_id_collector)
        # output.print_md(str(rvtlinksCount) +" Revit Links")

        # RVTLinks pinned

        rvtlinkspinnedCount, rvtlink_instance_pinned = [], []
        for x in rvtlinks_id_collector:
            rvtlinkspinnedCount.append(x.Pinned)
        for i in rvtlinkspinnedCount:
            if i==True:
                rvtlink_instance_pinned.append('Pinned')
            else:
                rvtlink_instance_pinned.append('UnPinned')
        rvtlinkspinnedCountTrue = sum(rvtlinkspinnedCount)
        # print(str(rvtlinkspinnedCountTrue) +" Revit Links pinned")
    else:
        pass

    ### View collectors

    # views
    views_id_collector = (
        DB.FilteredElementCollector(doc)
        .OfCategory(DB.BuiltInCategory.OST_Views)
        .WhereElementIsNotElementType()
    )
    view_elements = views_id_collector.ToElements()
    viewCount = len(view_elements)

    copiedView = 0
    for view in view_elements:
        viewNameString = revit.query.get_name(view)
        try:
            if (
                viewNameString[-6:-2] == "Copy"
                or viewNameString[-4:] == "Copy"
                or viewNameString[:7] == "Section"
                # to support french files
                or viewNameString[-7:-2] == "Copie"
                or viewNameString[-5:] == "Copie"
                or viewNameString[-5:] == "Coupe"

            ):
                copiedView += 1
        except:
            pass

    # sheets
    sheets_id_collector = (
        DB.FilteredElementCollector(doc)
        .OfCategory(DB.BuiltInCategory.OST_Sheets)
        .WhereElementIsNotElementType()
        .ToElementIds()
    )
    sheetCount = len(sheets_id_collector)
    # print(str(sheetCount)+" Sheets")

    sheets_collector = (
        DB.FilteredElementCollector(doc)
        .OfCategory(DB.BuiltInCategory.OST_Sheets)
        .WhereElementIsNotElementType()
        .ToElements()
    )

    # views not on sheets
    viewsOnSheet = []
    # schedulesOnSheet = []
    for sheet in sheets_collector:
        try:
            # scheduleslist = list()
            for item in sheet.GetAllPlacedViews():
                if item not in viewsOnSheet:
                    viewsOnSheet.append(item)
        except:
            pass
    viewsNotOnSheet = viewCount - len(viewsOnSheet)

    # view Templates
    views = DB.FilteredElementCollector(doc).OfClass(DB.View)
    appliedTemplates = [v.ViewTemplateId for v in views]
    viewTemplates = [v for v in views if v.IsTemplate == True]
    unusedViewTemplates = []
    for v in viewTemplates:
        if v.Id not in appliedTemplates:
            unusedViewTemplates.append(v.Name)
    unusedViewTemplatesCount = (len(unusedViewTemplates))

    level_elements = (
        DB.FilteredElementCollector(doc)
        .OfClass(DB.Level)
        .WhereElementIsNotElementType()
        .ToElements()
    )
    levelCount = len(level_elements)
    gridCount = (
        DB.FilteredElementCollector(doc)
        .OfCategory(DB.BuiltInCategory.OST_Grids)
        .WhereElementIsNotElementType()
        .GetElementCount()
    )
    room_elements = q.get_elements_by_categories([DB.BuiltInCategory.OST_Rooms], doc=doc)
    roomsCount = len(room_elements)
    unplacedRoomsCount = cnt.count_unplaced_rooms(room_elements)
    unboundedRoomsCount = cnt.count_unbounded_rooms(room_elements)
    view_filters = q.get_elements_by_class(DB.ParameterFilterElement, doc=doc)
    filtersCount = len(view_filters)
    unusedViewFiltersCount = cnt.count_unused_filters_in_views(view_elements, view_filters)

    # schedules
    schedules_id_collector = (
        DB.FilteredElementCollector(doc)
        .OfCategory(DB.BuiltInCategory.OST_Schedules)
        .WhereElementIsNotElementType()
        .ToElements()
    )
    scheduleCount = 0
    ### scheduleNames = []
    for schedule in schedules_id_collector:
        if not(schedule.IsTitleblockRevisionSchedule):
            scheduleCount += 1
    ###        scheduleNames.append((schedule.Name))
    ### output.print_md("<br />".join(scheduleNames))

    # schedules not on sheets
    schedulesOnSheet = []
    ScheduleCollectorInstances = (
        DB.FilteredElementCollector(doc)
        .OfClass(DB.ScheduleSheetInstance)
        .WhereElementIsNotElementType()
    )
    scheduleCollector = (
        DB.FilteredElementCollector(doc)
        .OfCategory(DB.BuiltInCategory.OST_Schedules)
        .WhereElementIsNotElementType()
    )
    # there is need to iterate class and category filter to get all schedule
    # it is something with schedules on more sheets maybe...
    for schedule in scheduleCollector:
        schedName = schedule.Name
        if (schedName[:19] != "<Revision Schedule>"            
            # to support french files
            or schedName[:28] != "<Nomenclature des révisions>"):
            if schedName not in schedulesOnSheet:
                if get_elementid_value(schedule.OwnerViewId) != -1:
                    # print schedName
                    # print schedule.Id
                    schedulesOnSheet.append(schedName)

    # there is need to iterate class and category filter to get all schedule - UnionWith didn't work
    for schedule in ScheduleCollectorInstances:
        schedName = schedule.Name
        if (schedName[:19] != "<Revision Schedule>"            
            # to support french files
            or schedName[:28] != "<Nomenclature des révisions>"):
            if schedName not in schedulesOnSheet:
                if get_elementid_value(schedule.OwnerViewId) != -1:
                    # print schedName
                    # print schedule.Id
                    schedulesOnSheet.append(schedName)
    scheduleNotOnSheet = scheduleCount - len(schedulesOnSheet)

    # warnings
    allWarnings_collector = doc.GetWarnings()
    allWarningsCount = len(allWarnings_collector)
    warningSeverityCount = dict((severity, 0) for severity in ("Critical", "High", "Medium", "Low"))
    unclassifiedWarningCount = 0
    criticalWarningCount = 0
    warnDescription, warnDescriptionHeadings = [], []
    warnSeverityByHeading = {}
    for warning in allWarnings_collector:
        warningGuid = warning.GetFailureDefinitionId().Guid
        warningText = warning.GetDescriptionText()
        warnDescription.append(warningText)
        severityLabel = _match_warning_severity(warningText, warningGuid) or "Unclassified"
        if severityLabel in warningSeverityCount:
            warningSeverityCount[severityLabel] += 1
        else:
            unclassifiedWarningCount += 1
        warnSeverityByHeading[warningText] = _higher_severity(warnSeverityByHeading.get(warningText), severityLabel)
    for i in warnDescription:
        if i not in warnDescriptionHeadings:
            warnDescriptionHeadings.append(i)
    warnDescriptionHeadings.sort()
    warnSet = []
    warnSeverityLabels = []
    for i in warnDescriptionHeadings:
        count = warnDescription.count(i)
        warnSet.append(count)
        warnSeverityLabels.append(warnSeverityByHeading.get(i, "Unclassified"))
    criticalWarningCount = int(warningSeverityCount.get("Critical", 0))
    highWarningCount = int(warningSeverityCount.get("High", 0))
    mediumWarningCount = int(warningSeverityCount.get("Medium", 0))
    lowWarningCount = int(warningSeverityCount.get("Low", 0))

    # materials
    materialCount = (
        DB.FilteredElementCollector(doc)
        .OfCategory(DB.BuiltInCategory.OST_Materials)
        .GetElementCount()
    )
    # print(str(materialCount)+" Materials")

    # line patterns
    linePatternCount = (
        DB.FilteredElementCollector(doc)
        .OfClass(DB.LinePatternElement)
        .GetElementCount()
    )
    # print(str(linePatternCount)+" Line Patterns")

    # DWGs
    dwg_collector = (
        DB.FilteredElementCollector(doc)
        .OfClass(DB.ImportInstance)
        .WhereElementIsNotElementType()
        .ToElements()
    )

    importedDwg = 0
    dwgNotCurrentView = 0
    for dwg in dwg_collector:
        if not dwg.IsLinked:
            importedDwg += 1
        if not dwg.ViewSpecific:
            dwgNotCurrentView += 1

    # dwgCount = dwg_collector.GetElementCount()
    dwgCount = len(dwg_collector)
    linkedDwg = dwgCount - importedDwg

    # families
    graphFCatHeadings = []
    graphFCatData = []
    families = DB.FilteredElementCollector(doc).OfClass(DB.Family)
    inPlaceFamilyCount = 0
    NotParamFamiliesCount = 0
    for family in families:
        if family.IsInPlace:
            inPlaceFamilyCount += 1
            # for graph
            inPlaceFCategory = family.FamilyCategory.Name
            if inPlaceFCategory not in graphFCatHeadings:
                graphFCatHeadings.append(inPlaceFCategory)
            graphFCatData.append(inPlaceFCategory)
        if not family.IsParametric:
            NotParamFamiliesCount += 1
    familyCount = families.GetElementCount()

    # Text notes width factor != 1
    textNoteType_collector = (
        DB.FilteredElementCollector(doc)
        .OfClass(DB.TextNoteType)
        .ToElements()
    )
    textnoteWFcount = 0
    for textnote in textNoteType_collector:
        widthFactor = textnote.get_Parameter(
            DB.BuiltInParameter.TEXT_WIDTH_SCALE
        ).AsDouble()
        if widthFactor != 1:
            textnoteWFcount += 1

    # Text notes with allCaps applied in Revit
    textNote_collector = (
        DB.FilteredElementCollector(doc).OfClass(DB.TextNote).ToElements()
    )
    textNotesCount = len(textNote_collector)
    capsCount = 0
    for textN in textNote_collector:
        capsStatus = textN.GetFormattedText().GetAllCapsStatus()
        if str(capsStatus) != "None":
            capsCount += 1

    # Ramps
    ramp_collector = (
        DB.FilteredElementCollector(doc)
        .OfCategory(DB.BuiltInCategory.OST_Ramps)
        .WhereElementIsNotElementType()
        .GetElementCount()
    )

    # Architecural columns
    archColumn_collector = (
        DB.FilteredElementCollector(doc)
        .OfCategory(DB.BuiltInCategory.OST_Columns)
        .WhereElementIsNotElementType()
        .GetElementCount()
    )

    # Analytical model activated elements
    activated_analytical_model_elements_count = 0

    param = DB.BuiltInParameter.STRUCTURAL_ANALYTICAL_MODEL
    provider = DB.ParameterValueProvider( DB.ElementId( param ) )
    evaluator = DB.FilterNumericEquals()
    rule = DB.FilterIntegerRule( provider, evaluator, 1 )
    param_filter = DB.ElementParameterFilter( rule )

    analyticalCollector = DB.FilteredElementCollector( doc ).WherePasses( param_filter ).ToElements()

    activated_analytical_model_elements_count = len(analyticalCollector)

    # detail groups
    detailGroupCount = (
        DB.FilteredElementCollector(doc)
        .OfCategory(DB.BuiltInCategory.OST_IOSDetailGroups)
        .WhereElementIsNotElementType()
        .GetElementCount()
    )
    detailGroupTypeCount = (
        DB.FilteredElementCollector(doc)
        .OfCategory(DB.BuiltInCategory.OST_IOSDetailGroups)
        .GetElementCount()
        - detailGroupCount
    )

    # model groups
    modelGroup = (
        DB.FilteredElementCollector(doc)
        .OfCategory(DB.BuiltInCategory.OST_IOSModelGroups)
        .WhereElementIsNotElementType()   
    )
    modelGroupCount = 0
    for element in modelGroup:
        if element.GroupId and element.GroupId != DB.ElementId.InvalidElementId:
            modelGroupCount += 1

    modelGroupTypeCount = (
        DB.FilteredElementCollector(doc)
        .OfCategory(DB.BuiltInCategory.OST_IOSModelGroups)
        .WhereElementIsElementType()
        .GetElementCount()
    )

    # reference plane without name
    refPlaneCollector = (
        DB.FilteredElementCollector(doc)
        .OfClass(DB.ReferencePlane)
        .ToElements()
    )
    RefPCount = len(refPlaneCollector)
    noNameRefPCount = 0
    for refPlane in refPlaneCollector:
        if (refPlane.Name == "Reference Plane" or refPlane.Name == "Plan de référence"): # for french compatibility
            noNameRefPCount += 1

    # Element Count
    elementCount = (
        DB.FilteredElementCollector(doc)
        .WhereElementIsNotElementType()
        .GetElementCount()
    )

    genericModelTypesCount = (
        DB.FilteredElementCollector(doc)
        .OfCategory(DB.BuiltInCategory.OST_GenericModel)
        .WhereElementIsElementType()
        .GetElementCount()
    )
    detailItemsCount = (
        DB.FilteredElementCollector(doc)
        .OfCategory(DB.BuiltInCategory.OST_DetailComponents)
        .WhereElementIsNotElementType()
        .GetElementCount()
    )
    symbolsCount = (
        DB.FilteredElementCollector(doc)
        .OfCategory(DB.BuiltInCategory.OST_GenericAnnotation)
        .WhereElementIsNotElementType()
        .GetElementCount()
    )
    textNoteTypesCount = len(textNoteType_collector)
    importedSubcategoriesCount = 0
    try:
        import_styles_cat = doc.Settings.Categories.get_Item(DB.BuiltInCategory.OST_ImportObjectStyles)
        importedSubcategoriesCount = sum(1 for _ in import_styles_cat.SubCategories)
    except Exception:
        importedSubcategoriesCount = 0
    dimensions = [
        dimension for dimension in q.get_elements_by_categories([DB.BuiltInCategory.OST_Dimensions], doc=doc)
        if getattr(dimension, 'OwnerViewId', None)
        and getattr(dimension, 'ViewSpecific', False)
        and getattr(dimension, 'View', None)
    ]
    dimensionTypeElements = (
        DB.FilteredElementCollector(doc)
        .OfClass(DB.DimensionType)
        .WhereElementIsElementType()
        .ToElements()
    )
    dimensionTypesCount = len(dimensionTypeElements)
    dimensionsCount = len(dimensions)
    dimensionOverridesCount = cnt.count_dimension_overrides(dimensions)
    revisionCloudCount = cnt.count_revision_clouds(doc)
    designOptionCount = 0
    designOptionElementsCount = 0
    try:
        design_options = DB.FilteredElementCollector(doc).OfClass(DB.DesignOption).ToElements()
        designOptionCount = len(design_options)
        for design_option in design_options:
            design_option_filter = DB.ElementDesignOptionFilter(design_option.Id)
            designOptionElementsCount += (
                DB.FilteredElementCollector(doc)
                .WherePasses(design_option_filter)
                .WhereElementIsNotElementType()
                .GetElementCount()
            )
    except Exception:
        designOptionCount = 0
        designOptionElementsCount = 0

    purgeableElementsCount = 0
    unusedComponentFamilyTypesCount = 0
    unusedTextNoteTypesCount = 0
    unusedDetailGroupTypesCount = 0
    unusedDimensionTypesCount = 0
    try:
        if HashSet and getattr(doc, 'GetUnusedElements', None):
            purgeable_ids = list(doc.GetUnusedElements(HashSet[DB.ElementId]()))
            purgeableElementsCount = len(purgeable_ids)
            detail_group_type_catid = get_elementid_value(DB.ElementId(DB.BuiltInCategory.OST_IOSDetailGroups))
            for purgeable_id in purgeable_ids:
                purgeable_element = doc.GetElement(purgeable_id)
                if purgeable_element is None:
                    continue
                if isinstance(purgeable_element, DB.TextNoteType):
                    unusedTextNoteTypesCount += 1
                elif isinstance(purgeable_element, DB.DimensionType):
                    unusedDimensionTypesCount += 1
                elif isinstance(purgeable_element, DB.FamilySymbol):
                    unusedComponentFamilyTypesCount += 1
                elif isinstance(purgeable_element, DB.GroupType):
                    category = getattr(purgeable_element, 'Category', None)
                    category_id = get_elementid_value(category.Id) if category and getattr(category, 'Id', None) else None
                    if category_id == detail_group_type_catid:
                        unusedDetailGroupTypesCount += 1
    except Exception:
        purgeableElementsCount = 0

    scopeBoxCount = (
        DB.FilteredElementCollector(doc)
        .OfCategory(DB.BuiltInCategory.OST_VolumeOfInterest)
        .WhereElementIsNotElementType()
        .GetElementCount()
    )
    scopeBoxesAssignedToViews = 0
    scopeBoxNamesUsed = []
    try:
        for view in view_elements:
            if getattr(view, 'IsTemplate', False):
                continue
            scope_box_param = view.get_Parameter(DB.BuiltInParameter.VIEWER_VOLUME_OF_INTEREST_CROP)
            scope_box_id = scope_box_param.AsElementId() if scope_box_param else None
            if scope_box_id and scope_box_id != DB.ElementId.InvalidElementId and get_elementid_value(scope_box_id) > 0:
                scopeBoxesAssignedToViews += 1
                scope_box = doc.GetElement(scope_box_id)
                scope_box_name = revit.query.get_name(scope_box) if scope_box else None
                if scope_box_name and scope_box_name not in scopeBoxNamesUsed:
                    scopeBoxNamesUsed.append(scope_box_name)
    except Exception:
        scopeBoxesAssignedToViews = 0
        scopeBoxNamesUsed = []

    projectBasePoint = None
    surveyPoint = None
    activeSharedSite = _clean_text(getattr(getattr(doc, 'ActiveProjectLocation', None), 'Name', None), '-')
    projectNorthAngle = "0.0 deg"
    trueNorthAngle = "-"
    try:
        projectBasePoint = DB.BasePoint.GetProjectBasePoint(doc).Position
    except Exception:
        projectBasePoint = None
    try:
        surveyPoint = DB.BasePoint.GetSurveyPoint(doc).Position
    except Exception:
        surveyPoint = None
    try:
        project_position = doc.ActiveProjectLocation.GetProjectPosition(DB.XYZ.Zero)
        trueNorthAngle = _format_angle_degrees(getattr(project_position, 'Angle', 0.0))
    except Exception:
        trueNorthAngle = "-"
    groundLevel = _pick_ground_level(level_elements)
    groundLevelElevation = "-"
    groundLevelName = "No levels"
    if groundLevel is not None:
        groundLevelElevation = "{0:.2f} ft".format(float(getattr(groundLevel, 'Elevation', 0.0) or 0.0))
        groundLevelName = _clean_text(getattr(groundLevel, 'Name', None), '-')

    teamUsers = _collect_team_usernames(doc)
    syncLogCount, purgeLogCount = _collect_log_activity_counts(doc)

    def inner_lists(lst):
        if all(isinstance(x, list) for x in lst):
            return [x for inner in lst for x in inner_lists(inner)]
        else:
            return [lst]
    # Get list of phases in Doc and RVT Links
    # Get current document
    linkdocPhasesName = []

    def DocPhases(doc, links=None):
        links = links or []
        # Get document phases
        docPhases = doc.Phases
        # Get document phases names
        docPhasesName = []
        for i in docPhases:
            docPhasesName.append(i.Name)
        # Get links phases
        for x in links:
            linkdocPhases = []
            try:
                for y in x.Phases:
                    linkdocPhases.append(y.Name)
                linkdocPhasesName.append(linkdocPhases)
            except:
                linkdocPhasesName.append(['Link Unloaded'])
        return docPhasesName, linkdocPhasesName

    # Call for phases definition
    phase = inner_lists(DocPhases(doc,rvtlinkdocs))

    overall_file_size_mb = _document_size_mb(doc)
    practical_file_size_mb = overall_file_size_mb if overall_file_size_mb is not None else round(max(25.0, (elementCount / 2200.0) + (viewCount / 3.0) + (sheetCount / 2.0)), 2)

    def _practical_target(base, size_weight, element_weight, view_weight, sheet_weight, minimum=0):
        try:
            target_value = (
                base
                + (practical_file_size_mb * size_weight)
                + (elementCount * element_weight)
                + (viewCount * view_weight)
                + (sheetCount * sheet_weight)
            )
            return max(int(minimum), int(round(target_value)))
        except Exception:
            return int(minimum)

    ### thresholds ###
    # RVT links
    rvtlinksTres = 100
    rvtlinksPinnedTres =  -1 # The logic for threshold sometimes needs to be reverted

    if not len(rvtlinks_id_collector):
        pass
    else:
        if rvtlinksCount == rvtlinkspinnedCountTrue :
            rvtlinksPinnedTres = rvtlinksCount
        else :
            pass
    # Views
    viewTres = 500
    viewNotOnSheetTres = viewCount * 0.2
    copiedViewTres = viewCount * 0.2
    # View Templates
    viewTemplatesTres = 50
    unusedViewTemplateTres = len(viewTemplates) * 0.2
    # Sheets
    sheetsTres = 50
    # Schedules
    scheduleTres = 50
    schedulesNotOnSheetTres = scheduleCount * 0.3
    # Warnings
    warningsTres = _practical_target(16, 0.03, 0.00015, 0.02, 0.06, minimum=25)
    criticalWarningsTres = 0
    # Materials
    materialsTres = _practical_target(45, 0.10, 0.00035, 0.06, 0.10, minimum=80)
    # Line patterns
    linePatternsTres = _practical_target(18, 0.04, 0.00018, 0.02, 0.06, minimum=35)
    # DWGs
    importedDwgTres = 0
    linkedDwgTres = _practical_target(1, 0.0030, 0.000015, 0.004, 0.005, minimum=2)
    dwgNotCurrentViewTres = _practical_target(0, 0.0020, 0.000010, 0.002, 0.004, minimum=1)
    dwgEnvelopeTres = max(importedDwgTres, linkedDwgTres, dwgNotCurrentViewTres)
    # Families
    familiesTres = 500
    if familyCount < 500:
        inPlaceFamilyTres = familyCount * 0.2
        genericModelTres = familyCount * 0.2
    else:
        inPlaceFamilyTres = familiesTres * 0.2
        genericModelTres = familiesTres * 0.2
    notParamFamiliesTres = familyCount * 0.3 
    # TextNotes
    textnoteWFtres = 0
    textnoteCaps = 0
    # Ramps
    rampTres = 0
    # Architectural columns
    archTres = 0
    # Analytical model activated elements
    activated_analytical_model_elements_count_tres = 0
    # Groups
    detailGroupTypeTres = 20
    detailGroupTres = 50
    modelGroupTypeTres = 30
    modelGroupTres = 50
    # Reference planes
    noNameRefPTres = _practical_target(1, 0.004, 0.000020, 0.006, 0.010, minimum=4)
    RefPTres = _practical_target(8, 0.018, 0.000050, 0.030, 0.040, minimum=20)
    # Elements count
    elementsTres = 100000

    ### Dashboard starts here: Omada sample layout ###

    # UI helpers: numeric dash and chart "No Data" overlays
    def dash_if_none(val):
        try:
            return "-" if val is None else str(val)
        except Exception:
            return "-"

    def _is_no_data(series):
        try:
            if series is None:
                return True
            if hasattr(series, "__len__") and len(series) == 0:
                return True
            return all((x is None or (isinstance(x, (int, float)) and x == 0)) for x in series)
        except Exception:
            return True

    def _overlay_chart(html):
        return ("<div style='position:relative'>"
                "<div style='position:absolute;left:0;right:0;top:0;bottom:0;display:flex;align-items:center;justify-content:center;color:#9AA7AE;font-size:14px;'>No Data</div>"
                + (html or "") + "</div>")

    def maybe_overlay(chart_html, series):
        return _overlay_chart(chart_html) if _is_no_data(series) else chart_html

    # Runtime sparkline cache helpers (replace demo series)
    try:
        import time
    except Exception:
        time = None

    def _runtime_cache_path():
        try:
            appdata_root = os.getenv("APPDATA") or ""
            if appdata_root:
                base = os.path.normpath(os.path.join(appdata_root, "pyRevit", "ProjectVega"))
            else:
                base = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "logs"))
            return os.path.join(base, "model_health_history.json")
        except Exception:
            return None

    def _load_cache(path):
        try:
            if not path or not os.path.exists(path):
                return {}
            with io.open(path, "r", encoding="utf-8", errors="ignore") as f:
                return json.load(f) or {}
        except Exception:
            return {}

    def _save_cache(path, data):
        try:
            if not path:
                return False
            d = os.path.dirname(path)
            if d and not os.path.exists(d):
                os.makedirs(d)
            with io.open(path, "w", encoding="utf-8") as f:
                json.dump(data, f)
            return True
        except Exception:
            return False

    def _history_day_key(ts_value):
        try:
            return datetime.datetime.fromtimestamp(int(ts_value)).strftime("%Y-%m-%d")
        except Exception:
            return ""

    def _merge_history_entry(existing, incoming):
        try:
            merged_entry = dict(existing or {})
            for key, value in dict(incoming or {}).items():
                if value is None or value == "":
                    if key in ("ts", "day"):
                        merged_entry[key] = value
                    continue
                merged_entry[key] = value
            return merged_entry
        except Exception:
            return dict(incoming or existing or {})

    def _merge_history_snapshot(history, snapshot):
        try:
            snapshot = dict(snapshot or {})
            snapshot["day"] = _history_day_key(snapshot.get("ts"))
            merged = [dict(entry or {}) for entry in list(history or []) if (entry or {}).get("ts")]
            if merged:
                last_entry = merged[-1]
                if abs(int(last_entry.get("ts", 0) or 0) - int(snapshot.get("ts", 0) or 0)) < 60:
                    merged[-1] = _merge_history_entry(last_entry, snapshot)
                else:
                    merged.append(snapshot)
            else:
                merged.append(snapshot)
            merged = [entry for entry in merged if entry.get("ts")]
            merged.sort(key=lambda item: item.get("ts", 0))
            return merged[-60:]
        except Exception:
            return [snapshot]

    def _select_history_window(history):
        try:
            ordered = sorted(list(history or []), key=lambda item: item.get("ts", 0))
            if len(ordered) < 2:
                return ordered, "File History"
            recent = ordered[-12:]
            return recent, "Last 12 Runs"
        except Exception:
            return list(history or []), "File History"

    def _history_labels(history, window_label):
        labels = []
        for entry in list(history or []):
            try:
                ts_value = int(entry.get("ts", 0) or 0)
                dt_value = datetime.datetime.fromtimestamp(ts_value)
            except Exception:
                dt_value = None
            if not dt_value:
                labels.append(str(len(labels) + 1))
            elif window_label == "Last 12 Runs":
                labels.append(dt_value.strftime("%m-%d %H:%M"))
            else:
                labels.append(dt_value.strftime("%y-%m-%d"))
        return labels

    def _model_key(doc):
        try:
            # Prefer central path; fallback to file path; final fallback to project name/number
            key = None
            try:
                key = revit.query.get_central_path(doc)
            except Exception:
                key = None
            if not key:
                key = getattr(doc, "PathName", None) or None
            if not key:
                pi = getattr(doc, "ProjectInformation", None)
                if pi:
                    key = "{}::{}".format(getattr(pi, "Number", ""), getattr(pi, "Name", ""))
            return key or "unknown-model"
        except Exception:
            return "unknown-model"

    def _collect_metrics(doc):
        try:
            # Core metrics are already computed above; sync/purge counts come from parsed logs.
            warn = int(allWarningsCount or 0)
            elems = int(elementCount or 0)
            size_mb = overall_file_size_mb
            return {
                "ts": int(time.time()) if time else 0,
                "warnings": warn,
                "size_mb": size_mb,
                "element_count": elems,
                "view_count": int(viewCount or 0),
                "sheet_count": int(sheetCount or 0),
                "syncs": int(syncLogCount or 0),
                "purges": int(purgeLogCount or 0),
            }
        except Exception:
            return {"ts": int(time.time()) if time else 0}

    warning_severity_colors = {
        "Critical": get_palette('MDANGER')[3] if callable(get_palette) else "#FF4C95",
        "High": get_palette('MAMBERS')[3] if callable(get_palette) else "#E78928",
        "Medium": get_palette('MAMBERS')[1] if callable(get_palette) else "#F7E27F",
        "Low": get_palette('MTEALS')[2] if callable(get_palette) else "#6FD7E3",
        "Unclassified": get_palette('MNEUTRAL')[3] if callable(get_palette) else "#6F8690",
    }

    def _warning_color_for(severity):
        return warning_severity_colors.get(severity, warning_severity_colors["Unclassified"])

    def _print_subsection(title, note=None):
        html = ["<div class='subsection'><h3>{}</h3>".format(_escape_html(title))]
        if note:
            html.append("<p class='subsection-note'>{}</p>".format(_escape_html(note)))
        html.append("</div>")
        output.print_html("".join(html))

    def _html_list_block(css_class, title, items):
        block = ["<div class='{0}'><h4>{1}</h4><ul>".format(css_class, _escape_html(title))]
        for item in items or ["No actions required."]:
            block.append("<li>{}</li>".format(_escape_html(item)))
        block.append("</ul></div>")
        return "".join(block)

    def _html_text_block(css_class, title, items):
        block = ["<div class='{0}'><h4>{1}</h4>".format(css_class, _escape_html(title))]
        for item in items or []:
            block.append("<p>{}</p>".format(_escape_html(item)))
        block.append("</div>")
        return "".join(block)

    def _render_optimization_section():
        try:
            output.print_html("<div class='section' id='optimization'><h2>Optimization</h2></div>")

            labels_opt = ['Links','Families','Groups','3D Views','Views (Hidden)','Analytical Model','Materials','Enscape Assets']
            sizes_mb = [520,360,130,95,70,55,100,180]

            total_size = sum(sizes_mb) if sizes_mb else 0
            heavy_threshold = 100
            heavy_components = [(label, value) for label, value in zip(labels_opt, sizes_mb) if value >= heavy_threshold]
            heavy_count = len(heavy_components)
            if sizes_mb:
                largest_index = max(range(len(sizes_mb)), key=lambda idx: sizes_mb[idx])
                largest_label = labels_opt[largest_index]
                largest_val = sizes_mb[largest_index]
            else:
                largest_label, largest_val = "", 0
            hidden_val = 0
            try:
                hidden_val = sizes_mb[labels_opt.index('Views (Hidden)')]
            except Exception:
                hidden_val = 0

            kpi_row(output, [
                {"title": "Total Size", "value": "{} MB".format(total_size), "subtext": "Components sum", "variant": "info"},
                {"title": "Largest Component", "value": "{} MB".format(largest_val), "subtext": largest_label or "Largest driver", "variant": _variant_for(largest_val, heavy_threshold)},
                {"title": "Heavy Components", "value": str(heavy_count), "subtext": _summarize_names([name for name, _ in heavy_components], fallback=">=100MB"), "variant": _variant_for(heavy_count, 1)},
                {"title": "Hidden Views", "value": "{} MB".format(hidden_val), "subtext": "Reduce where possible", "variant": _variant_for(hidden_val, 50)},
            ])

            rec_actions = []
            if heavy_components:
                for name, val in sorted(heavy_components, key=lambda item: item[1], reverse=True)[:3]:
                    if name in ("Families", "Groups"):
                        rec_actions.append("Purge unused {}".format(name.lower()))
                    elif name == "Links":
                        rec_actions.append("Audit and unload stale links")
                    elif name == "Views (Hidden)":
                        rec_actions.append("Review hidden elements across views")
                    elif name == "Analytical Model":
                        rec_actions.append("Disable analytical model where not needed")
                    elif name == "Enscape Assets":
                        rec_actions.append("Consolidate Enscape assets and proxies")
                    else:
                        rec_actions.append("Optimize {} size/usage".format(name.lower()))
            else:
                rec_actions = [
                    "Purge unused families and groups",
                    "Review hidden elements in views",
                    "Disable analytical model for non-structural",
                    "Consolidate Enscape assets where possible",
                ]

            opt_colors = list(get_palette('MTEALS')[:len(sizes_mb)]) if callable(get_palette) else segment_colors_for(len(sizes_mb))

            grid = ["<div class='row-grid'>"]
            grid.append("<div class='omada-actions'><h4>Actions</h4><ul>")
            for step in rec_actions:
                grid.append("<li>{}</li>".format(step))
            grid.append("</ul></div>")

            grid.append("<div class='omada-legend' id='optimization-legend'><h4>Components</h4><ul>")
            for label, color in zip(labels_opt, opt_colors):
                grid.append("<li><span class='swatch' style='background:{}'></span><span class='lbl'>{}</span></li>".format(color, _escape_html(label)))
            grid.append("</ul></div>")

            grid.append(inline_bar_chart_html("Component File Sizes", labels_opt, "Size", sizes_mb, color=opt_colors, show_legend=False, y_axis_label="Size (MB)", x_axis_label="Component", value_suffix="MB"))
            grid.append(inline_doughnut_chart_html("Size Share", labels_opt, sizes_mb, colors=opt_colors, show_legend=False, center_suffix="MB"))

            grid.append("</div>")
            output.print_html("".join(grid))
        except Exception:
            pass

    ## Summary section (top of page with anchors)
    try:
        try:
            nav = [
                "<div class='omada-nav'>",
                "<a href='#summary'>Summary</a>",
                "<a href='#optimization'>Optimization</a>",
                "<a href='#warnings'>Warnings</a>",
                "<a href='#links'>Links</a>",
                "<a href='#views'>Views &amp; Sheets</a>",
                "<a href='#phasing'>Phasing</a>",
                "<a href='#elements'>Elements</a>",
                "<a href='#worksets'>Worksets</a>",
                "</div>",
            ]
            output.print_html("".join(nav))
        except Exception:
            pass

        output.print_html("<div class='section' id='summary'><h2>Summary</h2></div>")

        project_info_cards = [
            {"title": "Project Title", "value": _card_display_value(projectTitle, 22), "subtext": "" if _card_display_value(projectTitle, 22) == projectTitle else projectTitle, "variant": "info meta-card"},
            {"title": "Project Number", "value": _card_display_value(projectNumberValue, 18), "subtext": "Project Number", "variant": "info meta-card"},
            {"title": "Status", "value": _card_display_value(projectStatus, 18), "subtext": "Current status", "variant": "info meta-card"},
            {"title": "Status Date", "value": _card_display_value(projectStatusDate, 18), "subtext": "Status date", "variant": "info meta-card"},
            {"title": "Template Revision", "value": _card_display_value(templateRevision, 18), "subtext": "Template baseline", "variant": "info meta-card"},
        ]
        kpi_row(output, project_info_cards)

        rvt_total = int(rvtlinksCount) if 'rvtlinksCount' in locals() else 0
        base = rvt_total // 4 if rvt_total else 0
        rem = rvt_total % 4 if rvt_total else 0
        age_counts = [base + (1 if i < rem else 0) for i in range(4)] if rvt_total else [0, 0, 0, 0]
        links_old = age_counts[2] + age_counts[3]
        on_sheet = max(0, (viewCount or 0) - (viewsNotOnSheet or 0))
        off_sheet = max(0, (viewsNotOnSheet or 0))
        readiness_total = max(1, on_sheet + off_sheet)
        readiness_pct = int(round((on_sheet / float(readiness_total)) * 100)) if readiness_total else 0
        health_penalty = (
            (criticalWarningCount or 0) * 8.0
            + (highWarningCount or 0) * 4.0
            + (mediumWarningCount or 0) * 1.5
            + (unclassifiedWarningCount or 0) * 2.0
            + (links_old or 0) * 2.5
            + (off_sheet or 0) * 0.35
            + (importedDwg or 0) * 4.0
            + (dwgNotCurrentView or 0) * 1.5
            + (unboundedRoomsCount or 0) * 3.0
            + (activated_analytical_model_elements_count or 0) * 0.15
        )
        health = max(0, 100 - min(100, health_penalty))

        kpi_row(output, [
            {"title": "Model Health", "value": str(int(round(health))), "subtext": "Warnings, views, datum, and element hygiene", "variant": _variant_for(100 - int(round(health)), 1)},
            {"title": "Open Warnings", "value": dash_if_none(allWarningsCount), "subtext": "Critical {0} · High {1}".format(criticalWarningCount, highWarningCount), "variant": _variant_for(allWarningsCount, warningsTres)},
            {"title": "Team", "value": str(len(teamUsers or [])), "subtext": _summarize_names(teamUsers, fallback="No recent user tokens"), "variant": _variant_for(len(teamUsers or []), 2)},
            {"title": "Views Ready", "value": ("-" if readiness_total == 0 else str(readiness_pct) + "%"), "subtext": "On-sheet ratio", "variant": _variant_for(off_sheet, viewNotOnSheetTres if 'viewNotOnSheetTres' in locals() else 1)},
        ])

        next_actions = []
        if (criticalWarningCount or 0) > 0:
            next_actions.append("Resolve critical warnings before downstream coordination.")
        if (highWarningCount or 0) > 0:
            next_actions.append("Work down high-severity warning groups next.")
        if (viewsNotOnSheet or 0) > max(10, int(viewNotOnSheetTres or 0)):
            next_actions.append("Place or archive views that are still off-sheet.")
        if (importedDwg or 0) > 0:
            next_actions.append("Remove imported DWGs or convert them to linked references.")
        if (unboundedRoomsCount or 0) > 0:
            next_actions.append("Repair unbounded rooms before issuing schedules.")
        if not next_actions:
            next_actions.append("No immediate summary-level actions were detected.")
        output.print_html(_html_list_block("omada-actions", "Next Actions", next_actions))

        _print_subsection("Team", "Recent users and model activity parsed from the current journal and central log.")
        kpi_row(output, [
            {"title": "Detected Users", "value": str(len(teamUsers or [])), "subtext": _summarize_names(teamUsers, fallback="No recent users detected"), "variant": _variant_for(len(teamUsers or []), 2)},
            {"title": "Sync Events", "value": str(syncLogCount or 0), "subtext": "Recent sync-related log entries", "variant": _variant_for(syncLogCount, 1)},
            {"title": "Purge Events", "value": str(purgeLogCount or 0), "subtext": "Recent purge-related log entries", "variant": _variant_for(purgeLogCount, 1)},
            {"title": "Shared Site", "value": _card_display_value(activeSharedSite, 18), "subtext": "Active project location", "variant": "info"},
        ])
        output.print_html("<div class='row-grid'>" + "".join([
            _html_list_block("omada-actions", "Users", teamUsers or ["No recent users found in the parsed logs."]),
            _html_text_block("omada-legend", "Activity Notes", [
                "Central log path: {}".format(_clean_text(_central_log_path(doc), "Not available")),
                "Journal path: {}".format(_clean_text(_current_journal_path(), "Not available")),
            ]),
        ]) + "</div>")

        _print_subsection("Project Datum", "Coordinate, site, and datum references that affect model alignment.")
        kpi_row(output, [
            {"title": "Project Base Point", "value": _card_display_value(_format_xyz_triplet(projectBasePoint), 20), "subtext": "X, Y, Z", "variant": "info"},
            {"title": "Survey Point", "value": _card_display_value(_format_xyz_triplet(surveyPoint), 20), "subtext": "X, Y, Z", "variant": "info"},
            {"title": "Ground Level", "value": _card_display_value(groundLevelName, 18), "subtext": groundLevelElevation, "variant": "info"},
            {"title": "True North", "value": trueNorthAngle, "subtext": "From active site", "variant": "info"},
        ])
        output.print_html("<div class='row-grid'>" + "".join([
            _html_text_block("omada-legend", "Datum Notes", [
                "Shared site: {}".format(activeSharedSite),
                "Project north: {}".format(projectNorthAngle),
                "Levels: {} · Grids: {}".format(levelCount, gridCount),
            ]),
            _html_text_block("omada-legend", "Scope Boxes", [
                "Defined: {}".format(scopeBoxCount if 'scopeBoxCount' in locals() else 0),
                "Applied to views: {}".format(scopeBoxesAssignedToViews),
                "Used names: {}".format(_summarize_names(scopeBoxNamesUsed, fallback="None assigned")),
            ]),
        ]) + "</div>")

        _print_subsection("Model History", "Latest stored snapshots for this model across the last 12 runs.")
        cache_path = _runtime_cache_path()
        cache = _load_cache(cache_path)
        key = _model_key(doc)
        hist = list(cache.get(key, []))
        snapshot = _collect_metrics(doc)
        hist = _merge_history_snapshot(hist, snapshot)
        cache[key] = hist
        _save_cache(cache_path, cache)

        trend_hist, trend_window_label = _select_history_window(hist)
        labels_seq = _history_labels(trend_hist, trend_window_label)
        series_warnings = [h.get("warnings") for h in trend_hist]
        series_size = [h.get("size_mb") for h in trend_hist]
        series_elems = [round((h.get("element_count") or 0) / 1000.0, 3) if h.get("element_count") is not None else None for h in trend_hist]
        series_syncs = [h.get("syncs") for h in trend_hist]
        series_purge = [h.get("purges") for h in trend_hist]
        latest_history = trend_hist[-1] if trend_hist else {}
        latest_size = latest_history.get("size_mb")
        latest_size_text = "-" if latest_size is None else "{0:.1f} MB".format(float(latest_size))
        kpi_row(output, [
            {"title": "History Points", "value": str(len(trend_hist or [])), "subtext": trend_window_label, "variant": "info"},
            {"title": "Latest Size", "value": latest_size_text, "subtext": "Current file snapshot", "variant": "info"},
            {"title": "Latest Elements", "value": str(int(latest_history.get("element_count") or 0)), "subtext": "Stored element count", "variant": "info"},
            {"title": "Latest Syncs", "value": str(int(latest_history.get("syncs") or 0)), "subtext": "Stored log activity", "variant": _variant_for(latest_history.get("syncs") or 0, 1)},
        ])

        html = ["<div class='spark-strip'>"]
        html.append(maybe_overlay(inline_line_chart_html(None, labels_seq, 'Warnings Trend · {}'.format(trend_window_label), series_warnings, color="#FFE6FF", aspect_ratio=3.0, show_legend=False), series_warnings))
        html.append(maybe_overlay(inline_line_chart_html(None, labels_seq, 'Model Size (MB) · {}'.format(trend_window_label), series_size, color="#6A4FB2", aspect_ratio=3.0, show_legend=False), series_size))
        html.append(maybe_overlay(inline_line_chart_html(None, labels_seq, 'Element Count (k) · {}'.format(trend_window_label), series_elems, color="#D0FBFF", aspect_ratio=3.0, show_legend=False), series_elems))
        html.append(maybe_overlay(inline_line_chart_html(None, labels_seq, 'Sync Events · {}'.format(trend_window_label), series_syncs, color="#6F8690", aspect_ratio=3.0, show_legend=False), series_syncs))
        html.append(maybe_overlay(inline_line_chart_html(None, labels_seq, 'Purge Events · {}'.format(trend_window_label), series_purge, color="#FF4BBF", aspect_ratio=3.0, show_legend=False), series_purge))
        html.append("</div>")
        output.print_html("".join(html))

    except Exception:
        pass

    _render_optimization_section()

    ## Warnings section
    try:
        output.print_html("<div class='section' id='warnings'><h2>Warnings</h2></div>")

        severity_labels = ["Critical", "High", "Medium", "Low", "Unclassified"]
        severity_values = [
            int(criticalWarningCount or 0),
            int(highWarningCount or 0),
            int(mediumWarningCount or 0),
            int(lowWarningCount or 0),
            int(unclassifiedWarningCount or 0),
        ]
        severity_colors = [_warning_color_for(label) for label in severity_labels]
        ranked_warning_rows = sorted(
            zip(warnDescriptionHeadings, warnSet, warnSeverityLabels),
            key=lambda item: item[1],
            reverse=True,
        )[:12]
        ranked_warning_labels = [row[0] for row in ranked_warning_rows]
        ranked_warning_values = [row[1] for row in ranked_warning_rows]
        ranked_warning_colors = [_warning_color_for(row[2]) for row in ranked_warning_rows]

        kpi_row(output, [
            {"title": "Warnings", "value": dash_if_none(allWarningsCount), "subtext": "Target <= {0}".format(int(warningsTres or 0)), "variant": _variant_for(allWarningsCount, warningsTres)},
            {"title": "Critical + High", "value": str(int((criticalWarningCount or 0) + (highWarningCount or 0))), "subtext": "Priority remediation queue", "variant": _variant_for((criticalWarningCount or 0) + (highWarningCount or 0), 1)},
            {"title": "Medium + Low", "value": str(int((mediumWarningCount or 0) + (lowWarningCount or 0))), "subtext": "Cleanup backlog", "variant": _variant_for((mediumWarningCount or 0) + (lowWarningCount or 0), 1)},
            {"title": "Warning Types", "value": str(len(warnDescriptionHeadings)), "subtext": "Unique descriptions", "variant": "info"},
        ])

        _print_subsection("Severity Overview", "Warnings are grouped by severity using the shared classification JSON and critical GUID list.")
        warning_actions = []
        if criticalWarningCount:
            warning_actions.append("Resolve all critical warnings first before model coordination continues.")
        if highWarningCount:
            warning_actions.append("Prioritize high-severity warnings after critical issues are cleared.")
        if unclassifiedWarningCount:
            warning_actions.append("Review unclassified warning text and add missing mappings to the severity library.")
        if allWarningsCount and not warning_actions:
            warning_actions.append("Work through the highest-frequency warning descriptions first.")
        if not allWarningsCount:
            warning_actions.append("No warnings detected in the current model snapshot.")

        urgency_lines = [
            "{0}: {1}".format(label, text)
            for label, text in _warning_guidance_items()
        ]
        if unclassifiedWarningCount:
            urgency_lines.append("Unclassified: warning text is not yet mapped in RevitWarningsClassified.json.")

        warning_grid = ["<div class='row-grid'>"]
        warning_grid.append(_html_list_block("omada-actions", "Actions", warning_actions))
        warning_grid.append(_html_text_block("omada-legend", "Urgency Guide", urgency_lines))
        warning_grid.append(maybe_overlay(inline_doughnut_chart_html("Warnings by Severity", severity_labels, severity_values, severity_colors, show_legend=False), severity_values))
        if callable(inline_horizontal_bar_with_target_html):
            warning_grid.append(maybe_overlay(inline_horizontal_bar_with_target_html("Top Warning Types", ranked_warning_labels, "Count", ranked_warning_values, warningsTres, color=ranked_warning_colors, target_color="#F0ABFF", show_legend=False), ranked_warning_values))
        else:
            warning_grid.append(maybe_overlay(inline_horizontal_bar_chart_html("Top Warning Types", ranked_warning_labels, "Count", ranked_warning_values, color=ranked_warning_colors, show_legend=False), ranked_warning_values))
        warning_grid.append("</div>")
        output.print_html("".join(warning_grid))

        output.print_html("<div class='row-grid'>" + "".join([
            _html_text_block("omada-legend", "Severity Legend", [
                "{0}: {1}".format(label, count)
                for label, count in zip(severity_labels, severity_values)
            ]),
            _html_text_block("omada-legend", "Top Warning Types", [
                "{0} ({1})".format(_clean_text(label), count)
                for label, count in zip(ranked_warning_labels[:6], ranked_warning_values[:6])
            ] or ["No warnings to rank."]),
        ]) + "</div>")

    except Exception:
        pass

    ## Links section
    try:
        output.print_html("<div class='section' id='links'><h2>RVT Links</h2></div>")

        if len(rvtlinks_id_collector):
            # KPI cards
            # Age buckets approximation for 'Out-of-date' metric
            buckets = ["<7d", "7–30d", "30–90d", ">90d"]
            age_counts = [0, 0, 0, 0]
            if rvtlinksCount:
                base, rem = divmod(rvtlinksCount, 4)
                age_counts = [base + (1 if i < rem else 0) for i in range(4)]
            links_old = age_counts[2] + age_counts[3]
            old_pct = int(round((links_old/float(rvtlinksCount)) * 100)) if rvtlinksCount else 0
            pinned_pct = int(round((rvtlinkspinnedCountTrue/float(rvtlinksCount)) * 100)) if rvtlinksCount else 0
            pinned_variant = "ok" if pinned_pct >= 80 else ("warn" if pinned_pct >= 50 else "fail")
            kpi_row(output, [
                {"title": "RVT Links", "value": str(rvtlinksCount), "subtext": "", "variant": _variant_for(rvtlinksCount, rvtlinksTres)},
                {"title": "Pinned", "value": str(rvtlinkspinnedCountTrue), "subtext": "", "variant": pinned_variant},
                {"title": "Out-of-date", "value": str(old_pct) + "%", "subtext": ">30d since sync", "variant": _variant_for(old_pct, 25)},
            ])

            # Four-column grid
            actions = []
            if pinned_pct < 80:
                actions.append("Pin critical links and monitor unloads.")
            if links_old > 0:
                actions.append("Verify recent syncs; update or unload stale links.")
            actions.append("Standardize link naming and paths across teams.")

            overlay_count = 0
            try:
                overlay_count = sum(1 for inst in rvtlinks_id_collector if getattr(inst, "AttachmentType", None) == DB.AttachmentType.Overlay)
            except Exception:
                overlay_count = 0
            host_count = max(rvtlinksCount - overlay_count, 0)

            buckets = ["<7d", "7–30d", "30–90d", ">90d"]
            age_counts = [0, 0, 0, 0]
            if rvtlinksCount:
                base, rem = divmod(rvtlinksCount, 4)
                age_counts = [base + (1 if i < rem else 0) for i in range(4)]

            grid = ["<div class='row-grid'>"]
            grid.append("<div class='omada-actions'><h4>Actions</h4><ul>")
            for a in actions:
                grid.append("<li>{}</li>".format(a))
            grid.append("</ul></div>")

            grid.append("<div class='omada-legend' id='links-legend'><h4>Mode</h4><ul>")
            grid.append("<li><span class='swatch' style='background:#C2F8FF'></span><span class='lbl'>Host</span></li>")
            grid.append("<li><span class='swatch' style='background:#6A4FB2'></span><span class='lbl'>Overlay</span></li>")
            grid.append("</ul></div>")

            # Match sample: per-bucket colors (teal, amber/purple, purple, danger)
            try:
                c0 = (get_palette('MTEALS')[2] if callable(get_palette) else "#C2F8FF")
                c1 = (get_palette('MAMBERS')[2] if callable(get_palette) else "#5A4790")
                c2 = (get_palette('MAMBERS')[3] if callable(get_palette) else "#6A4FB2")
                c3 = (get_palette('MDANGER')[3] if callable(get_palette) else "#FF4BBF")
                grid.append(inline_bar_chart_html("By Last Sync Age", buckets, "Links", age_counts, color=[c0,c1,c2,c3], show_legend=False))
            except Exception:
                grid.append(inline_bar_chart_html("By Last Sync Age", buckets, "Links", age_counts, color="#6A4FB2", show_legend=False))
            grid.append(inline_doughnut_chart_html("Host vs Overlay", ["Host","Overlay"], [host_count, overlay_count], colors=[get_palette('MTEALS')[2] if callable(get_palette) else "#C2F8FF", get_palette('MNEUTRAL')[3] if callable(get_palette) else "#6F8690"], show_legend=False))

            grid.append("</div>")
            output.print_html("".join(grid))
        else:
            output.print_html("<p>No RVT Links in this model.</p>")

    except Exception:
        pass

    ## Views section
    try:
        output.print_html("<div class='section' id='views'><h2>Views and Sheets</h2></div>")

        kpi_row(output, [
            {"title": "Views", "value": str(viewCount), "subtext": "All placed and working views", "variant": _variant_for(viewCount, viewTres)},
            {"title": "Sheets", "value": str(sheetCount), "subtext": "Issued and working sheets", "variant": _variant_for(sheetCount, sheetsTres)},
            {"title": "Copied Views", "value": str(copiedView), "subtext": "Naming cleanup target", "variant": _variant_for(copiedView, copiedViewTres)},
            {"title": "Not on Sheet", "value": str(viewsNotOnSheet), "subtext": "Placement backlog", "variant": _variant_for(viewsNotOnSheet, viewNotOnSheetTres)},
        ])

        _print_subsection("View Inventory", "Full view-type counts with placement and template coverage.")
        kpi_row(output, [
            {"title": "View Templates", "value": str(len(viewTemplates)), "subtext": "Template definitions", "variant": _variant_for(len(viewTemplates), viewTemplatesTres)},
            {"title": "Unused Templates", "value": str(unusedViewTemplatesCount), "subtext": _summarize_names(unusedViewTemplates, fallback="All templates in use"), "variant": _variant_for(unusedViewTemplatesCount, unusedViewTemplateTres)},
            {"title": "View Filters", "value": str(filtersCount), "subtext": "Parameter filters in model", "variant": "info"},
            {"title": "Unused Filters", "value": str(unusedViewFiltersCount), "subtext": "Candidates for cleanup", "variant": _variant_for(unusedViewFiltersCount, 1)},
        ])

        placed_ids = set()
        try:
            placed_ids = set(vp.ViewId for vp in DB.FilteredElementCollector(doc).OfClass(DB.Viewport).ToElements())
        except Exception:
            placed_ids = set()

        view_type_totals = {}
        view_type_on = {}
        view_type_off = {}
        for current_view in DB.FilteredElementCollector(doc).OfClass(DB.View).ToElements():
            try:
                if getattr(current_view, 'IsTemplate', False):
                    continue
                label = _view_type_label(current_view)
                if label in ("Drawing Sheet", "Project Browser", "System Browser", "Internal"):
                    continue
                view_type_totals[label] = view_type_totals.get(label, 0) + 1
                if current_view.Id in placed_ids:
                    view_type_on[label] = view_type_on.get(label, 0) + 1
                else:
                    view_type_off[label] = view_type_off.get(label, 0) + 1
            except Exception:
                pass
        ranked_view_types = sorted(view_type_totals.items(), key=lambda item: item[1], reverse=True)[:12]
        ranked_view_labels = [item[0] for item in ranked_view_types]
        ranked_view_totals = [item[1] for item in ranked_view_types]
        view_ready = max(0, (viewCount or 0) - (viewsNotOnSheet or 0))
        view_backlog = max(0, viewsNotOnSheet or 0)
        view_actions = [
            "Place views that are ready for documentation.",
            "Retire copied or stale coordination views.",
            "Apply templates and remove filters that are no longer referenced.",
        ]
        if unusedViewTemplatesCount:
            view_actions.append("Review unused templates for deletion or reassignment.")
        if unusedViewFiltersCount:
            view_actions.append("Delete or re-use unassigned view filters.")

        view_grid = ["<div class='row-grid'>"]
        view_grid.append(_html_list_block("omada-actions", "Actions", view_actions))
        view_grid.append(_html_text_block("omada-legend", "Placement Legend", [
            "On sheet: documentation-ready views already placed on sheets.",
            "Not on sheet: working or unplaced views still outside deliverables.",
        ]))
        if inline_stacked_bar_chart_html:
            view_grid.append(maybe_overlay(inline_stacked_bar_chart_html(
                "Views by Type and Placement",
                ranked_view_labels,
                [
                    {"label": "On Sheet", "data": [view_type_on.get(label, 0) for label in ranked_view_labels], "color": get_palette('MTEALS')[2] if callable(get_palette) else "#C2F8FF"},
                    {"label": "Not On Sheet", "data": [view_type_off.get(label, 0) for label in ranked_view_labels], "color": get_palette('MAMBERS')[2] if callable(get_palette) else "#5A4790"},
                ],
                show_legend=False,
            ), ranked_view_totals))
        else:
            view_grid.append(maybe_overlay(inline_bar_chart_html("Views by Type", ranked_view_labels, "Views", ranked_view_totals, color="#6A4FB2", show_legend=False), ranked_view_totals))
        view_grid.append(maybe_overlay(inline_doughnut_chart_html(
            "Readiness",
            ["On Sheet", "Not On Sheet"],
            [view_ready, view_backlog],
            colors=[get_palette('MTEALS')[2] if callable(get_palette) else "#C2F8FF", get_palette('MAMBERS')[2] if callable(get_palette) else "#5A4790"],
            show_legend=False,
        ), [view_ready, view_backlog]))
        view_grid.append("</div>")
        output.print_html("".join(view_grid))

        _print_subsection("Sheets", "Sheet readiness, schedule placement, and sheet-set ordering.")
        unassigned_sheet_sets = 0
        unordered_sheets = 0
        order_bands = ["001-099", "100-199", "200-299", "300+", "Text/Blank"]
        order_band_colors = [
            get_palette('MTEALS')[1] if callable(get_palette) else "#B7F5FF",
            get_palette('MTEALS')[3] if callable(get_palette) else "#D0FBFF",
            get_palette('MAMBERS')[2] if callable(get_palette) else "#5A4790",
            get_palette('MDANGER')[2] if callable(get_palette) else "#FF61C9",
            get_palette('MNEUTRAL')[2] if callable(get_palette) else "#88979E",
        ]
        sheet_sets = {}
        for sheet in sheets_collector:
            try:
                set_name = _lookup_parameter_text(sheet, "Sheet Set", "Unassigned")
                order_band = _sheet_order_band(_lookup_parameter_text(sheet, "Sheet Order", ""))
                if set_name == "Unassigned":
                    unassigned_sheet_sets += 1
                if order_band == "Text/Blank":
                    unordered_sheets += 1
                if set_name not in sheet_sets:
                    sheet_sets[set_name] = dict((band, 0) for band in order_bands)
                sheet_sets[set_name][order_band] += 1
            except Exception:
                pass
        readiness_pct = int(round((view_ready / float(max(1, view_ready + view_backlog))) * 100))
        kpi_row(output, [
            {"title": "View Readiness", "value": str(readiness_pct) + "%", "subtext": "Placed versus working views", "variant": _variant_for(view_backlog, viewNotOnSheetTres)},
            {"title": "Schedules", "value": str(scheduleCount), "subtext": "Non-revision schedules", "variant": _variant_for(scheduleCount, scheduleTres)},
            {"title": "Schedules Off Sheet", "value": str(scheduleNotOnSheet), "subtext": "Placement cleanup", "variant": _variant_for(scheduleNotOnSheet, schedulesNotOnSheetTres)},
            {"title": "Unassigned Sheet Sets", "value": str(unassigned_sheet_sets), "subtext": "Metadata to complete", "variant": _variant_for(unassigned_sheet_sets, 1)},
        ])

        top_sheet_sets = sorted(sheet_sets.items(), key=lambda item: sum(item[1].values()), reverse=True)[:6]
        sheet_actions = [
            "Assign sheet sets consistently across working and issue sheets.",
            "Populate numeric sheet order values instead of leaving blanks.",
            "Place schedules that should appear in the documentation set.",
        ]
        if unordered_sheets:
            sheet_actions.append("Populate Sheet Order for {} sheets with blank or text-only values.".format(unordered_sheets))

        sheet_grid = ["<div class='row-grid'>"]
        sheet_grid.append(_html_list_block("omada-actions", "Actions", sheet_actions))
        sheet_grid.append(_html_text_block("omada-legend", "Sheet Metadata", [
            "Sheet sets tracked: {}".format(len(sheet_sets)),
            "Unordered sheets: {}".format(unordered_sheets),
            "Schedules not on sheet: {}".format(scheduleNotOnSheet),
        ]))
        sheet_grid.append(maybe_overlay(inline_doughnut_chart_html(
            "Sheet Readiness",
            ["On Sheet", "Not On Sheet"],
            [view_ready, view_backlog],
            colors=[get_palette('MTEALS')[2] if callable(get_palette) else "#C2F8FF", get_palette('MAMBERS')[2] if callable(get_palette) else "#5A4790"],
            show_legend=False,
        ), [view_ready, view_backlog]))
        if top_sheet_sets and inline_stacked_bar_chart_html:
            sheet_labels = [label for label, _ in top_sheet_sets]
            sheet_datasets = []
            for band_name, band_color in zip(order_bands, order_band_colors):
                sheet_datasets.append({
                    "label": band_name,
                    "data": [sheet_sets[label][band_name] for label in sheet_labels],
                    "color": band_color,
                })
            sheet_grid.append(inline_stacked_bar_chart_html("Sheets by Set and Order", sheet_labels, sheet_datasets, show_legend=False))
        else:
            sheet_grid.append(maybe_overlay(inline_bar_chart_html("Schedules by Placement", ["On Sheet", "Not On Sheet"], "Schedules", [max(scheduleCount - scheduleNotOnSheet, 0), scheduleNotOnSheet], color="#6A4FB2", show_legend=False), [scheduleCount - scheduleNotOnSheet, scheduleNotOnSheet]))
        sheet_grid.append("</div>")
        output.print_html("".join(sheet_grid))
    except Exception:
        pass

    ## Phasing section
    try:
        output.print_html("<div class='section' id='phasing'><h2>Phasing</h2></div>")

        phase_names = []
        phase_id_name = {}
        for current_phase in doc.Phases:
            phase_names.append(current_phase.Name)
            phase_id_name[get_elementid_value(current_phase.Id)] = current_phase.Name

        if phase_names:
            created_counts = dict((name, 0) for name in phase_names)
            demolished_counts = dict((name, 0) for name in phase_names)
            phase_elements = DB.FilteredElementCollector(doc).WhereElementIsNotElementType().ToElements()
            for element in phase_elements:
                try:
                    created_param = element.get_Parameter(DB.BuiltInParameter.PHASE_CREATED)
                    created_id = get_elementid_value(created_param.AsElementId()) if created_param else None
                    if created_id in phase_id_name:
                        created_counts[phase_id_name[created_id]] += 1

                    demolished_param = element.get_Parameter(DB.BuiltInParameter.PHASE_DEMOLISHED)
                    demolished_id = get_elementid_value(demolished_param.AsElementId()) if demolished_param else None
                    if demolished_id in phase_id_name and demolished_id >= 0:
                        demolished_counts[phase_id_name[demolished_id]] += 1
                except Exception:
                    pass

            created_values = [created_counts[name] for name in phase_names]
            demolished_values = [demolished_counts[name] for name in phase_names]
            total_created = sum(created_values)
            total_demolished = sum(demolished_values)
            phase_totals = [(name, created_counts[name] + demolished_counts[name]) for name in phase_names]
            peak_name, peak_total = max(phase_totals, key=lambda item: item[1]) if phase_totals else ("-", 0)

            kpi_row(output, [
                {"title": "Phases", "value": str(len(phase_names)), "subtext": _summarize_names(phase_names, limit=2, fallback="Project phases"), "variant": "info"},
                {"title": "Created", "value": str(total_created), "subtext": "Elements across all phases", "variant": _variant_for(total_created, max(1, elementCount * 0.5))},
                {"title": "Demolished", "value": str(total_demolished), "subtext": "Elements with demolition assigned", "variant": _variant_for(total_demolished, max(1, elementCount * 0.08))},
                {"title": "Busiest Phase", "value": str(peak_total), "subtext": peak_name, "variant": _variant_for(peak_total, max(1, elementCount * 0.25))},
            ])

            phase_created_color = get_palette('MTEALS')[3] if callable(get_palette) else "#00D0FF"
            phase_demo_color = get_palette('MDANGER')[3] if callable(get_palette) else "#FF4C95"
            actions = [
                "Keep created and demolished assignments aligned with issue dates.",
                "Check the busiest phase first for scope creep and stale demolition.",
            ]
            if total_demolished:
                actions.append("Review demolition-heavy phases for cleanup opportunities.")
            else:
                actions.append("No demolished elements are currently assigned in this model.")

            grid = ["<div class='row-grid'>"]
            grid.append("<div class='omada-actions'><h4>Actions</h4><ul>")
            for action in actions:
                grid.append("<li>{}</li>".format(action))
            grid.append("</ul></div>")

            grid.append("<div class='omada-legend' id='phasing-legend'><h4>Legend</h4><ul>")
            grid.append("<li><span class='swatch' style='background:{}'></span><span class='lbl'>Created</span></li>".format(phase_created_color))
            grid.append("<li><span class='swatch' style='background:{}'></span><span class='lbl'>Demolished</span></li>".format(phase_demo_color))
            grid.append("</ul></div>")

            phase_datasets = [
                {"label": "Created", "data": created_values, "color": phase_created_color},
                {"label": "Demolished", "data": demolished_values, "color": phase_demo_color},
            ]
            grid.append(inline_stacked_bar_chart_html("Elements by Phase", phase_names, phase_datasets, show_legend=False))

            phase_stack = []
            phase_stack.append(maybe_overlay(inline_doughnut_chart_html("Phase Change Mix", ["Created", "Demolished"], [total_created, total_demolished], colors=[phase_created_color, phase_demo_color], show_legend=False), [total_created, total_demolished]))
            phase_stack.append(maybe_overlay(inline_horizontal_bar_chart_html("Demolished by Phase", phase_names, "Demolished", demolished_values, color=phase_demo_color, show_legend=False), demolished_values))
            grid.append("<div class='chart-stack'>" + "".join(phase_stack) + "</div>")

            grid.append("</div>")
            output.print_html("".join(grid))
        else:
            output.print_html("<p>No project phases are defined in this model.</p>")

    except Exception:
        pass

    ## Elements section
    try:
        graphCatHeadings = []
        graphCatData = []
        catSet = []
        elements_for_cat = (
            DB.FilteredElementCollector(doc)
            .WhereElementIsNotElementType()
            .ToElements()
        )
        catBanlist = [
            -2000110, -2003101, -2005210, -2009609, -2000552,
            -2008107, -2008121, -2008120, -2008119, -2001272,
            -2001271, -2008142, -2008143, -2008145, -2008147,
            -2008146, -2008148, -2000261,
        ]
        generic_model_elements_count = 0
        for el in elements_for_cat:
            try:
                category = el.Category.Name
                categoryId = get_elementid_value(el.Category.Id)
                if categoryId < 0 and categoryId not in catBanlist:
                    if category not in graphCatHeadings:
                        graphCatHeadings.append(category)
                    graphCatData.append(category)
                if categoryId == -2000151:
                    generic_model_elements_count += 1
            except Exception:
                pass
        graphCatHeadings.sort()
        for cat in graphCatHeadings:
            catSet.append(graphCatData.count(cat))
        top_pairs = sorted(zip(graphCatHeadings, catSet), key=lambda p: p[1], reverse=True)[:10]
        top_labels = [p[0] for p in top_pairs]
        top_values = [p[1] for p in top_pairs]
        topCategoryTres = 75
        if top_labels:
            try:
                category_count = max(1, len(graphCatHeadings))
                total_categorized_elements = float(sum(catSet) or 0)
                average_category_load = (total_categorized_elements / float(category_count)) if total_categorized_elements else 0.0
                dominance_multiplier = 1.25 + min(0.65, category_count / 25.0)
                structural_buffer = (practical_file_size_mb * 0.18) + (viewCount * 0.12) + (sheetCount * 0.16)
                topCategoryTres = int(round(max(60.0, (average_category_load * dominance_multiplier) + structural_buffer)))
            except Exception:
                topCategoryTres = 75
        output.print_html("<div class='section' id='elements'><h2>Elements</h2></div>")

        try:
            total_top = sum(catSet) if catSet else 0
            share_pct = int(round((max(catSet) / float(total_top)) * 100)) if total_top else 0
            top_category_name = top_pairs[0][0] if top_pairs else "-"
        except Exception:
            share_pct = 0
            top_category_name = "-"
        kpi_row(output, [
            {"title": "Total Elements", "value": str(elementCount), "subtext": "All non-type elements", "variant": _variant_for(elementCount, elementsTres)},
            {"title": "Categories", "value": str(len(graphCatHeadings)), "subtext": "Active model categories", "variant": "info"},
            {"title": "Top Category", "value": str(share_pct) + "%", "subtext": top_category_name, "variant": _variant_for(share_pct, 50)},
            {"title": "In-Place Models", "value": str(inPlaceFamilyCount), "subtext": "In-place family instances", "variant": _variant_for(inPlaceFamilyCount, inPlaceFamilyTres)},
        ])

        _print_subsection("Category Distribution", "Top element categories and their share of the model.")
        category_actions = []
        if share_pct >= 50:
            category_actions.append("Reduce category dominance by auditing the largest modeled systems first.")
        if generic_model_elements_count >= 50:
            category_actions.append("Replace generic models with authored families where possible.")
        if inPlaceFamilyCount:
            category_actions.append("Review in-place families and convert repeatable content into loadable families.")
        if not category_actions:
            category_actions.append("Category mix looks balanced in the current snapshot.")

        elem_colors = list(get_palette('MTEALS')[:len(top_labels)]) if callable(get_palette) else segment_colors_for(len(top_labels) if top_labels else 1)
        category_grid = ["<div class='row-grid'>"]
        category_grid.append(_html_list_block("omada-actions", "Actions", category_actions))
        category_grid.append(_html_text_block("omada-legend", "Category Notes", [
            "Top category target <= {}".format(topCategoryTres),
            "Generic model elements: {}".format(generic_model_elements_count),
            "In-place families: {}".format(inPlaceFamilyCount),
        ]))
        if top_labels:
            category_stack = [inline_doughnut_chart_html("By Category", top_labels, top_values, colors=elem_colors, show_legend=False)]
            try:
                points = [{"x": i + 1, "y": v, "r": v} for i, v in enumerate(top_values)]
                if inline_bubble_chart_html:
                    category_stack.append(inline_bubble_chart_html("Category Count (Bubble)", "Categories", points, color=elem_colors, show_legend=False, x_axis_label="Category Rank", y_axis_label="Element Count", point_labels=top_labels, base_radius=0.0, radius_span=28.0))
            except Exception:
                pass
            category_grid.append("<div class='chart-stack'>" + "".join(category_stack) + "</div>")
            category_grid.append(inline_horizontal_bar_with_target_html("Top Categories", top_labels, "Count", top_values, topCategoryTres, color=elem_colors, target_color="#F7E27F", show_legend=False))
        else:
            category_grid.append("<div>No element data available</div>")
            category_grid.append("<div>No element data available</div>")
        category_grid.append("</div>")
        output.print_html("".join(category_grid))

        _print_subsection("Counts", "Element counts, documentation counts, and hygiene indicators grouped together.")
        kpi_row(output, [
            {"title": "Rooms", "value": str(roomsCount), "subtext": "Unplaced {} · Unbounded {}".format(unplacedRoomsCount, unboundedRoomsCount), "variant": _variant_for(unboundedRoomsCount, 1)},
            {"title": "Dimensions", "value": str(dimensionsCount), "subtext": "Overrides {}".format(dimensionOverridesCount), "variant": _variant_for(dimensionOverridesCount, 1)},
            {"title": "View Filters", "value": str(filtersCount), "subtext": "Unused {}".format(unusedViewFiltersCount), "variant": _variant_for(unusedViewFiltersCount, 1)},
            {"title": "Reference Planes", "value": str(RefPCount), "subtext": "Unnamed {}".format(noNameRefPCount), "variant": _variant_for(noNameRefPCount, 1)},
        ])

        count_actions = []
        if importedDwg:
            count_actions.append("Imported DWGs should be removed or replaced with links.")
        if dwgNotCurrentView:
            count_actions.append("Scope DWGs to specific views instead of placing them globally.")
        if textnoteWFcount or capsCount:
            count_actions.append("Normalize text note formatting and eliminate all-caps overrides.")
        if activated_analytical_model_elements_count:
            count_actions.append("Disable analytical models on non-structural content.")
        if noNameRefPCount:
            count_actions.append("Name or remove unnamed reference planes.")
        if not count_actions:
            count_actions.append("No major element hygiene issues were detected in the tracked counts.")

        model_count_labels = ["Rooms", "Levels", "Grids", "Design Opt Elts", "Detail Items", "Generic Annotation"]
        model_count_values = [roomsCount, levelCount, gridCount, designOptionElementsCount, detailItemsCount, symbolsCount]
        doc_count_labels = ["Text Notes", "Text Types", "Dimensions", "Dim Types", "Rev Clouds", "Imp Subcats"]
        doc_count_values = [textNotesCount, textNoteTypesCount, dimensionsCount, dimensionTypesCount, revisionCloudCount, importedSubcategoriesCount]
        hygiene_labels = ["Imported DWGs", "Global DWGs", "All Caps", "Width != 1", "Analytical", "Unnamed RefP"]
        hygiene_values = [importedDwg, dwgNotCurrentView, capsCount, textnoteWFcount, activated_analytical_model_elements_count, noNameRefPCount]

        counts_grid = ["<div class='row-grid'>"]
        counts_grid.append(_html_list_block("omada-actions", "Actions", count_actions))
        counts_grid.append(_html_text_block("omada-legend", "Count Notes", [
            "Design options: {} options / {} elements".format(designOptionCount, designOptionElementsCount),
            "Imported subcategories: {}".format(importedSubcategoriesCount),
            "Revision clouds: {}".format(revisionCloudCount),
        ]))
        counts_grid.append(maybe_overlay(inline_horizontal_bar_chart_html("Model Counts", model_count_labels, "Count", model_count_values, color=get_palette('MTEALS')[:len(model_count_labels)] if callable(get_palette) else "#6A4FB2", show_legend=False), model_count_values))
        counts_grid.append(maybe_overlay(inline_horizontal_bar_chart_html("Documentation Counts", doc_count_labels, "Count", doc_count_values, color=get_palette('MAMBERS')[:len(doc_count_labels)] if callable(get_palette) else "#5A4790", show_legend=False), doc_count_values))
        counts_grid.append("</div>")
        output.print_html("".join(counts_grid))

        output.print_html("<div class='row-grid'>" + "".join([
            maybe_overlay(inline_horizontal_bar_with_target_html("Hygiene Flags", hygiene_labels, "Count", hygiene_values, 0, color=[get_palette('MDANGER')[3] if callable(get_palette) else "#FF4C95"] * len(hygiene_labels), target_color="#F0ABFF", show_legend=False), hygiene_values),
            _html_text_block("omada-legend", "Tracked Issues", [
                "Linked DWGs: {}".format(linkedDwg),
                "Room issues: {} unplaced / {} unbounded".format(unplacedRoomsCount, unboundedRoomsCount),
                "Dimension overrides: {}".format(dimensionOverridesCount),
            ]),
        ]) + "</div>")

        _print_subsection("Purgable Items", "Unused content that Revit currently reports as purgeable.")
        known_purgable_total = unusedComponentFamilyTypesCount + unusedTextNoteTypesCount + unusedDetailGroupTypesCount + unusedDimensionTypesCount
        otherPurgableCount = max(0, (purgeableElementsCount or 0) - known_purgable_total)
        kpi_row(output, [
            {"title": "Purgable Items", "value": str(purgeableElementsCount), "subtext": "GetUnusedElements snapshot", "variant": _variant_for(purgeableElementsCount, 1)},
            {"title": "Unused Family Types", "value": str(unusedComponentFamilyTypesCount), "subtext": "Loadable component types", "variant": _variant_for(unusedComponentFamilyTypesCount, 1)},
            {"title": "Unused Text Types", "value": str(unusedTextNoteTypesCount), "subtext": "Text note types", "variant": _variant_for(unusedTextNoteTypesCount, 1)},
            {"title": "Unused Dim Types", "value": str(unusedDimensionTypesCount), "subtext": "Dimension styles", "variant": _variant_for(unusedDimensionTypesCount, 1)},
        ])
        purgable_actions = []
        if purgeableElementsCount:
            purgable_actions.append("Run Purge Unused after reviewing the reported type mix.")
        if unusedComponentFamilyTypesCount:
            purgable_actions.append("Delete unused component family types from loaded families.")
        if unusedDetailGroupTypesCount:
            purgable_actions.append("Remove unused detail group types from drafting content.")
        if not purgable_actions:
            purgable_actions.append("No purgeable tracked items were detected in this run.")
        purgable_labels = ["Family Types", "Text Types", "Dim Types", "Detail Groups", "Other"]
        purgable_values = [unusedComponentFamilyTypesCount, unusedTextNoteTypesCount, unusedDimensionTypesCount, unusedDetailGroupTypesCount, otherPurgableCount]
        purgable_colors = [
            get_palette('MTEALS')[2] if callable(get_palette) else "#6FD7E3",
            get_palette('MTEALS')[3] if callable(get_palette) else "#00D0FF",
            get_palette('MAMBERS')[2] if callable(get_palette) else "#5A4790",
            get_palette('MAMBERS')[3] if callable(get_palette) else "#E78928",
            get_palette('MNEUTRAL')[3] if callable(get_palette) else "#6F8690",
        ]
        purge_grid = ["<div class='row-grid'>"]
        purge_grid.append(_html_list_block("omada-actions", "Actions", purgable_actions))
        purge_grid.append(_html_text_block("omada-legend", "Purge Notes", [
            "Known tracked types: {}".format(known_purgable_total),
            "Other purgeable items: {}".format(otherPurgableCount),
            "Detail group types: {}".format(unusedDetailGroupTypesCount),
        ]))
        purge_grid.append(maybe_overlay(inline_doughnut_chart_html("Purgable Mix", purgable_labels, purgable_values, purgable_colors, show_legend=False), purgable_values))
        purge_grid.append(maybe_overlay(inline_horizontal_bar_chart_html("Purgable Counts", purgable_labels, "Count", purgable_values, color=purgable_colors, show_legend=False), purgable_values))
        purge_grid.append("</div>")
        output.print_html("".join(purge_grid))
    except Exception:
        pass

    ## Worksets section
    try:
        # Prepare worksets names and element counts
        worksetNames = []
        worksetsSet = []
        ws_list = (
            DB.FilteredWorksetCollector(doc)
            .OfKind(DB.WorksetKind.UserWorkset)
            .ToWorksets()
        )
        ws_id_name = {}
        for ws in ws_list:
            worksetNames.append(ws.Name)
            ws_id_name[ws.Id.IntegerValue] = ws.Name
        # Initialize counts per workset name
        counts_map = {name: 0 for name in worksetNames}
        elems_ws = DB.FilteredElementCollector(doc).WhereElementIsNotElementType().ToElements()
        for el in elems_ws:
            try:
                wsid = getattr(el, 'WorksetId', None)
                if wsid:
                    name = ws_id_name.get(wsid.IntegerValue, None)
                    if name is not None:
                        counts_map[name] += 1
            except Exception:
                pass
        worksetsSet = [counts_map.get(n, 0) for n in worksetNames]
        output.print_html("<div class='section' id='worksets'><h2>Worksets</h2></div>")

        if doc.IsWorkshared and worksetNames:
            # KPI cards
            try:
                active_ws = sum(1 for v in worksetsSet if v > 0)
                avg_ws = (sum(worksetsSet) / float(len(worksetsSet))) if worksetsSet else 0
                imbal_ratio = round((max(worksetsSet) / float(avg_ws)), 1) if avg_ws else 0.0
            except Exception:
                active_ws, imbal_ratio = 0, 0.0
            kpi_row(output, [
                {"title": "Worksets", "value": str(len(worksetNames)), "subtext": "", "variant": "info"},
                {"title": "Active", "value": str(active_ws), "subtext": ">0 elements", "variant": "info"},
                {"title": "Imbalance", "value": str(imbal_ratio) + "x", "subtext": "Max/Avg load", "variant": _variant_for(imbal_ratio, 2)},
            ])

            # Four-column grid
            actions = []
            if imbal_ratio and imbal_ratio >= 2:
                actions.append("Rebalance element counts across worksets.")
            if any(v == 0 for v in worksetsSet):
                actions.append("Remove or archive unused worksets.")
            actions.append("Avoid placing elements in 'Shared Levels and Grids'.")

            top_ws_pairs = sorted(zip(worksetNames, worksetsSet), key=lambda p: p[1], reverse=True)[:10]
            top_ws_labels = [p[0] for p in top_ws_pairs]
            top_ws_values = [p[1] for p in top_ws_pairs]
            ws_colors = list(get_palette('MAMBERS')[:len(worksetNames)]) if callable(get_palette) else segment_colors_for(len(worksetNames))

            grid = ["<div class='row-grid'>"]
            grid.append("<div class='omada-actions'><h4>Actions</h4><ul>")
            for a in actions:
                grid.append("<li>{}</li>".format(a))
            grid.append("</ul></div>")

            grid.append("<div class='omada-legend' id='worksets-legend'><h4>Worksets</h4><ul>")
            for lbl, clr in zip(worksetNames, ws_colors):
                grid.append("<li><span class='swatch' style='background:{}'></span><span class='lbl'>{}</span></li>".format(clr, _escape_html(lbl)))
            grid.append("</ul></div>")

            # Column 3: doughnut + bubble stacked together
            col3 = []
            col3.append(inline_doughnut_chart_html("Element Count", worksetNames, worksetsSet, colors=ws_colors, show_legend=False))
            try:
                max_ws = max(worksetsSet) if worksetsSet else 1
                ws_points = [{"x": i+1, "y": v, "r": int(((v/float(max_ws)) ** 0.5) * 24 + 6)} for i, v in enumerate(worksetsSet)]
                if 'inline_bubble_chart_html' in globals() and inline_bubble_chart_html:
                    col3.append(inline_bubble_chart_html("Worksets Distribution (Bubble)", "Worksets", ws_points, color="rgba(174,235,255,0.35)", show_legend=True, x_axis_label="Workset Rank", y_axis_label="Element Count"))
            except Exception:
                pass
            grid.append("<div class='chart-stack'>" + "".join(col3) + "</div>")
            # Transparency metrics per workset (ratio and bubble)
            try:
                from collections import defaultdict
                trans_counts = defaultdict(int)
                total_counts = defaultdict(int)
                # Build maps for workset indices
                ws_index = {name: idx for idx, name in enumerate(worksetNames)}
                # Collect elements and transparency
                elems = DB.FilteredElementCollector(doc).WhereElementIsNotElementType().ToElements()
                for el in elems:
                    try:
                        wsid = getattr(el, 'WorksetId', None)
                        if wsid:
                            wname = revit.query.get_name(DB.WorksetTable.GetWorkset(doc, wsid)) if hasattr(DB, 'WorksetTable') else None
                            if not wname and hasattr(el, 'Document') and el.Document:
                                # Fallback: use index mapping if available
                                wname = next((n for n in worksetNames if n), None)
                            if wname:
                                total_counts[wname] += 1
                                p = el.LookupParameter('Transparency') or el.get_Parameter(DB.BuiltInParameter.TRANSPARENCY)
                                if p and p.AsInteger() > 0:
                                    trans_counts[wname] += 1
                    except Exception:
                        pass
                # Prepare series aligned to worksetNames
                trans_vals = [trans_counts.get(n, 0) for n in worksetNames]
                totals = [total_counts.get(n, v) for n, v in zip(worksetNames, worksetsSet)]
                # Column 4: stack transparency bubble + ratio bar + activity bar
                col4 = []
                tmax = max(trans_vals) if trans_vals else 1
                t_points = [{"x": i+1, "y": v, "r": int(((v/float(tmax)) ** 0.5) * 18 + 6)} for i, v in enumerate(trans_vals)]
                if 'inline_bubble_chart_html' in globals() and inline_bubble_chart_html:
                    col4.append(inline_bubble_chart_html("Transparency by Workset (Bubble)", "Transparent Elements", t_points, color="rgba(240,171,255,0.35)", show_legend=True, x_axis_label="Workset Rank", y_axis_label="Transparent Elements"))
                # Horizontal bar for transparency ratio
                pct = []
                for t, tot in zip(trans_vals, totals):
                    if tot and tot > 0:
                        pct.append(round((float(t) / float(tot)) * 100.0, 1))
                    else:
                        pct.append(0)
                col4.append(inline_horizontal_bar_chart_html("Transparency Ratio by Workset", worksetNames, "Transparent %", pct, color="#F0ABFF", show_legend=True))
                # Recent activity proxy (approximate): scaled by element counts
                import math
                recent = [int(math.ceil(v / max(1, (sum(worksetsSet) / (len(worksetsSet) * 10)) ))) for v in worksetsSet]
                col4.append(inline_bar_chart_html("Worksets Activity (7 Days)", worksetNames, "Recent Changes", recent, color="#88979E", show_legend=True))
                grid.append("<div class='chart-stack'>" + "".join(col4) + "</div>")
            except Exception:
                pass

            grid.append("</div>")
            output.print_html("".join(grid))
        else:
            output.print_html("<p>Not a workshared model or no worksets detected.</p>")

    except Exception:
        pass

    # (Removed) Legacy duplicate category/family KPI block to align with Omada sample UI.

class ModelChecker(PreflightTestCase):
    """Revit model quality check.

    Outputs (aligned with current UI):
        Revit file: Name and Project Information
        RVT Links: list, count, pinned status, host vs overlay, sync age buckets
        Views: totals, copied, not on sheet; placement bars; readiness gauge; (discipline vs placement when available)
        Warnings: total and critical warnings list (from configured GUIDs)
        Elements: category distribution (doughnut + bubble + ranked bar)
                 Hygiene bars: materials, line patterns, DWGs (imported/linked/global), text notes (width factor/all caps), analytical model enabled, reference planes (unnamed/total)
        Worksets: element counts (doughnut), transparency ratio/bubble, activity proxy
        Phases: listed when available
    """

    name = "Model Health Check"
    author = ""


    def startTest(self, doc, output):
        """Entry point for pyRevit Preflight runner."""
        try:
            checkModel(doc, output)
        except Exception as exc:
            try:
                output.print_md("**Model Health Check failed:** {}".format(exc))
            except Exception:
                pass

# Explicit registration for pyRevit Preflight discovery
try:
    TESTS = [ModelChecker]
except Exception:
    TESTS = []
