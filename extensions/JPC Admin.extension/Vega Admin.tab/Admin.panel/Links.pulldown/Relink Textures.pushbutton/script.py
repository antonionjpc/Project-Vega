# -*- coding: utf-8 -*-
"""Preview and relink missing textures; adapted from pyRevitTools / pyRevitLabs.

Upstream: pyRevit 7.0.0.26278, Relink Textures.pushbutton (MIT license).
"""

import os

from pyrevit import DB, HOST_APP, forms, script

from relink_core import Cancelled, apply_plan, build_index, collect_assets, make_plan


def choose_roots(config):
    """Manage persistent search roots using the bundle's pyRevit config section."""
    saved = config.get_option("texture_folders", [])
    roots = list(saved) if isinstance(saved, list) else []
    while True:
        choice = forms.alert(
            "Recursive texture search folders:\n\n{}\n\n"
            "Preview does not edit the model.".format("\n".join(roots) or "(none)"),
            title="Relink Textures",
            options=["Preview relinks", "Add folder", "Remove folder", "Cancel"])
        if choice == "Preview relinks":
            if roots:
                config.texture_folders = roots
                script.save_config()
                return roots
            forms.alert("Add at least one search folder first.")
        elif choice == "Add folder":
            folder = forms.pick_folder(title="Texture search folder (recursive)")
            if folder and folder.lower() not in [root.lower() for root in roots]:
                roots.append(folder)
        elif choice == "Remove folder":
            selected = forms.SelectFromList.show(
                roots, title="Remove search folders", multiselect=True)
            if selected:
                roots = [root for root in roots if root not in selected]
        else:
            return None


def main():
    doc = HOST_APP.doc
    if doc is None or doc.IsReadOnly or doc.IsModifiable:
        forms.alert("Open an editable document with no active transaction first.")
        return
    roots = choose_roots(script.get_config())
    if not roots:
        return
    output = script.get_output()
    resolution_roots = list(roots)
    if doc.PathName:
        resolution_roots.append(os.path.dirname(doc.PathName))
    # These defaults can prove a relative path valid, never prove it missing.
    common = os.environ.get("CommonProgramFiles", "")
    if common:
        textures = os.path.join(common, "Autodesk Shared", "Materials", "Textures")
        resolution_roots.append(textures)
        for version in ("1", "2", "3", "4"):
            resolution_roots.append(os.path.join(textures, version, "Mats"))

    try:
        with forms.ProgressBar(
                title="Read-only texture discovery - Cancel leaves model unchanged",
                cancellable=True, indeterminate=True) as progress:
            ticks = [0]

            def poll():
                ticks[0] += 1
                progress.update_progress(ticks[0], ticks[0] + 1)
                return progress.cancelled

            index, errors = build_index(roots, poll)
            assets, asset_errors = collect_assets(doc, DB, poll)
            plan = make_plan(assets, index, resolution_roots, poll)
    except Cancelled:
        forms.alert("Cancelled. No model changes.")
        return
    errors.extend(asset_errors)
    output.print_table(
        [[", ".join(row["materials"]), row["id"].ToString(),
          row["current"] or "(empty)", row["state"],
          row["replacement"] or "\n".join(row["candidates"]) or "(none)"]
         for row in plan],
        columns=["Materials", "Appearance asset", "Current path",
                 "Status (missing / preserved)", "Replacement / ambiguous candidates"],
        title="READ-ONLY PREVIEW - only 'replace' rows will change")
    if errors:
        output.print_table([[error] for error in errors],
                           columns=["Discovery errors (not silently ignored)"])
    output.show()

    def confirm(count):
        return forms.alert(
            "Preview is in the pyRevit output window. Review all affected materials, "
            "current paths and replacement paths before proceeding.\n\n"
            "Change {} missing texture path(s)?\n"
            "{} discovery error(s); {} ambiguous path(s) skipped.\n"
            "Existing, inaccessible and unresolved relative paths are preserved.\n"
            "All changes form one Undo operation.".format(
                count, len(errors),
                sum(row["state"] == "ambiguous" for row in plan)),
            title="Confirm texture relinks", ok=False, yes=True, no=True)

    result = apply_plan(doc, DB, plan, resolution_roots, confirm)
    if result["errors"]:
        output.print_table([[error] for error in result["errors"]],
                           columns=["Edit failures (rolled back)"])
    forms.alert(
        "{}Changed: {} texture paths\nSkipped: {}\nFailed: {}\n"
        "Discovery errors: {}\nSee output for details.".format(
            "Cancelled. No model changes.\n" if result["cancelled"] else "",
            result["changed"], result["skipped"], result["failed"], len(errors)),
        title="Relink Textures results")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        script.get_logger().exception("Relink Textures failed")
        forms.alert("Relink Textures stopped: {}\nSee output for details.".format(error))
