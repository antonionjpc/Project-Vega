"""Open the JPCVega feedback spreadsheet (online Excel) in the default browser.

Update the FEEDBACK_URL below to point to the correct shared Excel/OneDrive/SharePoint link.
"""

from pyrevit import coreutils, script
import webbrowser

__title__ = "Feedback"
__author__ = "Antonio Norsworthy: JPC Architects, LLC"
__doc__ = """Opens the JPCVega online feedback spreadsheet for reporting issues and suggestions."""

# IMPORTANT: Replace this with your live Excel Online URL (SharePoint/OneDrive sharing link)
FEEDBACK_URL = "https://jpcarchitects-my.sharepoint.com/:x:/r/personal/antonion_jpcarchitects_com/_layouts/15/doc2.aspx?sourcedoc=%7B60A60F98-E045-4D59-A88E-1F3334885CF5%7D&file=Revit%20Template-Feedback.xlsx&action=default&mobileredirect=true&DefaultItemOpen=1&wdOrigin=SHAREPOINT.SHELL%2CAPPHOME-WEB.FILEBROWSER.RECENT&wdPreviousSession=9a37411f-beb0-41dd-93e8-a83ca87e0e9a&wdPreviousSessionSrc=AppHomeWeb&ct=1760479168995"


def open_url(url):
    """Open a URL robustly within pyRevit environments.

    Preference order:
    1) pyRevit core helper (if available)
    2) webbrowser standard lib
    3) OS-specific fallback via Process.Start
    """
    logger = script.get_logger()

    # 1) Try pyRevit helper first, if available in this build
    try:
        if hasattr(coreutils, 'open_url_in_browser'):
            coreutils.open_url_in_browser(url)
            return True
    except Exception as e:  # pylint: disable=broad-except
        logger.warn("coreutils.open_url_in_browser failed: {}".format(e))

    # 2) Fallback to Python stdlib
    try:
        if webbrowser.open(url):
            return True
    except Exception as e:  # pylint: disable=broad-except
        logger.warn("webbrowser.open failed: {}".format(e))

    # 3) Last-resort platform fallback (Windows)
    try:
        import System  # type: ignore
        System.Diagnostics.Process.Start(url)
        return True
    except Exception as e:  # pylint: disable=broad-except
        logger.error("Process.Start failed: {}".format(e))

    return False


def main():
    logger = script.get_logger()
    if not FEEDBACK_URL or not isinstance(FEEDBACK_URL, str):
        logger.error("Feedback URL is not configured. Please update FEEDBACK_URL in the script.")
        from pyrevit import forms
        forms.alert(
            title="Feedback URL Missing",
            msg="Feedback URL is not configured. Please edit the Feedback tool script to set FEEDBACK_URL."
        )
        return

    opened = open_url(FEEDBACK_URL)
    if not opened:
        from pyrevit import forms
        forms.alert(
            title="Could not open browser",
            msg=("Unable to open the feedback spreadsheet.\n\n"
                 "URL:\n{}\n\n"
                 "Please copy the link and open it manually.").format(FEEDBACK_URL)
        )


if __name__ == '__main__':
    main()