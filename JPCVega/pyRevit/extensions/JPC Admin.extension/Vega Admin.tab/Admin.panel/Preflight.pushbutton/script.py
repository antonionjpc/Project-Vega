# -*- coding: utf-8 -*-

"""Run preflight checks on current model"""
# pylint: disable=import-error,invalid-name,broad-except,superfluous-parens
from pyrevit import preflight
from pyrevit import forms
from pyrevit import script
from pyrevit import HOST_APP


logger = script.get_logger()
output = script.get_output()


def ask_for_preflight_checks():
    """Ask user for preflight tests and run one by one"""
    try:
        available_checks = preflight.get_all_preflight_checks()
        if not available_checks:
            forms.alert('No valid preflight checks found.', exitscript=True)
    except Exception as ex:
        logger.error('Failed loading preflight checks | {}'.format(ex))
        forms.alert('Error loading preflight checks. See log for details.', 
                   exitscript=True)
        
    # ask user for test case
    selected_check = forms.SelectFromList.show(
        available_checks,
        title="Select Preflight Check",
        button_name="Run Check",
        multiselect=False,
        info_panel=True,
        checked_only=True,
        height=400,
        width=750,
        item_template=forms.utils.load_ctrl_template(
            script.get_bundle_file("PreflightCheckTemplate.xaml")
        ),
    )

    if selected_check:
        try:
            logger.debug("Running: {}".format(selected_check))
            preflight.run_preflight_check(
                selected_check, doc=HOST_APP.doc, output=output
            )
        except Exception as ex:
            logger.error('Error running preflight check | {}'.format(ex))
            forms.alert('Check failed to run. See log for details.')


if __name__ == "__main__":
    ask_for_preflight_checks()