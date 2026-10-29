# -*- coding: utf-8 -*-
"""Safe relinking adapted from pyRevitTools Relink Textures (pyRevit 7.0.0.26278).

Original: pyRevitLabs / pyRevit contributors, under the repository MIT license.
Only confirmed, unambiguously missing absolute texture references are edited.
"""

import errno
import ntpath
import os
import stat


class Cancelled(Exception):
    """Read-only discovery was cancelled."""


def checkpoint(progress):
    if progress and progress():
        raise Cancelled()


def build_index(roots, progress=None):
    """Index all filenames once; return candidates and explicit traversal errors."""
    index, errors, seen_roots, seen_files = {}, [], set(), set()
    for root in roots:
        checkpoint(progress)
        root = os.path.abspath(os.path.expandvars(root))
        key = ntpath.normcase(os.path.realpath(root))
        if key in seen_roots:
            continue
        seen_roots.add(key)
        try:
            if not stat.S_ISDIR(os.stat(root).st_mode):
                raise ValueError("not a directory")
        except (OSError, ValueError) as error:
            errors.append("{}: {}".format(root, error))
            continue

        def onerror(error):
            errors.append("{}: {}".format(root, error))

        for directory, dirs, files in os.walk(root, onerror=onerror, followlinks=False):
            checkpoint(progress)
            dirs[:] = [name for name in dirs
                       if not os.path.islink(os.path.join(directory, name))]
            for name in files:
                checkpoint(progress)
                path = os.path.join(directory, name)
                key = ntpath.normcase(os.path.realpath(path))
                if key not in seen_files:
                    seen_files.add(key)
                    index.setdefault(name.lower(), []).append(path)
    checkpoint(progress)
    return index, errors


def path_state(value, roots):
    """Preserve existing alternatives and unresolved relative/library references.

    Revit does not expose a general bitmap resolver. Relative references cannot
    be proven missing without all of Revit's rendering search settings.
    """
    if not value:
        return "empty"
    uncertain = False
    for part in value.split("|"):
        path = os.path.expandvars(part.strip())
        if not path:
            uncertain = True
            continue
        # A rooted path without a drive still depends on Revit's resolution.
        absolute = bool(ntpath.splitdrive(path)[0]) and ntpath.isabs(path)
        candidates = [path] if absolute else [
            os.path.join(root, path) for root in roots]
        for candidate in candidates:
            try:
                if stat.S_ISREG(os.stat(candidate).st_mode):
                    return "existing"
                uncertain = True
            except OSError as error:
                if error.errno not in (errno.ENOENT, errno.ENOTDIR):
                    uncertain = True
        if not absolute:
            uncertain = True
    return "unresolved / inaccessible" if uncertain else "missing"


def bitmap_slots(asset, db, route=(), depth=0, progress=None):
    """Read bitmap routes, usable again on the edit scope's editable asset."""
    checkpoint(progress)
    if depth > 64:
        raise ValueError("Connected asset nesting exceeds safety limit")
    prop = asset.FindByName(db.Visual.UnifiedBitmap.UnifiedbitmapBitmap)
    slots = []
    if isinstance(prop, db.Visual.AssetPropertyString):
        slots.append((route, prop.Value))
    for idx in range(asset.Size):
        checkpoint(progress)
        prop = asset[idx]
        for conn in range(prop.NumberOfConnectedProperties):
            connected = prop.GetConnectedProperty(conn)
            if isinstance(connected, db.Visual.Asset):
                slots.extend(bitmap_slots(
                    connected, db, route + ((idx, conn),), depth + 1, progress))
    return slots


def collect_assets(doc, db, progress=None):
    """Group materials sharing an appearance asset before inspecting each once."""
    groups, errors = {}, []
    for material in db.FilteredElementCollector(doc).OfClass(db.Material):
        checkpoint(progress)
        try:
            asset_id = material.AppearanceAssetId
            if asset_id == db.ElementId.InvalidElementId:
                continue
            key = asset_id.ToString()
            if key not in groups:
                groups[key] = {"id": asset_id, "materials": []}
            groups[key]["materials"].append(material.Name)
        except Exception as error:
            errors.append("Material {}: {}".format(material.Id, error))
    assets = []
    for key in sorted(groups):
        checkpoint(progress)
        item = groups[key]
        try:
            element = doc.GetElement(item["id"])
            item["slots"] = bitmap_slots(
                element.GetRenderingAsset(), db, progress=progress)
            assets.append(item)
        except Cancelled:
            raise
        except Exception as error:
            errors.append("Asset {} ({}): {}".format(
                key, ", ".join(item["materials"]), error))
    return assets, errors


def make_plan(assets, index, roots, progress=None):
    """Produce a read-only preview including every discovered bitmap slot."""
    plan = []
    for asset in assets:
        for route, current in asset["slots"]:
            checkpoint(progress)
            state = path_state(current, roots)
            hits = []
            if state == "missing":
                # Multiple stored alternatives must not be replaced by guessing.
                if "|" in current:
                    state = "multiple alternatives; skipped"
                else:
                    filename = ntpath.basename(os.path.expandvars(current.strip()))
                    hits = index.get(filename.lower(), [])
                    state = ("replace" if len(hits) == 1 else
                             "ambiguous" if hits else "not found")
            plan.append({
                "id": asset["id"], "materials": asset["materials"],
                "route": route, "current": current, "state": state,
                "replacement": hits[0] if state == "replace" else "",
                "candidates": list(hits),
            })
    return plan


def apply_plan(doc, db, plan, roots, confirm):
    """Confirm before opening a transaction; roll back whole assets on failure."""
    result = {"changed": 0, "skipped": 0, "failed": 0,
              "errors": [], "cancelled": False}
    groups = {}
    for row in plan:
        if row["state"] == "replace":
            groups.setdefault(row["id"].ToString(), []).append(row)
        else:
            result["skipped"] += 1
    total = sum(len(rows) for rows in groups.values())
    if not total:
        return result
    if not confirm(total):
        result["cancelled"] = True
        result["skipped"] += total
        return result

    transaction = db.Transaction(doc, "Relink material textures")
    successful = 0
    try:
        if transaction.Start() != db.TransactionStatus.Started:
            raise RuntimeError("Could not start transaction")
        for key in sorted(groups):
            rows = groups[key]
            sub = db.SubTransaction(doc)
            scope = None
            try:
                if sub.Start() != db.TransactionStatus.Started:
                    raise RuntimeError("Could not start asset subtransaction")
                scope = db.Visual.AppearanceAssetEditScope(doc)
                editable = scope.Start(rows[0]["id"])
                for row in rows:
                    asset = editable
                    for idx, conn in row["route"]:
                        asset = asset[idx].GetConnectedProperty(conn)
                    prop = asset.FindByName(
                        db.Visual.UnifiedBitmap.UnifiedbitmapBitmap)
                    if prop.Value != row["current"]:
                        raise ValueError("Texture changed since preview")
                    if path_state(prop.Value, roots) != "missing":
                        raise ValueError("Texture is no longer proven missing")
                    if not os.path.isfile(row["replacement"]):
                        raise ValueError("Replacement disappeared since preview")
                    if not prop.IsValidValue(row["replacement"]):
                        raise ValueError("Revit rejected replacement path")
                    prop.Value = row["replacement"]
                scope.Commit(True)
                # Dispose the scope before ending its subtransaction.
                scope.Dispose()
                scope = None
                if sub.Commit() != db.TransactionStatus.Committed:
                    raise RuntimeError("Asset subtransaction did not commit")
                successful += len(rows)
            except Exception as error:
                if scope is not None:
                    scope.Dispose()
                    scope = None
                if sub.GetStatus() == db.TransactionStatus.Started:
                    sub.RollBack()
                result["failed"] += len(rows)
                result["errors"].append("Asset {} ({}): {}".format(
                    key, ", ".join(rows[0]["materials"]), error))
            finally:
                sub.Dispose()
        if successful:
            if transaction.Commit() != db.TransactionStatus.Committed:
                raise RuntimeError("Transaction did not commit; no changes counted")
            result["changed"] = successful
        else:
            transaction.RollBack()
    except Exception as error:
        if transaction.GetStatus() == db.TransactionStatus.Started:
            transaction.RollBack()
        result["changed"] = 0
        result["failed"] = total
        result["errors"].append("Transaction: {}".format(error))
    finally:
        transaction.Dispose()
    return result
