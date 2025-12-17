"""Toggles visibility of section box in current 3D view"""

from pyrevit import framework
from pyrevit import revit, DB


def _toggle_sectionbox_impl():
    """Internal implementation with safety guards."""
    doc = revit.doc
    activeview = revit.active_view
    # Guard against import-time execution or non-3D views
    if doc is None or activeview is None:
        return
    try:
        if hasattr(activeview, 'ViewType') and activeview.ViewType != DB.ViewType.ThreeD:
            return
    except Exception:
        return

    try:
        # Enable reveal hidden to find section box elements
        if hasattr(activeview, 'EnableRevealHiddenMode'):
            activeview.EnableRevealHiddenMode()
        # Collect section box elements in this view
        view_elements = (DB.FilteredElementCollector(doc, activeview.Id)
                         .OfCategory(DB.BuiltInCategory.OST_SectionBox)
                         .ToElements())

        for sec_box in (x for x in view_elements if x.CanBeHidden(activeview)):
            if sec_box.IsHidden(activeview):
                activeview.UnhideElements(framework.List[DB.ElementId]([sec_box.Id]))
            else:
                activeview.HideElements(framework.List[DB.ElementId]([sec_box.Id]))
    finally:
        try:
            activeview.DisableTemporaryViewMode(DB.TemporaryViewMode.RevealHiddenElements)
        except Exception:
            pass


@revit.carryout('Toggle Section Box')
def toggle_sectionbox():
    _toggle_sectionbox_impl()

def __selfinit__(script_cmp, ui_button_cmp, __rvt__):
    """Smart button initialization function"""
    return True


if __name__ == '__main__':
    # Only execute on user click, not during UI import
    toggle_sectionbox()
