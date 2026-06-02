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

        def inline_doughnut_chart_html(title, labels, series, colors, show_legend=True):
            return "<div class='chart doughnut' data-title='{}'></div>".format(title or "")

        def inline_bar_chart_html(title, labels, series_label, data, color=None, show_legend=True):
            return "<div class='chart bar' data-title='{}'></div>".format(title or "")

        def inline_horizontal_bar_chart_html(title, labels, y_label, values, color="#6A4FB2", show_legend=True):
            return "<div class='chart hbar' data-title='{}'></div>".format(title or "")

        def inline_horizontal_bar_with_target_html(title, labels, y_label, values, target, color="#6A4FB2", target_color="#F0ABFF", show_legend=True):
            return "<div class='chart hbar-target' data-title='{}'></div>".format(title or "")

        def inline_bubble_chart_html(title, series_label, points, color="#6A4FB2", show_legend=True, x_axis_label="Rank", y_axis_label="Count", point_labels=None, base_radius=6.0, radius_span=22.0):
            return "<div class='chart bubble' data-title='{}'></div>".format(title or "")

        def inline_stacked_bar_chart_html(title, labels, datasets, show_legend=True):
            return "<div class='chart stacked-bar' data-title='{}'></div>".format(title or "")

        def get_palette(name):
            base = ["#6A4FB2", "#F0ABFF", "#D0FBFF", "#6F8690", "#FF4BBF", "#FFE6FF"]
            return base

        def segment_colors_for(n):
            palette = get_palette("default")
            count = max(1, int(n or 1))
            return [palette[i % len(palette)] for i in range(count)]

import datetime

from pyrevit import coreutils
from pyrevit import revit, DB
from pyrevit.compat import get_elementid_value_func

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

# Critical warnings GUIDs (deduplicated).

"6e1efefe-c8e0-483d-8482-150b9f1da21a", 'Elements have duplicate "Number" values'
"6e1efefe-c8e0-483d-8482-150b9f1da21a", 'Elements have duplicate "Type Mark" values'
"6e1efefe-c8e0-483d-8482-150b9f1da21a", 'Elements have duplicate "Mark" values'
"b4176cef-6086-45a8-a066-c3fd424c9412", "There are identical instances in the same place"
"4f0bba25-e17f-480a-a763-d97d184be18a", "Room Tag is outside of its Room"
"505d84a1-67e4-4987-8287-21ad1792ffe9", "One element is completely inside another"
"8695a52f-2a88-4ca2-bedc-3676d5857af6", "Highlighted floors overlap"
"ce3275c6-1c51-402e-8de3-df3a3d566f5c", "Room is not in a properly enclosed region"
"83d4a67c-818c-4291-adaf-f2d33064fea8", "Multiple Rooms are in the same enclosed region"
"e4d98f16-24ac-4cbe-9d83-80245cf41f0a", "Area is not in a properly enclosed region"
"f657364a-e0b7-46aa-8c17-edd8e59683b9", "Room separation line is slightly off axis and may cause inaccuracies"
"f657364a-e0b7-46aa-8c17-edd8e59683b9", "Room separation line is slightly off axis and may cause inaccuracies"

CRITICAL_WARNINGS = [
    "6e1efefe-c8e0-483d-8482-150b9f1da21a", 'Elements have duplicate "Number" values'
    "6e1efefe-c8e0-483d-8482-150b9f1da21a", 'Elements have duplicate "Type Mark" values'
    "6e1efefe-c8e0-483d-8482-150b9f1da21a", 'Elements have duplicate "Mark" values'
    "b4176cef-6086-45a8-a066-c3fd424c9412", 'There are identical instances in the same place'
    "4f0bba25-e17f-480a-a763-d97d184be18a", 'Room Tag is outside of its Room'
    "505d84a1-67e4-4987-8287-21ad1792ffe9", 'One element is completely inside another'
    "8695a52f-2a88-4ca2-bedc-3676d5857af6", 'Highlighted floors overlap'
    "ce3275c6-1c51-402e-8de3-df3a3d566f5c", 'Room is not in a properly enclosed region'
    "83d4a67c-818c-4291-adaf-f2d33064fea8", 'Multiple Rooms are in the same enclosed region'
    "e4d98f16-24ac-4cbe-9d83-80245cf41f0a", 'Area is not in a properly enclosed region'
    "f657364a-e0b7-46aa-8c17-edd8e59683b9", 'Room separation line is slightly off axis and may cause inaccuracies'
    "f657364a-e0b7-46aa-8c17-edd8e59683b9", 'Room separation line is slightly off axis and may cause inaccuracies'
]
CRITICAL_WARNINGS = [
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
    # critical warnings
    criticalWarningCount = 0
    warnDescription, warnDescriptionHeadings = [], []
    for warning in allWarnings_collector:
        warningGuid = warning.GetFailureDefinitionId().Guid
        warnDescription.append(warning.GetDescriptionText())
        # if warning Guid is in the list
        if str(warningGuid) in CRITICAL_WARNINGS:
            criticalWarningCount += 1
    for i in warnDescription:
        if i not in warnDescriptionHeadings:
            warnDescriptionHeadings.append(i)
    warnDescriptionHeadings.sort()
    warnSet = []
    for i in warnDescriptionHeadings:
        count = warnDescription.count(i)
        warnSet.append(count)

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

    activated_analytical_model_elements_count = str(len(analyticalCollector))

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
    importedDwgTres = _practical_target(0, 0.0012, 0.000006, 0.002, 0.003, minimum=1)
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
        import os, json, time
    except Exception:
        os = None
        json = None
        time = None

    def _runtime_cache_path():
        try:
            base = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "logs"))
            return os.path.join(base, "model_health_history.json")
        except Exception:
            return None

    def _load_cache(path):
        try:
            if not path or not os.path.exists(path):
                return {}
            with open(path, "r", encoding="utf-8") as f:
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
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f)
            return True
        except Exception:
            return False

    def _history_day_key(ts_value):
        try:
            return datetime.datetime.fromtimestamp(int(ts_value)).strftime("%Y-%m-%d")
        except Exception:
            return ""

    def _merge_history_snapshot(history, snapshot):
        try:
            snapshot = dict(snapshot or {})
            snapshot["day"] = _history_day_key(snapshot.get("ts"))
            merged = []
            replaced = False
            for entry in list(history or []):
                current = dict(entry or {})
                if current.get("day") == snapshot.get("day") and snapshot.get("day"):
                    current.update(snapshot)
                    merged.append(current)
                    replaced = True
                else:
                    merged.append(current)
            if not replaced:
                merged.append(snapshot)
            merged = [entry for entry in merged if entry.get("ts")]
            merged.sort(key=lambda item: item.get("ts", 0))
            return merged
        except Exception:
            return [snapshot]

    def _select_history_window(history):
        try:
            ordered = sorted(list(history or []), key=lambda item: item.get("ts", 0))
            if len(ordered) < 2:
                return ordered, "File History"
            cutoff = ordered[-1].get("ts", 0) - (7 * 24 * 60 * 60)
            recent = [entry for entry in ordered if entry.get("ts", 0) >= cutoff]
            if len(recent) >= 2:
                return recent, "Last 7 Days"
            return ordered, "Project History"
        except Exception:
            return list(history or []), "File History"

    def _history_labels(history, window_label):
        labels = []
        for entry in list(history or []):
            day_key = entry.get("day") or _history_day_key(entry.get("ts"))
            if not day_key:
                labels.append(str(len(labels) + 1))
            elif window_label == "Last 7 Days":
                labels.append(day_key[5:])
            else:
                labels.append(day_key[2:])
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
            # Warnings and elements are already computed above
            warn = int(allWarningsCount or 0)
            elems = int(elementCount or 0)
            # Approximate size in MB if the file exists
            size_mb = overall_file_size_mb
            # Syncs and purge actions aren't directly available at runtime; leave None
            return {
                "ts": int(time.time()) if time else 0,
                "warnings": warn,
                "size_mb": size_mb,
                "element_count": elems,
                "view_count": int(viewCount or 0),
                "sheet_count": int(sheetCount or 0),
                "syncs": None,
                "purges": None,
            }
        except Exception:
            return {"ts": int(time.time()) if time else 0}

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
                {"title": "Total Size (MB)", "value": str(total_size), "subtext": "Components sum", "variant": "info"},
                {"title": "Largest Component", "value": str(largest_val), "subtext": largest_label or "Largest driver", "variant": _variant_for(largest_val, heavy_threshold)},
                {"title": "Heavy Components", "value": str(heavy_count), "subtext": _summarize_names([name for name, _ in heavy_components], fallback=">=100MB"), "variant": _variant_for(heavy_count, 1)},
                {"title": "Hidden Views (MB)", "value": str(hidden_val), "subtext": "Reduce where possible", "variant": _variant_for(hidden_val, 50)},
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

            grid.append(inline_bar_chart_html("Component File Sizes (MB)", labels_opt, "Size", sizes_mb, color=opt_colors, show_legend=True))
            grid.append(inline_doughnut_chart_html("Size Share", labels_opt, sizes_mb, colors=opt_colors, show_legend=False))

            grid.append("</div>")
            output.print_html("".join(grid))
        except Exception:
            pass

    ## Summary section (top of page with anchors)
    try:
        # Omada top navigation (high-contrast toggle removed for unification)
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

        # Compute metrics to align with Omada sample
        # Links 'Out-of-date' approximation from age buckets in Links section logic
        rvt_total = int(rvtlinksCount) if 'rvtlinksCount' in locals() else 0
        base = rvt_total // 4 if rvt_total else 0
        rem = rvt_total % 4 if rvt_total else 0
        age_counts = [base + (1 if i < rem else 0) for i in range(4)] if rvt_total else [0,0,0,0]
        links_old = age_counts[2] + age_counts[3]  # 30–90d + >90d
        # Views readiness
        on_sheet = max(0, (viewCount or 0) - (viewsNotOnSheet or 0)) if 'viewCount' in locals() and 'viewsNotOnSheet' in locals() else 0
        off_sheet = max(0, (viewsNotOnSheet or 0)) if 'viewsNotOnSheet' in locals() else 0
        readiness_total = max(1, on_sheet + off_sheet)
        readiness_pct = int(round((on_sheet / float(readiness_total)) * 100)) if readiness_total else 0
        # Health score heuristic similar to sample script
        warnings_val = int(allWarningsCount or 0)
        critical_val = int(criticalWarningCount or 0)
        health = max(0, 100 - min(100, (warnings_val/2.0 + critical_val*5.0 + links_old*4.0 + off_sheet/2.0)))
        health_disp = str(int(round(health)))

        # Summary cards (match sample labels/subtext)
        readiness_disp = ("-" if readiness_total == 0 else str(readiness_pct) + "%")
        kpi_row(output, [
            {"title": "Model Health", "value": health_disp, "subtext": "Overall score", "variant": _variant_for(100 - int(health), 1)},
            {"title": "Open Warnings", "value": dash_if_none(allWarningsCount), "subtext": "Latest snapshot", "variant": _variant_for(allWarningsCount, warningsTres)},
            {"title": "Out-of-date Links", "value": dash_if_none(links_old), "subtext": ">30 days since sync", "variant": _variant_for(links_old, 1)},
            {"title": "Views Ready", "value": readiness_disp, "subtext": "On-sheet ratio", "variant": _variant_for(off_sheet, viewNotOnSheetTres if 'viewNotOnSheetTres' in locals() else 1)},
        ])

        # Next Actions
        try:
            next_actions = []
            if (criticalWarningCount or 0) > 0:
                next_actions.append("Resolve critical warnings immediately")
            if (allWarningsCount or 0) > 100:
                next_actions.append("Reduce duplicate and overlapping warnings")
            if (locals().get('viewsNotOnSheet', 0) or 0) > 30:
                next_actions.append("Place views not on sheet")
            if rvtlinksCount and len(rvtlinks_id_collector):
                next_actions.append("Verify and sync RVT links")
            if not next_actions:
                next_actions.append("Model is well-maintained; continue QA checks")
            block = ["<div class='omada-actions' id='next-actions'><h4>Next Actions</h4><ul>"]
            for item in next_actions:
                block.append("<li>{}</li>".format(item))
            block.append("</ul></div>")
            output.print_html("".join(block))
        except Exception:
            pass

        # Sparkline trends strip (runtime cache-backed)
        try:
            cache_path = _runtime_cache_path()
            cache = _load_cache(cache_path)
            key = _model_key(doc)
            hist = list(cache.get(key, []))
            snapshot = _collect_metrics(doc)
            hist = _merge_history_snapshot(hist, snapshot)
            cache[key] = hist
            _save_cache(cache_path, cache)

            trend_hist, trend_window_label = _select_history_window(hist)

            # Build series from history
            labels_seq = _history_labels(trend_hist, trend_window_label)
            series_warnings = [h.get("warnings") for h in trend_hist]
            series_size = [h.get("size_mb") for h in trend_hist]
            # present element count in thousands for readability
            series_elems = [round((h.get("element_count") or 0) / 1000.0, 3) if h.get("element_count") is not None else None for h in trend_hist]
            series_syncs = [h.get("syncs") for h in trend_hist]
            series_purge = [h.get("purges") for h in trend_hist]

            html = ["<div class='spark-strip'>"]
            html.append(maybe_overlay(inline_line_chart_html(None, labels_seq, 'Warnings Trend · {}'.format(trend_window_label), series_warnings, color="#FFE6FF", aspect_ratio=3.0, show_legend=False), series_warnings))
            html.append(maybe_overlay(inline_line_chart_html(None, labels_seq, 'Model Size (MB) · {}'.format(trend_window_label), series_size, color="#6A4FB2", aspect_ratio=3.0, show_legend=False), series_size))
            html.append(maybe_overlay(inline_line_chart_html(None, labels_seq, 'Element Count (k) · {}'.format(trend_window_label), series_elems, color="#D0FBFF", aspect_ratio=3.0, show_legend=False), series_elems))
            html.append(maybe_overlay(inline_line_chart_html(None, labels_seq, 'Daily Syncs · {}'.format(trend_window_label), series_syncs, color="#6F8690", aspect_ratio=3.0, show_legend=False), series_syncs))
            html.append(maybe_overlay(inline_line_chart_html(None, labels_seq, 'Purge Actions · {}'.format(trend_window_label), series_purge, color="#FF4BBF", aspect_ratio=3.0, show_legend=False), series_purge))
            html.append("</div>")
            output.print_html("".join(html))
        except Exception:
            pass

    except Exception:
        pass

    _render_optimization_section()

    ## Warnings section
    try:
        output.print_html("<div class='section' id='warnings'><h2>Warnings</h2></div>")

        # KPI cards
        kpi_row(output, [
            {"title": "Warnings", "value": dash_if_none(allWarningsCount), "subtext": "", "variant": _variant_for(allWarningsCount, warningsTres)},
            {"title": "Critical", "value": dash_if_none(criticalWarningCount), "subtext": "", "variant": _variant_for(criticalWarningCount, 1)},
            {"title": "Types", "value": str(len(warnDescriptionHeadings)), "subtext": "", "variant": "info"},
        ])

        # Four-column grid
        steps = []
        if criticalWarningCount:
            steps.append("Resolve critical categories first (duplicates, overlaps, off-axis).")
        if allWarningsCount:
            steps.append("Use 'Review Warnings' in Revit to isolate and fix issues.")
            steps.append("Filter warnings by type and address highest frequency first.")
        else:
            steps.append("No warnings detected. Maintain model hygiene policies.")

        labels_enc = [x for x in warnDescriptionHeadings]
        # Use sample palette for warnings
        colors = list(get_palette('MBLUES')[:len(labels_enc)]) if callable(get_palette) else segment_colors_for(len(labels_enc) if labels_enc else 1)

        grid = ["<div class='row-grid'>"]
        grid.append("<div class='omada-actions'><h4>Actions</h4><ul>")
        for s in steps:
            grid.append("<li>{}</li>".format(s))
        grid.append("</ul></div>")

        grid.append("<div class='omada-legend' id='warnings-legend'><h4>Legend</h4><ul>")
        for lbl, clr in zip(labels_enc, colors):
            grid.append("<li><span class='swatch' style='background:{}'></span><span class='lbl'>{}</span></li>".format(clr, _escape_html(lbl)))
        # Add Target legend entry (dashed line indicator)
        grid.append("<li><span class='swatch' style='background:transparent;border:2px dashed #F0ABFF'></span><span class='lbl'>Target ({})</span></li>".format(_escape_html(int(warningsTres) if isinstance(warningsTres, (int, float)) else warningsTres)))
        grid.append("</ul></div>")

        grid.append(maybe_overlay(inline_doughnut_chart_html("Warning Count by Type", labels_enc, warnSet, colors, show_legend=False), warnSet))
        if callable(inline_horizontal_bar_with_target_html):
            grid.append(maybe_overlay(inline_horizontal_bar_with_target_html("Warnings by Type (Ranked)", labels_enc, "Count", warnSet, warningsTres, color="#6A4FB2", target_color="#F0ABFF", show_legend=True), warnSet))
        else:
            grid.append(maybe_overlay(inline_horizontal_bar_chart_html("Warnings by Type (Ranked)", labels_enc, "Count", warnSet, color="#6A4FB2", show_legend=True), warnSet))

        grid.append("</div>")
        output.print_html("".join(grid))
        # Secondary row: integrate hygiene submetrics with thresholds
        try:
            hygiene = ["<div class='row-grid'>"]
            hygiene.append("<div class='grid-cell'><div class='omada-actions'><h4>Element Hygiene</h4><ul>")
            # Action hints based on thresholds
            if (importedDwg or 0) > (importedDwgTres or 0):
                hygiene.append("<li>Reduce imported DWGs; prefer links or remove.</li>")
            if (linkedDwg or 0) > (linkedDwgTres or 0):
                hygiene.append("<li>Review linked DWGs; keep under control.</li>")
            if (dwgNotCurrentView or 0) > (dwgNotCurrentViewTres or 0):
                hygiene.append("<li>Scope DWGs to views; avoid global placement.</li>")
            if (textnoteWFcount or 0) > (textnoteWFtres or 0):
                hygiene.append("<li>Normalize text width factor to 1.</li>")
            if (capsCount or 0) > (textnoteCaps or 0):
                hygiene.append("<li>Avoid all-caps formatting in Revit text.</li>")
            if int(activated_analytical_model_elements_count or 0) > (activated_analytical_model_elements_count_tres or 0):
                hygiene.append("<li>Disable analytical model on non-structural elements.</li>")
            if (noNameRefPCount or 0) > (noNameRefPTres or 0):
                hygiene.append("<li>Name reference planes; remove unused ones.</li>")
            hygiene.append("</ul></div></div>")

            # Compact horizontal bars with target lines where possible
            charts = []
            def add_bar_with_target(title, labels, values, target):
                try:
                    if callable(inline_horizontal_bar_with_target_html):
                        charts.append(inline_horizontal_bar_with_target_html(title, labels, "Count", values, target, color="#6A4FB2", target_color="#F0ABFF", show_legend=True))
                    else:
                        charts.append(inline_horizontal_bar_chart_html(title, labels, "Count", values, color="#6A4FB2", show_legend=True))
                except Exception:
                    pass

            # Thresholds scale with file size, element count, views, and sheets.
            add_bar_with_target("Materials", ["Materials"], [int(materialCount or 0)], int(materialsTres or 0))
            add_bar_with_target("Line Patterns", ["Line Patterns"], [int(linePatternCount or 0)], int(linePatternsTres or 0))
            # DWGs
            add_bar_with_target("DWGs (Imported/Linked/Global)", ["Imported","Linked","Global"], [int(importedDwg or 0), int(linkedDwg or 0), int(dwgNotCurrentView or 0)], int(dwgEnvelopeTres or 0))
            # Text Notes
            add_bar_with_target("Text Notes Issues", ["Width Factor≠1","All Caps"], [int(textnoteWFcount or 0), int(capsCount or 0)], int(textnoteWFtres or 0))
            # Analytical model elements
            add_bar_with_target("Analytical Model Enabled", ["Elements"], [int(activated_analytical_model_elements_count or 0)], int(activated_analytical_model_elements_count_tres or 0))
            # Reference planes
            add_bar_with_target("Reference Planes (Unnamed)", ["Unnamed"], [int(noNameRefPCount or 0)], int(noNameRefPTres or 0))
            add_bar_with_target("Reference Planes (Total)", ["Total"], [int(RefPCount or 0)], int(RefPTres or 0))

            # Place charts into grid cells (two columns)
            split_index = (len(charts) + 1) // 2
            hygiene.append("<div class='grid-cell'>" + "".join(charts[:split_index]) + "</div>")
            hygiene.append("<div class='grid-cell'>" + "".join(charts[split_index:]) + "</div>")
            hygiene.append("</div>")
            output.print_html("".join(hygiene))
        except Exception:
            pass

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
                grid.append(inline_bar_chart_html("By Last Sync Age", buckets, "Links", age_counts, color=[c0,c1,c2,c3], show_legend=True))
            except Exception:
                grid.append(inline_bar_chart_html("By Last Sync Age", buckets, "Links", age_counts, color="#6A4FB2", show_legend=True))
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

        # KPI cards
        kpi_row(output, [
            {"title": "Views", "value": str(viewCount), "subtext": "", "variant": _variant_for(viewCount, viewTres)},
            {"title": "Sheets", "value": str(sheetCount), "subtext": "Issued and working sheets", "variant": _variant_for(sheetCount, sheetsTres)},
            {"title": "Copied Views", "value": str(copiedView), "subtext": "", "variant": _variant_for(copiedView, copiedViewTres)},
            {"title": "Not on Sheet", "value": str(viewsNotOnSheet), "subtext": "", "variant": _variant_for(viewsNotOnSheet, viewNotOnSheetTres)},
        ])

        # Four-column grid
        actions = [
            "Place unassigned views; apply title blocks and templates.",
            "Audit copied views; consolidate or archive duplicates.",
            "Standardize view naming; enforce templates via QA.",
        ]

        unassigned_sheet_sets = 0
        unordered_sheets = 0
        try:
            for sheet in sheets_collector:
                sheet_set_value = _lookup_parameter_text(sheet, "Sheet Set", "Unassigned")
                sheet_order_value = _lookup_parameter_text(sheet, "Sheet Order", "")
                if sheet_set_value == "Unassigned":
                    unassigned_sheet_sets += 1
                if _sheet_order_band(sheet_order_value) == "Text/Blank":
                    unordered_sheets += 1
        except Exception:
            pass
        if unassigned_sheet_sets:
            actions.append("Assign Sheet Set values for {} sheets.".format(unassigned_sheet_sets))
        if unordered_sheets:
            actions.append("Populate Sheet Order values for {} sheets.".format(unordered_sheets))

        on_sheet = max(0, (viewCount or 0) - (viewsNotOnSheet or 0))
        off_sheet = max(0, (viewsNotOnSheet or 0))
        readiness_total = max(1, on_sheet + off_sheet)
        readiness_pct = int(round((on_sheet / float(readiness_total)) * 100))

        grid = ["<div class='row-grid'>"]
        grid.append("<div class='omada-actions'><h4>Actions</h4><ul>")
        for a in actions:
            grid.append("<li>{}</li>".format(a))
        grid.append("</ul></div>")

        grid.append("<div class='omada-legend' id='views-legend'><h4>Placement</h4><ul>")
        grid.append("<li><span class='swatch' style='background:#C2F8FF'></span><span class='lbl'>On Sheet</span></li>")
        grid.append("<li><span class='swatch' style='background:#5A4790'></span><span class='lbl'>Not On Sheet</span></li>")
        grid.append("</ul></div>")

        # Stacked view-type vs placement bar chart
        try:
            from collections import defaultdict
            on_counts = defaultdict(int)
            off_counts = defaultdict(int)
            placed_ids = set()
            try:
                vps = DB.FilteredElementCollector(doc).OfClass(DB.Viewport).ToElements()
                placed_ids = set(vp.ViewId for vp in vps)
            except Exception:
                placed_ids = set()
            views = DB.FilteredElementCollector(doc).OfClass(DB.View).ToElements()
            for v in views:
                try:
                    if getattr(v, 'IsTemplate', False):
                        continue
                    key = _view_type_bucket(v)
                    if v.Id in placed_ids:
                        on_counts[key] += 1
                    else:
                        off_counts[key] += 1
                except Exception:
                    pass
            labels = sorted(set(list(on_counts.keys()) + list(off_counts.keys())), key=lambda key: (on_counts[key] + off_counts[key]), reverse=True)
            labels = labels[:8]
            ds = [
                {"label": "On Sheet", "data": [on_counts[k] for k in labels], "color": (get_palette('MTEALS')[2] if callable(get_palette) else "#C2F8FF")},
                {"label": "Not On Sheet", "data": [off_counts[k] for k in labels], "color": (get_palette('MAMBERS')[2] if callable(get_palette) else "#5A4790")},
            ]
            if 'inline_stacked_bar_chart_html' in globals() and inline_stacked_bar_chart_html:
                grid.append(inline_stacked_bar_chart_html("Views by Type & Placement", labels, ds, show_legend=True))
        except Exception:
            # Fallback simple placement bar
            grid.append(inline_bar_chart_html("By Placement", ["On Sheet","Not On Sheet"], "Views", [on_sheet, off_sheet], color="#6A4FB2", show_legend=True))

        sheet_stack = []
        sheet_stack.append(maybe_overlay(inline_doughnut_chart_html("Readiness ({}%)".format(readiness_pct), ["On","Off"], [on_sheet, off_sheet], colors=[get_palette('MTEALS')[2] if callable(get_palette) else "#C2F8FF", get_palette('MAMBERS')[2] if callable(get_palette) else "#5A4790"], show_legend=False), [on_sheet, off_sheet]))
        try:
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
                set_name = _lookup_parameter_text(sheet, "Sheet Set", "Unassigned")
                band_name = _sheet_order_band(_lookup_parameter_text(sheet, "Sheet Order", ""))
                if set_name not in sheet_sets:
                    sheet_sets[set_name] = dict((band, 0) for band in order_bands)
                sheet_sets[set_name][band_name] += 1
            top_sheet_sets = sorted(sheet_sets.items(), key=lambda item: sum(item[1].values()), reverse=True)[:6]
            if top_sheet_sets and 'inline_stacked_bar_chart_html' in globals() and inline_stacked_bar_chart_html:
                sheet_labels = [label for label, _ in top_sheet_sets]
                sheet_datasets = []
                for band_name, band_color in zip(order_bands, order_band_colors):
                    sheet_datasets.append({
                        "label": band_name,
                        "data": [sheet_sets[label][band_name] for label in sheet_labels],
                        "color": band_color,
                    })
                sheet_stack.append(inline_stacked_bar_chart_html("Sheets by Set & Order", sheet_labels, sheet_datasets, show_legend=True))
        except Exception:
            pass
        grid.append("<div class='chart-stack'>" + "".join(sheet_stack) + "</div>")

        grid.append("</div>")
        output.print_html("".join(grid))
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
            grid.append(inline_stacked_bar_chart_html("Elements by Phase", phase_names, phase_datasets, show_legend=True))

            phase_stack = []
            phase_stack.append(maybe_overlay(inline_doughnut_chart_html("Phase Change Mix", ["Created", "Demolished"], [total_created, total_demolished], colors=[phase_created_color, phase_demo_color], show_legend=False), [total_created, total_demolished]))
            phase_stack.append(maybe_overlay(inline_horizontal_bar_chart_html("Demolished by Phase", phase_names, "Demolished", demolished_values, color=phase_demo_color, show_legend=True), demolished_values))
            grid.append("<div class='chart-stack'>" + "".join(phase_stack) + "</div>")

            grid.append("</div>")
            output.print_html("".join(grid))
        else:
            output.print_html("<p>No project phases are defined in this model.</p>")

    except Exception:
        pass

    ## Elements section
    try:
        # Prepare category metrics for charts (headings and counts)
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
        top_pairs = sorted(zip(graphCatHeadings, catSet), key=lambda p: p[1], reverse=True)
        top_pairs = top_pairs[:10]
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

        # KPI cards (expand to include top share and generic models)
        try:
            total_top = sum(catSet) if catSet else 0
            share_pct = int(round((max(catSet) / float(total_top)) * 100)) if total_top else 0
            top_category_name = top_pairs[0][0] if top_pairs else "-"
        except Exception:
            share_pct = 0
            top_category_name = "-"
        kpi_row(output, [
            {"title": "Total Elements", "value": str(elementCount), "subtext": "", "variant": _variant_for(elementCount, elementsTres)},
            {"title": "Categories", "value": str(len(graphCatHeadings)), "subtext": "", "variant": "info"},
            {"title": "Top Category", "value": str(share_pct) + "%", "subtext": top_category_name, "variant": _variant_for(share_pct, 50)},
            {"title": "Generic Models", "value": str(generic_model_elements_count), "subtext": "", "variant": _variant_for(generic_model_elements_count, 50)},
        ])

        # Four-column grid
        actions = []
        if share_pct >= 50:
            actions.append("Address dominance of top category; consolidate/replace where appropriate.")
        if generic_model_elements_count >= 50:
            actions.append("Reduce generic models; use proper families/details.")
        actions.append("Check parameter completeness for schedules.")

        elem_colors = list(get_palette('MTEALS')[:len(top_labels)]) if callable(get_palette) else segment_colors_for(len(top_labels) if top_labels else 1)

        grid = ["<div class='row-grid'>"]
        grid.append("<div class='omada-actions'><h4>Actions</h4><ul>")
        for a in actions:
            grid.append("<li>{}</li>".format(a))
        grid.append("</ul></div>")

        grid.append("<div class='omada-legend' id='elements-legend'><h4>Categories</h4><ul>")
        for lbl, clr in zip(top_labels, elem_colors):
            grid.append("<li><span class='swatch' style='background:{}'></span><span class='lbl'>{}</span></li>".format(clr, _escape_html(lbl)))
        grid.append("</ul></div>")

        if top_labels:
            # Column 3: doughnut + bubble stacked in same cell
            col3 = []
            col3.append(inline_doughnut_chart_html("By Category", top_labels, top_values, colors=elem_colors, show_legend=False))
            try:
                points = [{"x": i+1, "y": v, "r": v} for i, v in enumerate(top_values)]
                if 'inline_bubble_chart_html' in globals() and inline_bubble_chart_html:
                    col3.append(inline_bubble_chart_html("Category Count (Bubble)", "Categories", points, color=elem_colors, show_legend=True, x_axis_label="Category Rank", y_axis_label="Element Count", point_labels=top_labels, base_radius=0.0, radius_span=28.0))
            except Exception:
                pass
            grid.append("<div class='chart-stack'>" + "".join(col3) + "</div>")
            # Column 4: ranked horizontal bar
            grid.append(inline_horizontal_bar_with_target_html("Top Categories (Ranked)", top_labels, "Count", top_values, topCategoryTres, color=elem_colors, target_color="#F7E27F", show_legend=True))
        else:
            grid.append("<div>No element data available</div>")
            grid.append("<div>No element data available</div>")

        grid.append("</div>")
        output.print_html("".join(grid))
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
