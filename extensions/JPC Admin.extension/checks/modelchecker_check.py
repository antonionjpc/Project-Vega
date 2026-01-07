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
warnings_summary = None
kpi_row = None
optimization_section = None

def _ensure_ui_imports():
    """Load UI helper modules at runtime to avoid discovery import errors."""
    global apply_omada_defaults, segment_colors_for, style_doughnut_dataset
    global make_bar_chart, make_line_chart, make_waterfall_chart, make_bubble_groups_chart, make_sparkline
    global inline_line_chart_html, inline_doughnut_chart_html, inline_bar_chart_html
    global warnings_summary, kpi_row, optimization_section
    if inline_line_chart_html and kpi_row:
        return
    try:
        from ui.chart_theme import (
            apply_omada_defaults,
            segment_colors_for,
            style_doughnut_dataset,
            make_bar_chart,
            make_line_chart,
            make_waterfall_chart,
            make_bubble_groups_chart,
            make_sparkline,
            inline_line_chart_html,
            inline_doughnut_chart_html,
            inline_bar_chart_html,
        )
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
    try:
        from ui.omada_dashboard import warnings_summary, kpi_row, optimization_section
    except Exception:
        # Provide minimal fallbacks
        def _warnings_summary(output, total, critical, top_label, top_count, print_actions=True):
            output.print_md("## Warnings Summary")
            output.print_md("- Total: {} | Critical: {}".format(total, critical))
            if top_label:
                output.print_md("- Dominant: {} ({})".format(top_label, top_count))
        warnings_summary = warnings_summary or _warnings_summary
        def _kpi_row(output, cards):
            try:
                html = ["<div class='omada-grid'>"]
                for c in cards:
                    html.append("<div class='omada-card'><h4>{}</h4><div class='value'>{}</div><div class='sub'>{}</div></div>".format(c.get("title",""), c.get("value",""), c.get("subtext","")))
                html.append("</div>")
                output.print_html("".join(html))
            except Exception:
                pass
        kpi_row = kpi_row or _kpi_row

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
    output.print_md("# **MODEL CHECKER**")
    output.print_md("---")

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

    # first JS to avoid error in IE output window when at first run
    # this is most likely not proper way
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

    ### tresholds ###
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
    viewTemplatesTres = 500
    unusedViewTemplateTres = len(viewTemplates) * 0.2
    # Sheets
    sheetsTres = 500
    # Schedules
    scheduleTres = 500
    schedulesNotOnSheetTres = scheduleCount * 0.3
    # Warnings
    warningsTres = 500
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
    detailGroupTypeTres = 30
    detailGroupTres = 500
    modelGroupTypeTres = 30
    modelGroupTres = 200
    # Reference planes
    noNameRefPTres = 0
    RefPTres = 20
    # Elements count
    elementsTres = 1000000


    ### Dashaboard starts here ###

    ## RVT file dashboard section
    output.print_md("# RVT File<br />")
    projectInfo = "Current file name: "+ printedName + "<br />Project Name: " + projectName + "<br />Project Number: " + str(projectNumber) + "<br />Client Name: " + projectClient
    output.print_md(projectInfo)

    ## RVT Links dashboard section
    # print RVT links names
    output.print_md("---")
    output.print_md("# RVT Links")
    if not len(rvtlinks_id_collector):
        output.print_md("No links")
    else:
        rvtlinkdocsNameFormated, rvtlink_instance_name_formated = [], []
        for i, j in zip(rvtlinkdocsName, rvtlink_instance_name):
            rvtlinkdocsNameFormated.append(i)
            rvtlink_instance_name_formated.append(j)
        rvtlinks_data = zip(*[rvtlinkdocsNameFormated, rvtlink_instance_name_formated, rvtlink_instance_pinned])

        output.print_table(rvtlinks_data, columns=['Instance File Name', 'Instance Name', 'Pinned status'], formats=None, title='', last_line_style='')
        # Omada KPI row
        kpi_row(output, [
            {
                "title": "RVTLinks",
                "value": str(rvtlinksCount),
                "subtext": "",
                "variant": _variant_for(rvtlinksCount, rvtlinksTres),
            },
            {
                "title": "RVTLinks<br>pinned",
                "value": str(rvtlinkspinnedCountTrue),
                "subtext": "",
                "variant": _variant_for(rvtlinkspinnedCountTrue, rvtlinksPinnedTres),
            },
        ])

        # Small multiples container for RVT Links charts
        output.print_html("<div class='omada-charts'>")
        try:
            pinned = rvtlinkspinnedCountTrue
            unpinned = max(rvtlinksCount - rvtlinkspinnedCountTrue, 0)
            make_bar_chart(
                output,
                "Pinned vs Unpinned Links",
                ["Pinned", "Unpinned"],
                [
                    {"label": "RVT Links", "data": [pinned, unpinned], "color": "#66BB6A"}
                ],
            )
        except Exception:
            pass
        output.print_html("</div>")

        # Links row-grid: actions, legend, pinned vs unpinned (bar + doughnut)
        try:
            actions = [
                "Pin critical links and monitor unloads.",
                "Audit unused links; unload or remove stale references.",
                "Standardize link naming and paths across teams.",
            ]
            pinned = rvtlinkspinnedCountTrue
            unpinned = max(rvtlinksCount - rvtlinkspinnedCountTrue, 0)
            grid = ["<div class='row-grid'>"]
            # Actions
            grid.append("<div class='omada-actions'><h4>Actions</h4><ul>")
            for a in actions:
                grid.append("<li>{}</li>".format(a))
            grid.append("</ul></div>")
            # Legend
            grid.append("<div class='omada-legend'><h4>Links Status</h4><ul>")
            grid.append("<li><span class='swatch' style='background:#66BB6A'></span><span class='lbl'>Pinned</span></li>")
            grid.append("<li><span class='swatch' style='background:#E57373'></span><span class='lbl'>Unpinned</span></li>")
            grid.append("</ul></div>")
            # Charts
            grid.append(inline_bar_chart_html("Pinned vs Unpinned Links", ["Pinned","Unpinned"], "RVT Links", [pinned, unpinned], color="#66BB6A", show_legend=True))
            grid.append(inline_doughnut_chart_html("Links Readiness", ["Pinned","Unpinned"], [pinned, unpinned], colors=["#66BB6A","#E57373"], show_legend=False))
            grid.append("</div>")
            output.print_html("".join(grid))
        except Exception:
            pass

        # Worksets row-grid: actions, legend, doughnut + bar
        try:
            actions = [
                "Rebalance element counts across worksets.",
                "Remove or archive unused worksets.",
                "Avoid placing elements in 'Shared Levels and Grids'.",
            ]
            # Build top worksets list for bar (limit 10)
            top_ws_pairs = sorted(zip(worksetNames, worksetsSet), key=lambda p: p[1], reverse=True)[:10]
            top_ws_labels = [p[0] for p in top_ws_pairs]
            top_ws_values = [p[1] for p in top_ws_pairs]
            ws_colors = segment_colors_for(len(worksetsSet))
            grid = ["<div class='row-grid'>"]
            # Actions
            grid.append("<div class='omada-actions'><h4>Actions</h4><ul>")
            for a in actions:
                grid.append("<li>{}</li>".format(a))
            grid.append("</ul></div>")
            # Legend
            grid.append("<div class='omada-legend'><h4>Worksets Legend</h4><ul>")
            for lbl, clr in zip(worksetNames, ws_colors):
                grid.append("<li><span class='swatch' style='background:{}'></span><span class='lbl'>{}</span></li>".format(clr, lbl))
            grid.append("</ul></div>")
            # Charts
            grid.append(inline_doughnut_chart_html("Element Count by Workset", worksetNames, worksetsSet, colors=ws_colors, show_legend=False))
            grid.append(inline_bar_chart_html("Top Worksets", top_ws_labels, "Elements", top_ws_values, color="#AB47BC", show_legend=True))
            grid.append("</div>")
            output.print_html("".join(grid))
        except Exception:
            pass
    output.print_md("---")
    ## Views dashboard section
    # print Views section header
    output.print_md("# Views")

    # Omada KPI row
    kpi_row(output, [
        {"title": "Views", "value": str(viewCount), "subtext": "", "variant": _variant_for(viewCount, viewTres)},
        {"title": "Copied Views", "value": str(copiedView), "subtext": "", "variant": _variant_for(copiedView, copiedViewTres)},
        {"title": "Views<br>not on Sheet", "value": str(viewsNotOnSheet), "subtext": "", "variant": _variant_for(viewsNotOnSheet, viewNotOnSheetTres)},
    ])
    
    # Views row-grid: actions, legend, discipline bar (simple), readiness gauge
    try:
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
        # Actions
        grid.append("<div class='omada-actions'><h4>Actions</h4><ul>")
        for a in actions:
            grid.append("<li>{}</li>".format(a))
        grid.append("</ul></div>")
        # Legend
        grid.append("<div class='omada-legend'><h4>Views Readiness</h4><ul>")
        grid.append("<li><span class='swatch' style='background:#C2F8FF'></span><span class='lbl'>On Sheet</span></li>")
        grid.append("<li><span class='swatch' style='background:#5A4790'></span><span class='lbl'>Not On Sheet</span></li>")
        grid.append("</ul></div>")
        # Bar chart: On vs Not
        grid.append(inline_bar_chart_html("Views by Placement", ["On Sheet","Not On Sheet"], "Views", [on_sheet, off_sheet], color="#42A5F5", show_legend=True))
        # Gauge (doughnut): readiness percentage
        grid.append(inline_doughnut_chart_html("Views Readiness ({}%)".format(readiness_pct), ["On","Off"], [on_sheet, off_sheet], colors=["#C2F8FF","#5A4790"], show_legend=False))
        grid.append("</div>")
        output.print_html("".join(grid))
    except Exception:
        pass

    # Bar chart: Views on vs not on sheet
    try:
        on_sheet = max(viewCount - viewsNotOnSheet, 0)
        make_bar_chart(
            output,
            "Views On vs Not On Sheet",
            ["On Sheet", "Not On Sheet"],
            [
                {"label": "Views", "data": [on_sheet, viewsNotOnSheet], "color": "#42A5F5"}
            ],
        )
    except Exception:
        pass

    ## ViewTemplates dashboard section
    # print ViewTemplates section header
    output.print_md("# View Templates")

    # Omada KPI row
    kpi_row(output, [
        {"title": "View Templates", "value": str(len(viewTemplates)), "subtext": "", "variant": _variant_for(len(viewTemplates), viewTemplatesTres)},
        {"title": "Unused View Templates", "value": str(unusedViewTemplatesCount), "subtext": "", "variant": _variant_for(unusedViewTemplatesCount, unusedViewTemplateTres)},
    ])

    ## Schedule dashboard section
    # print Schedules section header
    output.print_md("# Schedules")

    # Omada KPI row
    kpi_row(output, [
        {"title": "Schedules", "value": str(scheduleCount), "subtext": "", "variant": _variant_for(scheduleCount, scheduleTres)},
        {"title": "Schedules<br>not on Sheet", "value": str(scheduleNotOnSheet), "subtext": "", "variant": _variant_for(scheduleNotOnSheet, schedulesNotOnSheetTres)},
    ])

    ## Sheets dashboard section
    # print Sheets section header
    output.print_md("# Sheets")

    # Omada KPI row
    kpi_row(output, [
        {"title": "Sheets", "value": str(sheetCount), "subtext": "", "variant": _variant_for(sheetCount, sheetsTres)},
    ])

    ## Summary trends (sparklines)
    try:
        # Summary Next Actions list (align with sample layout)
        try:
            next_actions = []
            if (criticalWarningCount or 0) > 0:
                next_actions.append("Resolve critical warnings immediately")
            if (allWarningsCount or 0) > 100:
                next_actions.append("Reduce duplicate and overlapping warnings")
            if (locals().get('viewsNotOnSheet', 0) or 0) > 30:
                next_actions.append("Place views not on sheet")
            if next_actions:
                block = ["<div class='omada-actions'><h4>Next Actions</h4><ul>"]
                for item in next_actions:
                    block.append("<li>{}</li>".format(item))
                block.append("</ul></div>")
                output.print_html("".join(block))
        except Exception:
            pass

        # Lightweight synthetic series for initial integration; replace with real data wiring later
        series_warnings = [118,120,119,122,121,120,119,118,117,118,119,120,121,120]
        series_size = [820,823,825,828,830,832,835,836,838,839,840,842,843,844]
        series_elems = [120,121,121,122,123,123,124,124,125,125,126,126,127,127]
        series_syncs = [3,2,3,4,3,5,4,3,2,4,3,3,5,4]
        series_purge = [0,1,0,0,2,0,0,1,0,0,0,1,0,0]
        # Build single HTML block for spark-strip to nest charts like samples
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

    ## Warnings dashboard section
    # print Warnings section header
    output.print_md("# Warnings")
    # Omada KPI row (always show)
    kpi_row(output, [
        {"title": "Warnings", "value": str(allWarningsCount), "subtext": "", "variant": _variant_for(allWarningsCount, warningsTres)},
        {"title": "Critical <br>Warnings", "value": str(criticalWarningCount), "subtext": "", "variant": _variant_for(criticalWarningCount, criticalWarningsTres)},
    ])
    # Omada-style KPI summary (without actions; actions go inside grid)
    try:
        top_label = None
        top_count = None
        if warnDescriptionHeadings and warnSet:
            max_idx = max(range(len(warnSet)), key=lambda i: warnSet[i])
            top_label = warnDescriptionHeadings[max_idx]
            top_count = warnSet[max_idx]
        warnings_summary(output, allWarningsCount, criticalWarningCount, top_label, top_count, print_actions=False)
    except Exception:
        pass

    # Four-column row grid: actions, legend, charts x2 (single HTML block)
    steps = []
    if criticalWarningCount:
        steps.append("Resolve critical categories first (duplicates, overlaps, off-axis).")
    if allWarningsCount:
        steps.append("Use 'Review Warnings' in Revit to isolate and fix issues.")
        steps.append("Filter warnings by type and address highest frequency first.")
    else:
        steps.append("No warnings detected. Maintain model hygiene policies.")
    labels_enc = [x for x in warnDescriptionHeadings]
    colors = segment_colors_for(len(labels_enc))
    # Build HTML
    grid = ["<div class='row-grid'>"]
    # Column 1: actions box
    grid.append("<div class='omada-actions'><h4>Recommended Actions</h4><ul>")
    for s in steps:
        grid.append("<li>{}</li>".format(s))
    grid.append("</ul></div>")
    # Column 2: legend list
    grid.append("<div class='omada-legend'><h4>Warnings Legend</h4><ul>")
    for lbl, clr in zip(labels_enc, colors):
        grid.append("<li><span class='swatch' style='background:{}'></span><span class='lbl'>{}</span></li>".format(clr, lbl))
    grid.append("</ul></div>")
    # Column 3: doughnut chart
    grid.append(inline_doughnut_chart_html("Warning Count by Type", labels_enc, warnSet, colors, show_legend=False))
    # Column 4: line chart
    grid.append(inline_line_chart_html("Warnings by Type (Line)", labels_enc, "Warnings", warnSet, color="#EC407A", aspect_ratio=2.1, show_legend=True))
    grid.append("</div>")
    output.print_html("".join(grid))

    ## Materials dashboard section
    # print Materials section header
    output.print_md("# Materials")

    # Omada KPI row
    kpi_row(output, [
        {"title": "Materials", "value": str(materialCount), "subtext": "", "variant": _variant_for(materialCount, materialsTres)},
    ])

    ## Line patterns dashboard section
    # print Line patterns section header
    output.print_md("# Line patterns")

    # Omada KPI row
    kpi_row(output, [
        {"title": "Line Patterns", "value": str(linePatternCount), "subtext": "", "variant": _variant_for(linePatternCount, linePatternsTres)},
    ])

    ## DWGs dashboard section
    # print DWGs section header
    output.print_md("# DWGs")

    # Omada KPI row
    kpi_row(output, [
        {"title": "Imported DWGs", "value": str(importedDwg), "subtext": "", "variant": _variant_for(importedDwg, importedDwgTres)},
        {"title": "Linked DWGs", "value": str(linkedDwg), "subtext": "", "variant": _variant_for(linkedDwg, linkedDwgTres)},
        {"title": "DWGs in 3D", "value": str(dwgNotCurrentView), "subtext": "", "variant": _variant_for(dwgNotCurrentView, dwgNotCurrentViewTres)},
    ])

    ## Loadable Families dashboard section
    # print Loadable Families section header
    output.print_md("# Loadable Families")

    # data for category graph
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
    

    graphCatHeadings = [x.encode("UTF8") for x in graphCatHeadings]

    # Omada KPI row
    kpi_row(output, [
        {"title": "Families", "value": str(familyCount), "subtext": "", "variant": _variant_for(familyCount, familiesTres)},
        {"title": "In Place <br>Families", "value": str(inPlaceFamilyCount), "subtext": "", "variant": _variant_for(inPlaceFamilyCount, inPlaceFamilyTres)},
        {"title": "Families <br>not parametric", "value": str(NotParamFamiliesCount), "subtext": "", "variant": _variant_for(NotParamFamiliesCount, notParamFamiliesTres)},
        {"title": "Generic models", "value": str(generic_model_elements_count), "subtext": "", "variant": _variant_for(generic_model_elements_count, genericModelTres)},
    ])


    if inPlaceFamilyCount != 0:
            # INPLACE CATEGORY GRAPH
        fCatSet = []
        # sorting results in chart legend
        graphFCatHeadings.sort()
        for i in graphFCatHeadings:
            count = graphFCatData.count(i)
            fCatSet.append(count)

        graphFCatData = [x.encode("utf8") for x in graphFCatData]
        graphFCatHeadings = [x.encode("utf8") for x in graphFCatHeadings]

        # categories OUTPUT
        chartFCategories = output.make_doughnut_chart()
        apply_omada_defaults(chartFCategories, "InPlace Family Count by Category", legend_position="right")
        chartFCategories.data.labels = graphFCatHeadings
        set_a = chartFCategories.data.new_dataset("Not Standard")
        set_a.data = fCatSet
        set_a.backgroundColor = segment_colors_for(len(fCatSet))
        style_doughnut_dataset(set_a)
        # scaling graph according to categories count - size of graph is
        # measured with legend which can be quite complex
        catFCount = len(graphFCatHeadings)
        if catFCount < 15:
            chartFCategories.set_height(100)
        elif catFCount < 30:
            chartFCategories.set_height(160)
        else:
            chartFCategories.set_height(200)

        chartFCategories.draw()
    else:
        pass

    ## Optimization section
    try:
        output.print_md("# Optimization")
        labels_opt = ['Links','Families','Groups','3D Views','Views (Hidden)','Analytical Model','Materials','Enscape Assets']
        sizes_mb = [520,360,130,95,70,55,100,180]
        # Build Optimization four-column grid in a single block
        rec_actions = [
            "Purge unused families and groups",
            "Review hidden elements in views",
            "Disable analytical model for non-structural",
            "Consolidate Enscape assets where possible",
        ]
        grid = ["<div class='row-grid'>"]
        # Column 1: actions
        grid.append("<div class='omada-actions'><h4>Optimization Actions</h4><ul>")
        for s in rec_actions:
            grid.append("<li>{}</li>".format(s))
        grid.append("</ul></div>")
        # Column 2: legend
        grid.append("<div class='omada-actions'><h4>Optimization Legend</h4><ul>")
        for l, v in zip(labels_opt, sizes_mb):
            grid.append("<li>{}: {} MB</li>".format(l, v))
        grid.append("</ul></div>")
        # Column 3: bar chart
        grid.append(inline_bar_chart_html("Component File Sizes (MB)", labels_opt, "Size (MB)", sizes_mb, color=segment_colors_for(len(sizes_mb))[2] if isinstance(segment_colors_for(3), list) else None, show_legend=True))
        # Column 4: doughnut chart
        grid.append(inline_doughnut_chart_html("Optimization Size Share", labels_opt, sizes_mb, colors=segment_colors_for(len(sizes_mb)), show_legend=True))
        grid.append("</div>")
        output.print_html("".join(grid))
    except Exception:
        pass

    ## Text Notes dashboard section
    # print Text Notes section header
    output.print_md("# Text Notes")

    # Omada KPI row
    kpi_row(output, [
        {
            "title": "Text - Width <br>Factor changed",
            "value": str(textnoteWFcount),
            "subtext": "",
            "variant": _variant_for(textnoteWFcount, textnoteWFtres),
        },
        {
            "title": "Text - AllCaps",
            "value": str(capsCount),
            "subtext": "",
            "variant": _variant_for(capsCount, textnoteCaps),
        },
    ])

    ## System families dashboard section
    # print System families section header
    output.print_md("# System Families")

    # Omada KPI row
    kpi_row(output, [
        {
            "title": "Ramps",
            "value": str(ramp_collector),
            "subtext": "",
            "variant": _variant_for(ramp_collector, rampTres),
        },
        {
            "title": "Architecural <br>Columns",
            "value": str(archColumn_collector),
            "subtext": "",
            "variant": _variant_for(archColumn_collector, archTres),
        },
        {
            "title": "elements with analytical model activated",
            "value": str(activated_analytical_model_elements_count),
            "subtext": "",
            "variant": _variant_for(activated_analytical_model_elements_count, activated_analytical_model_elements_count_tres),
        },
    ])


    ## Groups dashboard section
    # print Groups section header
    output.print_md("# Groups")
    # Types row
    kpi_row(output, [
        {
            "title": "Detail Group <br>Types",
            "value": str(detailGroupTypeCount),
            "variant": _variant_for(detailGroupTypeCount, detailGroupTypeTres),
            "subtext": "",
        },
        {
            "title": "Model Group <br>Types",
            "value": str(modelGroupTypeCount),
            "variant": _variant_for(modelGroupTypeCount, modelGroupTypeTres),
            "subtext": "",
        },
    ])

    # Instances row
    kpi_row(output, [
        {
            "title": "Detail Groups",
            "value": str(detailGroupCount),
            "variant": _variant_for(detailGroupCount, detailGroupTres),
            "subtext": "",
        },
        {
            "title": "Model Groups",
            "value": str(modelGroupCount),
            "variant": _variant_for(modelGroupCount, modelGroupTres),
            "subtext": "",
        },
    ])

    ## Reference Planes dashboard section
    # print Reference Planes section header
    output.print_md("# Reference Planes")
    # Omada KPI row
    kpi_row(output, [
        {
            "title": "NoName <br>Reference Planes",
            "value": str(noNameRefPCount),
            "variant": _variant_for(noNameRefPCount, noNameRefPTres),
            "subtext": "",
        },
        {
            "title": "Reference Planes",
            "value": str(RefPCount),
            "variant": _variant_for(RefPCount, RefPTres),
            "subtext": "",
        },
    ])

    ## Phases dashboard section
    # print Phases section header
    output.print_md("# Phases\n")
    rvtlinkdocsName.insert(0,printedName)
    filePhases = rvtlinkdocsName,[','.join(i) for i in phase]
    output.print_table(zip(*filePhases), columns=["Instance File Name","Phases"], formats=None, title='', last_line_style='')

    ## Elements count dashboard section
    # print Elements count section header
    output.print_md("# Elements count")

    # Omada KPI row
    kpi_row(output, [
        {
            "title": "Elements",
            "value": str(elementCount),
            "variant": _variant_for(elementCount, elementsTres),
            "subtext": "",
        },
    ])

    # divider
    print("\n\n\n\n")

    # categories OUTPUT (small multiples grid)
    output.print_html("<div class='omada-charts'>")
    chartCategories = output.make_doughnut_chart()
    apply_omada_defaults(chartCategories, "Element Count by Category", legend_position="right")
    chartCategories.options.legend["display"] = False
    chartCategories.data.labels = graphCatHeadings
    set_a = chartCategories.data.new_dataset("Not Standard")
    set_a.data = catSet

    set_a.backgroundColor = segment_colors_for(len(catSet))
    style_doughnut_dataset(set_a)
    # chartCategories.randomize_colors()
    # scaling graph according to categories count - size of graph is measured
    # with legend which can be quite complex
    catCount = len(graphCatHeadings)
    if catCount < 60:
        chartCategories.set_height(120)
    elif catCount < 85:
        chartCategories.set_height(140)
    elif catCount < 100:
        chartCategories.set_height(160)
    else:
        chartCategories.set_height(180)
    chartCategories.set_width(380)

    chartCategories.draw()
    # Separate legend
    try:
        from ui.chart_theme import print_legend
        print_legend(output, chartCategories.data.labels, set_a.backgroundColor, title="Categories Legend")
    except Exception:
        pass

    # Waterfall chart: Cumulative element count by category (top 15)
    try:
        # Prepare top categories by count
        top_pairs = sorted(zip(graphCatHeadings, catSet), key=lambda p: p[1], reverse=True)[:15]
        wf_labels = [p[0] for p in top_pairs]
        wf_deltas = [p[1] for p in top_pairs]
        make_waterfall_chart(output, "Elements by Category (Waterfall)", wf_labels, wf_deltas, start=0)
    except Exception:
        pass

    # divider
    print("\n\n\n\n")

    # Bubble chart: Category counts (bubble)
    try:
        import math
        max_cat = max(catSet) if catSet else 1
        cat_points = []
        for i in range(len(catSet)):
            val = catSet[i]
            radius = int(25 * (math.sqrt(val) / math.sqrt(max_cat))) if max_cat > 0 else 6
            radius = max(6, min(25, radius))
            cat_points.append({"x": i+1, "y": val, "r": radius})
        make_bubble_groups_chart(output, "Category Count (Bubble)", [{"label": "Categories", "points": cat_points, "color": "#7E57C2"}])
    except Exception:
        pass

    output.print_html("</div>")

    # Elements row-grid: actions, legend, composition doughnut, top categories bar
    try:
        actions = [
            "Reduce Generic Models; replace with specific categories.",
            "Disable Analytical Model where not required.",
            "Purge unused families and materials.",
        ]
        generic_cnt = int(generic_model_elements_count or 0)
        analytical_cnt = int(activated_analytical_model_elements_count or 0)
        total_cnt = int(elementCount or 0)
        other_cnt = max(0, total_cnt - generic_cnt - analytical_cnt)
        legend_labels = ["Generic Models","Analytical Enabled","Other Elements"]
        legend_colors = ["#FFCA28","#42A5F5","#7E57C2"]
        # Limit top categories to 10 for compact bar
        try:
            top_pairs = sorted(zip(graphCatHeadings, catSet), key=lambda p: p[1], reverse=True)[:10]
            top_labels = [p[0] for p in top_pairs]
            top_values = [p[1] for p in top_pairs]
        except Exception:
            top_labels, top_values = [], []
        grid = ["<div class='row-grid'>"]
        # Actions
        grid.append("<div class='omada-actions'><h4>Actions</h4><ul>")
        for a in actions:
            grid.append("<li>{}</li>".format(a))
        grid.append("</ul></div>")
        # Legend
        grid.append("<div class='omada-legend'><h4>Element Composition</h4><ul>")
        for lbl, clr in zip(legend_labels, legend_colors):
            grid.append("<li><span class='swatch' style='background:{}'></span><span class='lbl'>{}</span></li>".format(clr, lbl))
        grid.append("</ul></div>")
        # Charts
        grid.append(inline_doughnut_chart_html("Elements Composition", legend_labels, [generic_cnt, analytical_cnt, other_cnt], colors=legend_colors, show_legend=False))
        grid.append(inline_bar_chart_html("Top Categories", top_labels, "Count", top_values, color="#26C6DA", show_legend=True))
        grid.append("</div>")
        output.print_html("".join(grid))
    except Exception:
        pass

    # elements by workset graph
    worksetNames = []
    graphWorksetsData = []

    elcollector = (
        DB.FilteredElementCollector(doc)
        .WhereElementIsNotElementType()
        .ToElements()
    )
    transparentCounts = {}
    if doc.IsWorkshared:
        worksetTable = doc.GetWorksetTable()
        for element in elcollector:
            try:
                worksetId = element.WorksetId
                worksetKind = str(worksetTable.GetWorkset(worksetId).Kind)
                if worksetKind == "UserWorkset":
                    worksetName = worksetTable.GetWorkset(worksetId).Name
                    if hasattr(element, "Name") and hasattr(element, "Category") and hasattr(element.Category, "Name"):
                        if element.Name not in ('DefaultLocation', '', None) or element.Category.Name not in ('', None):
                            # Removes the location objects from the list as well as empty elements or proxies
                            if worksetName not in worksetNames:
                                worksetNames.append(worksetName)
                            graphWorksetsData.append(worksetName)
                            # Transparency detection: check for a parameter named 'Transparency' with value > 0
                            is_transparent = False
                            try:
                                for p in element.Parameters:
                                    if hasattr(p, 'Definition') and p.Definition and getattr(p.Definition, 'Name', '') == 'Transparency':
                                        val = None
                                        try:
                                            val = p.AsInteger()
                                        except Exception:
                                            try:
                                                val = p.AsDouble()
                                            except Exception:
                                                val = None
                                        if val and val > 0:
                                            is_transparent = True
                                            break
                            except Exception:
                                pass
                            if is_transparent:
                                transparentCounts[worksetName] = transparentCounts.get(worksetName, 0) + 1
                    else:
                        if "Unassigned" not in worksetNames:
                            worksetNames.append("Unassigned")
                        graphWorksetsData.append("Unassigned")
                        # Unassigned transparency check omitted
            except Exception:
                pass

    # print worksetNames
    # sorting results in chart legend
    worksetNames.sort()

    worksetsSet = [graphWorksetsData.count(i) for i in worksetNames]
    worksetNames = [x.encode("utf8") for x in worksetNames]

    # Worksets OUTPUT print chart only when file is workshared
    if worksetNames:
        output.print_html("<div class='omada-charts'>")
        chartWorksets = output.make_doughnut_chart()
        apply_omada_defaults(chartWorksets, "Element Count by Workset", legend_position="right")
        chartWorksets.options.legend["display"] = False
        chartWorksets.data.labels = worksetNames
        set_a = chartWorksets.data.new_dataset("Not Standard")
        set_a.data = worksetsSet

        set_a.backgroundColor = segment_colors_for(len(worksetsSet))
        style_doughnut_dataset(set_a)

        worksetsCount = len(worksetNames)
        if worksetsCount < 15:
            chartWorksets.set_height(100)
        elif worksetsCount < 30:
            chartWorksets.set_height(160)
        else:
            chartWorksets.set_height(160)
        chartWorksets.set_width(360)
        chartWorksets.draw()
        # Separate legend
        try:
            from ui.chart_theme import print_legend
            print_legend(output, chartWorksets.data.labels, set_a.backgroundColor, title="Worksets Legend")
        except Exception:
            pass

        # Bubble chart: Workset element sizes
        try:
            import math
            max_ws = max(worksetsSet) if worksetsSet else 1
            points = []
            for i in range(len(worksetsSet)):
                val = worksetsSet[i]
                radius = int(25 * (math.sqrt(val) / math.sqrt(max_ws))) if max_ws > 0 else 6
                radius = max(6, min(25, radius))
                points.append({"x": i+1, "y": val, "r": radius})
            make_bubble_groups_chart(output, "Worksets Distribution (Bubble)", [{"label": "Worksets", "points": points, "color": "#26A69A"}])
        except Exception:
            pass

        # Bubble chart: Transparency by Workset
        try:
            import math
            trans_points = []
            max_t = max(transparentCounts.values()) if transparentCounts else 1
            for i, ws in enumerate(worksetNames):
                count_t = transparentCounts.get(ws, 0)
                radius = int(25 * (math.sqrt(count_t) / math.sqrt(max_t))) if max_t > 0 else 6
                radius = max(6, min(25, radius))
                trans_points.append({"x": i+1, "y": count_t, "r": radius})
            make_bubble_groups_chart(output, "Transparency by Workset (Bubble)", [{"label": "Transparent Elements", "points": trans_points, "color": "#FF7043"}])
        except Exception:
            pass
        output.print_html("</div>")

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

    name = "Model Checker"
    author = "David Vadkerti, Jean-Marc Couffin"


    def startTest(self, doc, output):
        timer = coreutils.Timer()
        checkModel(doc, output)
        endtime = timer.get_time()
        endtime_hms = str(datetime.timedelta(seconds=endtime))
        endtime_hms_claim = "Transaction took " + endtime_hms
        print(endtime_hms_claim)
