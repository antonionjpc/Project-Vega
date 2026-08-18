"""List reference planes in the active family document.

Use this to compare two related nested-family variants (e.g. a flush-panel
door vs. a full-glass door panel family) side by side: open each .rfa as the
active document and run this tool in each, then compare the Name/Origin
columns to spot missing or mispositioned reference planes before swapping
one family in for the other via Import Family Config.

Reports, per reference plane:
- Name (flags un-named "Reference Plane" defaults)
- Element Id
- Plane origin (XYZ) and normal, when available
"""
# pylint: disable=import-error,invalid-name,broad-except
from pyrevit import revit, DB
from pyrevit import script
from pyrevit import forms


logger = script.get_logger()
output = script.get_output()


def list_reference_planes(doc):
    ref_planes = (
        DB.FilteredElementCollector(doc)
        .OfClass(DB.ReferencePlane)
        .ToElements()
    )

    output.print_md("### Reference Planes in: {}".format(doc.Title))
    output.print_md("Count: **{}**\n".format(len(ref_planes)))

    rows = []
    for ref_plane in ref_planes:
        name = ref_plane.Name or ""
        flagged = "(unnamed)" if not name.strip() else ""
        try:
            plane = ref_plane.GetPlane()
            origin = plane.Origin
            normal = plane.Normal
            origin_str = "({:.4f}, {:.4f}, {:.4f})".format(
                origin.X, origin.Y, origin.Z)
            normal_str = "({:.2f}, {:.2f}, {:.2f})".format(
                normal.X, normal.Y, normal.Z)
        except Exception as plane_ex:
            origin_str = "n/a"
            normal_str = "n/a"
            logger.debug(
                "could not read plane geometry for %s: %s",
                name, plane_ex
            )
        rows.append([
            name + (" " + flagged if flagged else ""),
            output.linkify(ref_plane.Id),
            origin_str,
            normal_str,
        ])

    output.print_table(
        table_data=rows,
        title="Reference Planes",
        columns=["Name", "Id", "Origin", "Normal"],
    )


if __name__ == '__main__':
    if not revit.doc.IsFamilyDocument:
        forms.alert(
            title="Family Document Required",
            msg="Open the family (.rfa) you want to inspect as the active "
                "document, then run this tool again."
        )
    else:
        list_reference_planes(revit.doc)
