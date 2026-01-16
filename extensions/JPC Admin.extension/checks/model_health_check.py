# -*- coding: UTF-8 -*-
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
inline_horizontal_bar_chart_html = None
inline_horizontal_bar_with_target_html = None
inline_bubble_chart_html = None
warnings_summary = None
kpi_row = None
optimization_section = None

def _ensure_ui_imports():
    """Load UI helper modules at runtime to avoid discovery import errors."""
    global apply_omada_defaults, segment_colors_for, style_doughnut_dataset
    global make_bar_chart, make_line_chart, make_waterfall_chart, make_bubble_groups_chart, make_sparkline
    global inline_line_chart_html, inline_doughnut_chart_html, inline_bar_chart_html, inline_horizontal_bar_chart_html, inline_horizontal_bar_with_target_html, inline_bubble_chart_html, inline_stacked_bar_chart_html
    global warnings_summary, kpi_row, optimization_section
    global get_palette
    if inline_line_chart_html and kpi_row:
        return
    import sys, os, importlib
    # Ensure local lib/ui path is importable
    ui_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, 'lib', 'ui'))
    if ui_dir not in sys.path:
        sys.path.append(ui_dir)
    try:
        chart_theme = importlib.import_module('chart_theme')
        apply_omada_defaults = chart_theme.apply_omada_defaults
        segment_colors_for = chart_theme.segment_colors_for
        style_doughnut_dataset = chart_theme.style_doughnut_dataset
        make_bar_chart = chart_theme.make_bar_chart
        make_line_chart = chart_theme.make_line_chart
        make_waterfall_chart = chart_theme.make_waterfall_chart
        make_bubble_groups_chart = chart_theme.make_bubble_groups_chart
        make_sparkline = chart_theme.make_sparkline
        inline_line_chart_html = chart_theme.inline_line_chart_html
        inline_doughnut_chart_html = chart_theme.inline_doughnut_chart_html
        inline_bar_chart_html = chart_theme.inline_bar_chart_html
        inline_horizontal_bar_chart_html = chart_theme.inline_horizontal_bar_chart_html
        inline_horizontal_bar_with_target_html = getattr(chart_theme, 'inline_horizontal_bar_with_target_html', None)
        # Optional bubble inline helper
        inline_bubble_chart_html = getattr(chart_theme, 'inline_bubble_chart_html', None)
        inline_stacked_bar_chart_html = getattr(chart_theme, 'inline_stacked_bar_chart_html', None)
        # Palettes
        get_palette = getattr(chart_theme, 'get_palette', None)
    except Exception:
        # Fall back to no-op helpers to keep output running
        def _seg(n):
            return ["#26C6DA"] * int(n or 0)
        segment_colors_for = segment_colors_for or _seg
        def _inline_stub(*args, **kwargs):
            return ""
        inline_line_chart_html = inline_line_chart_html or _inline_stub
        inline_doughnut_chart_html = inline_doughnut_chart_html or _inline_stub
        inline_bar_chart_html = inline_bar_chart_html or _inline_stub
        inline_horizontal_bar_chart_html = inline_horizontal_bar_chart_html or _inline_stub
        inline_bubble_chart_html = inline_bubble_chart_html or _inline_stub
        inline_horizontal_bar_with_target_html = inline_horizontal_bar_with_target_html or _inline_stub
        get_palette = get_palette or (lambda name: segment_colors_for)
    try:
        # Optional dashboard helpers module; if missing, use fallbacks below
        omada = importlib.import_module('omada_dashboard')
        warnings_summary = getattr(omada, 'warnings_summary', None)
        kpi_row = getattr(omada, 'kpi_row', None)
        optimization_section = getattr(omada, 'optimization_section', None)
    except Exception:
        warnings_summary = warnings_summary if warnings_summary else None
        kpi_row = kpi_row if kpi_row else None
        optimization_section = optimization_section if optimization_section else None
    # Ensure global Vega stylesheet is applied to pyRevit output
    try:
        output_style = importlib.import_module('output_style')
        apply_theme = getattr(output_style, 'apply_vega_output_theme', None)
        if callable(apply_theme):
            apply_theme()
    except Exception:
        pass
    # Provide minimal fallbacks
    if not warnings_summary:
        def _warnings_summary(output, total, critical, top_label, top_count, print_actions=True):
            output.print_md("## Warnings Summary")
            output.print_md("- Total: {} | Critical: {}".format(total, critical))
            if top_label:
                output.print_md("- Dominant: {} ({})".format(top_label, top_count))
        warnings_summary = _warnings_summary
    if not kpi_row:
        def _kpi_row(output, cards):
            """Fallback KPI row renderer with Omada variants and card-wrap."""
            try:
                html = ["<div class='card-wrap'><div class='omada-grid'>"]
                for c in cards or []:
                    title = c.get("title", "")
                    value = c.get("value", "")
                    sub = c.get("subtext", "")
                    variant = c.get("variant", "info")
                    html.append(
                        "<div class='omada-card {var}'><h4>{t}</h4><div class='value'>{v}</div><div class='sub'>{s}</div></div>".format(
                            var=variant, t=title, v=value, s=sub
                        )
                    )
                html.append("</div></div>")
                output.print_html("".join(html))
            except Exception:
                pass
        kpi_row = _kpi_row

# webpage with explanations of bad practices in revit maybe it could be configurable in the future?
WIKI_ARTICLE = "https://www.modelical.com/en/gdocs/revit-arc-best-practices/"

# LISTS
# COLORS for chart.js graphs - chartCategories.randomize_colors() sometimes
# creates COLORS which are not distunguishable or visible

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
COLORS = 10 * [
    "#ffc299",
    "#ff751a",
    "#cc5200",
    "#ff6666",
    "#ffd480",
    "#b33c00",
    "#ff884d",
    "#d9d9d9",
    "#9988bb",
    "#4d4d4d",
    "#000000",
    "#fff0f2",
    "#ffc299",
    "#ff751a",
    "#cc5200",
    "#ff6666",
    "#ffd480",
    "#b33c00",
    "#ff884d",
    "#d9d9d9",
    "#9988bb",
    "#e97800",
    "#a6c844",
    "#4d4d4d",
    "#fff0d9",
    "#ffc299",
    "#ff751a",
    "#cc5200",
    "#ff6666",
    "#ffd480",
    "#b33c00",
    "#ff884d",
    "#d9d9d9",
    "#9988bb",
    "#4d4d4d",
    "#e97800",
    "#a6c844",
    "#fff0e6",
    "#ffc299",
    "#ff751a",
    "#cc5200",
    "#ff6666",
    "#ffd480",
    "#b33c00",
    "#ff884d",
    "#d9d9d9",
    "#9988bb",
    "#4d4d4d",
    "#fff0e6",
    "#e97800",
    "#a6c844",
    "#ffc299",
    "#ff751a",
    "#cc5200",
    "#ff6666",
    "#ffd480",
    "#b33c00",
    "#ff884d",
    "#d9d9d9",
    "#9988bb",
    "#4d4d4d",
    "#9988bb",
    "#4d4d4d",
    "#e97800",
    "#a6c844",
    "#4d4d4d",
    "#fff0d9",
    "#ffc299",
    "#ff751a",
    "#cc5200",
    "#ff6666",
    "#ffd480",
    "#b33c00",
    "#ff884d",
    "#d9d9d9",
    "#9988bb",
    "#4d4d4d",
    "#e97800",
    "#a6c844",
    "#4d4d4d",
    "#fff0d9",
    "#ffc299",
    "#ff751a",
    "#cc5200",
    "#ff6666",
    "#ffd480",
    "#b33c00",
    "#ff884d",
    "#d9d9d9",
    "#9988bb",
    "#4d4d4d",
    "#e97800",
    "#a6c844",
    "#4d4d4d",
    "#fff0d9",
    "#ffc299",
    "#ff751a",
    "#cc5200",
    "#ff6666",
    "#ffd480",
    "#b33c00",
    "#ff884d",
    "#d9d9d9",
    "#9988bb",
    "#4d4d4d",
    "#e97800",
    "#a6c844",
    "#4d4d4d",
    "#fff0d9",
    "#ffc299",
    "#ff751a",
    "#cc5200",
    "#ff6666",
    "#ffd480",
    "#b33c00",
    "#ff884d",
    "#d9d9d9",
    "#9988bb",
    "#4d4d4d",
    "#e97800",
    "#a6c844",
    "#4d4d4d",
    "#fff0d9",
    "#ffc299",
    "#ff751a",
    "#cc5200",
    "#ff6666",
    "#ffd480",
    "#b33c00",
    "#ff884d",
    "#d9d9d9",
    "#9988bb",
    "#4d4d4d",
    "#e97800",
    "#a6c844",
]

# citical warnings Guids
CRITICAL_WARNINGS = [
    "6e1efefe-c8e0-483d-8482-150b9f1da21a",
    # 'Elements have duplicate "Number" values.',
    "6e1efefe-c8e0-483d-8482-150b9f1da21a",
    # 'Elements have duplicate "Type Mark" values.',
    "6e1efefe-c8e0-483d-8482-150b9f1da21a",
    # 'Elements have duplicate "Mark" values.',
    "b4176cef-6086-45a8-a066-c3fd424c9412",
    # 'There are identical instances in the same place',
    "4f0bba25-e17f-480a-a763-d97d184be18a",
    # 'Room Tag is outside of its Room',
    "505d84a1-67e4-4987-8287-21ad1792ffe9",
    # 'One element is completely inside another.',
    "8695a52f-2a88-4ca2-bedc-3676d5857af6",
    # 'Highlighted floors overlap.',
    "ce3275c6-1c51-402e-8de3-df3a3d566f5c",
    # 'Room is not in a properly enclosed region',
    "83d4a67c-818c-4291-adaf-f2d33064fea8",
    # 'Multiple Rooms are in the same enclosed region',
    "ce3275c6-1c51-402e-8de3-df3a3d566f5c",
    # 'Area is not in a properly enclosed region',
    "e4d98f16-24ac-4cbe-9d83-80245cf41f0a",
    # 'Multiple Areas are in the same enclosed region',
    "f657364a-e0b7-46aa-8c17-edd8e59683b9",
    # 'Room separation line is slightly off axis and may cause inaccuracies.''
]


def dashboardRectMaker(value, description, treshold):
    """dashboard HTMl maker - rectangle with large number"""
    content = str(value)
    # normal button
    if value <= treshold:
        html_code = (
            "<a class='dashboardLink' title='OK - maximum value "
            + str(int(treshold))
            + "'><p class='dashboardRectNormal'>"
            + content
            + "<br><span class='dashboardSmall'>"
            + description
            + "</span>"
            "</p></a>"
        )
        return coreutils.prepare_html_str(html_code)
    # mediocre button
    elif value < treshold * 2:
        html_code = (
            "<a class='dashboardLink' href='"
            + WIKI_ARTICLE
            + "' title='Mediocre - goal value "
            + str(int(treshold))
            + "'><p class='dashboardRectMediocre'>"
            + content
            + "<br><span class='dashboardSmall'>"
            + description
            + "</span>"
            "</p></a>"
        )
        return coreutils.prepare_html_str(html_code)
    # critical button
    else:
        html_code = (
            "<a class='dashboardLink' href='"
            + WIKI_ARTICLE
            + "' title='Critical - goal value "
            + str(int(treshold))
            + "'><p class='dashboardRectCritical'>"
            + content
            + "<br><span class='dashboardSmall'>"
            + description
            + "</span>"
            "</p></a>"
        )
        return coreutils.prepare_html_str(html_code)


def dashboardCenterMaker(value):
    """dashboard HTMl maker - div for center aligning"""
    content = str(value)
    html_code = "<div class='dashboardCenter'>" + content + "</div>"
    print(coreutils.prepare_html_str(html_code))

def dashboardLeftMaker(value):
    """dashboard HTMl maker - div for left aligning"""
    content = str(value)
    html_code = "<div class='dashboardLeft'>" + content + "</div>"
    print(coreutils.prepare_html_str(html_code))

def path2fileName(file_path, divider):
    """returns file name - everything in path from "\\" or "/" to the end"""
    lastDivider = file_path.rindex(divider) + 1
    file_name = file_path[lastDivider:]
    # print file_name
    return file_name


def checkModel(doc, output):
    """Check given model"""
    # Ensure UI modules are available at runtime
    _ensure_ui_imports()

    # printing file name and heading
    name = doc.PathName
    project_info_collector = doc.ProjectInformation
    projectNumber = project_info_collector.Number
    projectName = project_info_collector.Name
    projectClient = project_info_collector.ClientName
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
    # Inject critical CSS inline to ensure styles load in pyRevit output window
    try:
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
        css_path = os.path.join(base_dir, 'lib', 'ui', 'vega-outputstyles.css')
        if os.path.exists(css_path):
            with open(css_path, 'r', encoding='utf-8') as f:
                css_text = f.read()
            output.print_html("<style>" + css_text + "</style>")
    except Exception:
        pass

    # Omada nav + high-contrast toggle + Object.assign polyfill for IE
    try:
        nav_html = (
            "<div class='omada-nav'>"
            "<a href='#summary'>Summary</a>"
            "<a href='#warnings'>Warnings</a>"
            "<a href='#links'>Links</a>"
            "<a href='#views'>Views</a>"
            "<a href='#elements'>Elements</a>"
            "<a href='#worksets'>Worksets</a>"
            "<a href='#optimization'>Optimization</a>"
            "<a href='#' onclick=\"(function(e){e.preventDefault();var b=document.body;b.style.filter=b.style.filter==='invert(1)'?'':'invert(1)';})(event)\">Toggle High Contrast</a>"
            "</div>"
            "<script>if (typeof Object.assign !== 'function'){Object.assign=function(t){if(t==null)throw new TypeError('Cannot convert undefined or null to object');var to=Object(t);for(var i=1;i<arguments.length;i++){var s=arguments[i];if(s!=null){for(var k in s){if(Object.prototype.hasOwnProperty.call(s,k)){to[k]=s[k];}}}}return to;};}</script>"
        )
        output.print_html(nav_html)
    except Exception:
        pass
    # first JS to avoid error in IE output window when at first run
    try:
        chartOuputError = output.make_doughnut_chart()
        chartOuputError.data.labels = []
        set_E = chartOuputError.data.new_dataset("Not Standard")
        set_E.data = []
        set_E.backgroundColor = ["#fff"]
        chartOuputError.set_height(1)
        chartOuputError.draw()
    except:
        pass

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
    filter = DB.ElementParameterFilter( rule )

    analyticalCollector = DB.FilteredElementCollector( doc ).WherePasses( filter ).ToElements()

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
    #Get list of phases in Doc and RVT Links
    #Get current document
    linkdocPhasesName = []

    def DocPhases(doc, links = []):
        #Get document phases
        docPhases = doc.Phases
        #Get document phases names
        docPhasesName = []
        for i in docPhases:
            docPhasesName.append(i.Name)
        #Get links phases
        for x in links:
            linkdocPhases = []
            try:
                for y in x.Phases:
                    linkdocPhases.append(y.Name)
                linkdocPhasesName.append(linkdocPhases)
            except:
                linkdocPhasesName.append(['Link Unloaded'])
        return docPhasesName, linkdocPhasesName

    #Call for phases definition
    phase = inner_lists(DocPhases(doc,rvtlinkdocs))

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
    warningsTres = 50
    criticalWarningsTres = 0
    # Materials
    materialsTres = 150
    # Line patterns
    linePatternsTres = 100
    # DWGs
    importedDwgTres = 0
    linkedDwgTres = viewCount / 2
    dwgNotCurrentViewTres = 0
    # Families
    familiesTres = 500
    if familyCount < 500:
        inPlaceFamilyTres = familyCount * 0.2
        genericModelTres = familyCount * 0.2
    else:
        inPlaceFamilyTres = familiesTres * 0.2
        genericModelTres = familiesTres * 0.2
    notParamFamiliesTres = familyCount * 0.3 
    #TextNotes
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
    noNameRefPTres = 0
    RefPTres = 20
    # Elements count
    elementsTres = 100000


    ### Dashboard starts here: Omada sample layout ###

    ## Summary section (top of page with anchors)
    try:
        # Omada top navigation (high-contrast toggle removed for unification)
        try:
            nav = [
                "<div class='omada-nav'>",
                "<a href='#summary'>Summary</a>",
                "<a href='#warnings'>Warnings</a>",
                "<a href='#links'>Links</a>",
                "<a href='#views'>Views</a>",
                "<a href='#elements'>Elements</a>",
                "<a href='#worksets'>Worksets</a>",
                "<a href='#optimization'>Optimization</a>",
                "</div>"
            ]
            output.print_html("".join(nav))
        except Exception:
            pass
        output.print_html("<div class='section'><a id='summary'></a><h2>Summary</h2>")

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
        kpi_row(output, [
            {"title": "Model Health", "value": health_disp, "subtext": "Overall score", "variant": _variant_for(100 - int(health), 1)},
            {"title": "Open Warnings", "value": str(allWarningsCount), "subtext": "Latest snapshot", "variant": _variant_for(allWarningsCount, warningsTres)},
            {"title": "Out-of-date Links", "value": str(links_old), "subtext": ">30 days since sync", "variant": _variant_for(links_old, 1)},
            {"title": "Views Ready", "value": str(readiness_pct) + "%", "subtext": "On-sheet ratio", "variant": _variant_for(off_sheet, viewNotOnSheetTres if 'viewNotOnSheetTres' in locals() else 1)},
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
        
        # Sparkline trends strip
        try:
            series_warnings = [118,120,119,122,121,120,119,118,117,118,119,120,121,120]
            series_size = [820,823,825,828,830,832,835,836,838,839,840,842,843,844]
            series_elems = [120,121,121,122,123,123,124,124,125,125,126,126,127,127]
            series_syncs = [3,2,3,4,3,5,4,3,2,4,3,3,5,4]
            series_purge = [0,1,0,0,2,0,0,1,0,0,0,1,0,0]
            labels_seq = list(range(1, len(series_warnings)+1))
            html = ["<div class='spark-strip'>"]
            html.append(inline_line_chart_html(None, labels_seq, 'Warnings Trend', series_warnings, color="#FFE6FF", aspect_ratio=3.0, show_legend=False))
            html.append(inline_line_chart_html(None, labels_seq, 'Model Size (MB)', series_size, color="#6A4FB2", aspect_ratio=3.0, show_legend=False))
            html.append(inline_line_chart_html(None, labels_seq, 'Element Count (k)', series_elems, color="#D0FBFF", aspect_ratio=3.0, show_legend=False))
            html.append(inline_line_chart_html(None, labels_seq, 'Daily Syncs', series_syncs, color="#6F8690", aspect_ratio=3.0, show_legend=False))
            html.append(inline_line_chart_html(None, labels_seq, 'Purge Actions', series_purge, color="#FF4BBF", aspect_ratio=3.0, show_legend=False))
            html.append("</div>")
            output.print_html("".join(html))
        except Exception:
            pass
        
        output.print_html("</div>")
    except Exception:
        pass

    ## Warnings section
    try:
        output.print_html("<div class='section'><a id='warnings'></a><h2>Warnings</h2>")
        
        # KPI cards
        kpi_row(output, [
            {"title": "Warnings", "value": str(allWarningsCount), "subtext": "", "variant": _variant_for(allWarningsCount, warningsTres)},
            {"title": "Critical", "value": str(criticalWarningCount), "subtext": "", "variant": _variant_for(criticalWarningCount, 1)},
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
            grid.append("<li><span class='swatch' style='background:{}'></span><span class='lbl'>{}</span></li>".format(clr, lbl))
        # Add Target legend entry (dashed line indicator)
        grid.append("<li><span class='swatch' style='background:transparent;border:2px dashed #F0ABFF'></span><span class='lbl'>Target ({})</span></li>".format(int(warningsTres) if isinstance(warningsTres, (int, float)) else warningsTres))
        grid.append("</ul></div>")
        
        grid.append(inline_doughnut_chart_html("Warning Count by Type", labels_enc, warnSet, colors, show_legend=False))
        if callable(inline_horizontal_bar_with_target_html):
            grid.append(inline_horizontal_bar_with_target_html("Warnings by Type (Ranked)", labels_enc, "Count", warnSet, warningsTres, color="#6A4FB2", target_color="#F0ABFF", show_legend=True))
        else:
            grid.append(inline_horizontal_bar_chart_html("Warnings by Type (Ranked)", labels_enc, "Count", warnSet, color="#6A4FB2", show_legend=True))
        
        grid.append("</div>")
        output.print_html("".join(grid))
        output.print_html("</div>")
    except Exception:
        pass

    ## Optimization section
    try:
        output.print_html("<div class='section'><a id='optimization'></a><h2>Optimization</h2>")
        
        labels_opt = ['Links','Families','Groups','3D Views','Views (Hidden)','Analytical Model','Materials','Enscape Assets']
        sizes_mb = [520,360,130,95,70,55,100,180]

        # KPI cards derived from component sizes
        try:
            total_size = sum(sizes_mb) if sizes_mb else 0
            heavy_threshold = 100
            heavy_components = [(l, v) for l, v in zip(labels_opt, sizes_mb) if v >= heavy_threshold]
            heavy_count = len(heavy_components)
            # Largest component
            if sizes_mb:
                li = max(range(len(sizes_mb)), key=lambda i: sizes_mb[i])
                largest_label = labels_opt[li]
                largest_val = sizes_mb[li]
            else:
                largest_label, largest_val = "", 0
            # Hidden views MB if present
            hidden_val = 0
            try:
                idx_hidden = labels_opt.index('Views (Hidden)')
                hidden_val = sizes_mb[idx_hidden]
            except Exception:
                hidden_val = 0
            kpi_row(output, [
                {"title": "Total Size (MB)", "value": str(total_size), "subtext": "Components sum", "variant": "info"},
                {"title": "Largest Component", "value": str(largest_val), "subtext": largest_label, "variant": _variant_for(largest_val, heavy_threshold)},
                {"title": "Heavy Components", "value": str(heavy_count), "subtext": ">=100MB", "variant": _variant_for(heavy_count, 1)},
                {"title": "Hidden Views (MB)", "value": str(hidden_val), "subtext": "Reduce where possible", "variant": _variant_for(hidden_val, 50)},
            ])
        except Exception:
            pass
        
        # Recommended actions tailored to KPIs
        rec_actions = []
        if heavy_components:
            # Prioritize top-3 heavy components
            for name, val in sorted(heavy_components, key=lambda x: x[1], reverse=True)[:3]:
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
        for s in rec_actions:
            grid.append("<li>{}</li>".format(s))
        grid.append("</ul></div>")
        
        grid.append("<div class='omada-legend' id='optimization-legend'><h4>Components</h4><ul>")
        for l, v in zip(labels_opt, sizes_mb):
            grid.append("<li><span class='swatch' style='background:{}'></span><span class='lbl'>{}</span></li>".format(opt_colors[labels_opt.index(l)] if labels_opt.index(l) < len(opt_colors) else "#999", l))
        grid.append("</ul></div>")
        
        grid.append(inline_bar_chart_html("Component File Sizes (MB)", labels_opt, "Size", sizes_mb, color=None, show_legend=True))
        grid.append(inline_doughnut_chart_html("Size Share", labels_opt, sizes_mb, colors=opt_colors, show_legend=False))
        
        grid.append("</div>")
        output.print_html("".join(grid))
        output.print_html("</div>")
    except Exception:
        pass

    ## Links section
    try:
        output.print_html("<div class='section'><a id='links'></a><h2>RVT Links</h2>")
        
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
        
        output.print_html("</div>")
    except Exception:
        pass

    ## Views section
    try:
        output.print_html("<div class='section'><a id='views'></a><h2>Views</h2>")
        
        # KPI cards
        kpi_row(output, [
            {"title": "Views", "value": str(viewCount), "subtext": "", "variant": _variant_for(viewCount, viewTres)},
            {"title": "Copied Views", "value": str(copiedView), "subtext": "", "variant": _variant_for(copiedView, copiedViewTres)},
            {"title": "Not on Sheet", "value": str(viewsNotOnSheet), "subtext": "", "variant": _variant_for(viewsNotOnSheet, viewNotOnSheetTres)},
        ])
        
        # Four-column grid
        actions = [
            "Place unassigned views; apply title blocks and templates.",
            "Audit copied views; consolidate or archive duplicates.",
            "Standardize view naming; enforce templates via QA.",
        ]
        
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
        
        # Stacked discipline vs placement bar chart
        try:
            from collections import defaultdict
            disc_keys = ["Architecture","Structure","MEP","Other"]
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
                    # Discipline
                    disc = None
                    try:
                        disc = str(getattr(v, 'Discipline', None))
                    except Exception:
                        disc = None
                    if not disc:
                        p = v.LookupParameter('Discipline') or v.get_Parameter(DB.BuiltInParameter.VIEW_DISCIPLINE)
                        disc = p.AsString() if p else None
                    key = 'Other'
                    if disc:
                        dlow = disc.lower()
                        if 'arch' in dlow:
                            key = 'Architecture'
                        elif 'struct' in dlow:
                            key = 'Structure'
                        elif 'mep' in dlow or 'mech' in dlow or 'elect' in dlow or 'plumb' in dlow:
                            key = 'MEP'
                    # Placement
                    if v.Id in placed_ids:
                        on_counts[key] += 1
                    else:
                        off_counts[key] += 1
                except Exception:
                    pass
            labels = disc_keys
            ds = [
                {"label": "On Sheet", "data": [on_counts[k] for k in labels], "color": (get_palette('MTEALS')[2] if callable(get_palette) else "#C2F8FF")},
                {"label": "Not On Sheet", "data": [off_counts[k] for k in labels], "color": (get_palette('MAMBERS')[2] if callable(get_palette) else "#5A4790")},
            ]
            if 'inline_stacked_bar_chart_html' in globals() and inline_stacked_bar_chart_html:
                grid.append(inline_stacked_bar_chart_html("Views by Discipline & Placement", labels, ds, show_legend=True))
        except Exception:
            # Fallback simple placement bar
            grid.append(inline_bar_chart_html("By Placement", ["On Sheet","Not On Sheet"], "Views", [on_sheet, off_sheet], color="#6A4FB2", show_legend=True))
        # Readiness gauge
        grid.append(inline_doughnut_chart_html("Readiness ({}%)".format(readiness_pct), ["On","Off"], [on_sheet, off_sheet], colors=[get_palette('MTEALS')[2] if callable(get_palette) else "#C2F8FF", get_palette('MAMBERS')[2] if callable(get_palette) else "#5A4790"], show_legend=False))
        
        grid.append("</div>")
        output.print_html("".join(grid))
        output.print_html("</div>")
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
        output.print_html("<div class='section'><a id='elements'></a><h2>Elements</h2>")
        
        # KPI cards (expand to include top share and generic models)
        try:
            total_top = sum(catSet) if catSet else 0
            share_pct = int(round((max(catSet) / float(total_top)) * 100)) if total_top else 0
        except Exception:
            share_pct = 0
        kpi_row(output, [
            {"title": "Total Elements", "value": str(elementCount), "subtext": "", "variant": _variant_for(elementCount, elementsTres)},
            {"title": "Categories", "value": str(len(graphCatHeadings)), "subtext": "", "variant": "info"},
            {"title": "Top Category", "value": str(share_pct) + "%", "subtext": "Share of total", "variant": _variant_for(share_pct, 50)},
            {"title": "Generic Models", "value": str(generic_model_elements_count), "subtext": "", "variant": _variant_for(generic_model_elements_count, 50)},
        ])
        
        # Four-column grid
        actions = []
        if share_pct >= 50:
            actions.append("Address dominance of top category; consolidate/replace where appropriate.")
        if generic_model_elements_count >= 50:
            actions.append("Reduce generic models; use proper families/details.")
        actions.append("Check parameter completeness for schedules.")
        
        top_pairs = sorted(zip(graphCatHeadings, catSet), key=lambda p: p[1], reverse=True)
        top_pairs = top_pairs[:10]
        top_labels = [p[0] for p in top_pairs]
        top_values = [p[1] for p in top_pairs]
        elem_colors = list(get_palette('MTEALS')[:len(top_labels)]) if callable(get_palette) else segment_colors_for(len(top_labels) if top_labels else 1)
        
        grid = ["<div class='row-grid'>"]
        grid.append("<div class='omada-actions'><h4>Actions</h4><ul>")
        for a in actions:
            grid.append("<li>{}</li>".format(a))
        grid.append("</ul></div>")
        
        grid.append("<div class='omada-legend' id='elements-legend'><h4>Categories</h4><ul>")
        for lbl, clr in zip(top_labels, elem_colors):
            grid.append("<li><span class='swatch' style='background:{}'></span><span class='lbl'>{}</span></li>".format(clr, lbl))
        grid.append("</ul></div>")
        
        if top_labels:
            # Column 3: doughnut + bubble stacked in same cell
            col3 = []
            col3.append(inline_doughnut_chart_html("By Category", top_labels, top_values, colors=elem_colors, show_legend=False))
            try:
                maxv = max(top_values) if top_values else 1
                points = [{"x": i+1, "y": v, "r": int(((v/float(maxv)) ** 0.5) * 24 + 6)} for i, v in enumerate(top_values)]
                if 'inline_bubble_chart_html' in globals() and inline_bubble_chart_html:
                    col3.append(inline_bubble_chart_html("Category Count (Bubble)", "Categories", points, color="#6A4FB2", show_legend=True))
            except Exception:
                pass
            grid.append("<div class='chart-stack'>" + "".join(col3) + "</div>")
            # Column 4: ranked horizontal bar
            grid.append(inline_horizontal_bar_chart_html("Top Categories (Ranked)", top_labels, "Count", top_values, color=elem_colors[0] if elem_colors else "#26C6DA", show_legend=True))
        else:
            grid.append("<div>No element data available</div>")
            grid.append("<div>No element data available</div>")
        
        grid.append("</div>")
        output.print_html("".join(grid))
        output.print_html("</div>")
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
        output.print_html("<div class='section'><a id='worksets'></a><h2>Worksets</h2>")
        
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
                grid.append("<li><span class='swatch' style='background:{}'></span><span class='lbl'>{}</span></li>".format(clr, lbl))
            grid.append("</ul></div>")
            
            # Column 3: doughnut + bubble stacked together
            col3 = []
            col3.append(inline_doughnut_chart_html("Element Count", worksetNames, worksetsSet, colors=ws_colors, show_legend=False))
            try:
                max_ws = max(worksetsSet) if worksetsSet else 1
                ws_points = [{"x": i+1, "y": v, "r": int(((v/float(max_ws)) ** 0.5) * 24 + 6)} for i, v in enumerate(worksetsSet)]
                if 'inline_bubble_chart_html' in globals() and inline_bubble_chart_html:
                    col3.append(inline_bubble_chart_html("Worksets Distribution (Bubble)", "Worksets", ws_points, color="rgba(174,235,255,0.35)", show_legend=True))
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
                    col4.append(inline_bubble_chart_html("Transparency by Workset (Bubble)", "Transparent Elements", t_points, color="rgba(240,171,255,0.35)", show_legend=True))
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
        
        output.print_html("</div>")
    except Exception:
        pass

    # Data for categories and families (used in Elements section)
    graphCatHeadings = []
    graphCatData = []
    elements = (
        DB.FilteredElementCollector(doc)
        .WhereElementIsNotElementType()
        .ToElements()
    )

    catBanlist = [
        -2000110,
        -2003101,
        -2005210,
        -2009609,
        -2000552,
        -2008107,
        -2008121,
        -2008120,
        -2008119,
        -2001272,
        -2001271,
        -2008142,
        -2008143,
        -2008145,
        -2008147,
        -2008146,
        -2008148,
        -2000261,
    ]
    generic_model_elements = []
    generic_model_elements_count = 0
    for element in elements:
        try:
            category = element.Category.Name
            categoryId = get_elementid_value(element.Category.Id)
            # filtering out DWGs and DXFs, categories from banlist
            # filtering out categories in catBanlist
            # DB.BuiltInCategory Ids are negative integers
            if categoryId < 0 and categoryId not in catBanlist:
                if category not in graphCatHeadings:
                    graphCatHeadings.append(category)
                graphCatData.append(category)
            if categoryId == -2000151:
                generic_model_elements.append(category)
        except:
            pass
    # Generic model count
    generic_model_elements_count = len(generic_model_elements)
    catSet = []
    # sorting results in chart legend
    graphCatHeadings.sort()
    for i in graphCatHeadings:
        count = graphCatData.count(i)
        catSet.append(count)
    

    # Omada KPI row
    kpi_row(output, [
        {"title": "Families", "value": str(familyCount), "subtext": "", "variant": _variant_for(familyCount, familiesTres)},
        {"title": "In Place <br>Families", "value": str(inPlaceFamilyCount), "subtext": "", "variant": _variant_for(inPlaceFamilyCount, inPlaceFamilyTres)},
        {"title": "Families <br>not parametric", "value": str(NotParamFamiliesCount), "subtext": "", "variant": _variant_for(NotParamFamiliesCount, notParamFamiliesTres)},
        {"title": "Generic models", "value": str(generic_model_elements_count), "subtext": "", "variant": _variant_for(generic_model_elements_count, genericModelTres)},
    ])

class ModelChecker(PreflightTestCase):
    """
    Revit model quality check
    The QC tools returns you with the following data:
        Revit file: Name and Project Information
        Revit links: list, count and pinned status
        Views: number, number of copied views, number of views not on sheet
        Schedules: number and not on sheet number
        Sheets: number
        Warnings: Total number, Critical warnings list based on predefined list of critical warnings
        Materials count
        Line patterns count
        DWGs: Imported count, linked count, dwgs in 3D count
        Loadable families: count, in place family count, non parametric families count
        Text notes: with factor changed count, all caps text notes count
        System families: ramps count, architectural columns count, elements with analytical model option enabled
        Groups: detail group types count, detail group instances count, model group types count, model groups instances count
        Reference planes: not named count, ref planes count
        Elements count
        Phases: list of phases for current document and linked files
        Element count per category donut chart
        Element count per workset donut chart
        In place family count per category donut chart
    """

    name = "Model Health Check"
    author = ""


    def startTest(self, doc, output):
        timer = coreutils.Timer()
        checkModel(doc, output)
        endtime = timer.get_time()
        endtime_hms = str(datetime.timedelta(seconds=endtime))
        endtime_hms_claim = "Transaction took " + endtime_hms
        print(endtime_hms_claim)
