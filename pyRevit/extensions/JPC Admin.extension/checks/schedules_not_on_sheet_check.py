# -*- coding: UTF-8 -*-
#pylint: disable=import-error,invalid-name,broad-except,superfluous-parens
import datetime

from pyrevit import coreutils
from pyrevit import script
from pyrevit import revit, DB
from pyrevit import framework

from pyrevit.preflight import PreflightTestCase
from pyrevit.compat import safe_strtype

"""Checks for schedules not placed on sheets."""

def run_check(doc, output):
    """Main check logic"""
    # Import necessary modules here
    import pyrevit
    from pyrevit import revit, DB

    output.print_md("# Checking Schedules Not on Sheets")

    schedules = DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_Schedules).ToElements()
    schedules_on_sheet = []

    for schedule in schedules:
        if schedule.OwnerViewId.IntegerValue != -1:
            schedules_on_sheet.append(schedule)

    not_on_sheet_count = len(schedules) - len(schedules_on_sheet)

    output.print_md("Total Schedules: {}".format(len(schedules)))
    output.print_md("Schedules Not on Sheets: {}".format(not_on_sheet_count))

if __name__ == '__main__':
    # Import necessary modules here
    import pyrevit
    from pyrevit import revit, DB
    # The 'doc' and 'output' variables are provided by the main script
    run_check(doc, output)
