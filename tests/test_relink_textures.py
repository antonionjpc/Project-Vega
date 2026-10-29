"""Focused stdlib checks for the Vega-only Relink Textures port."""

import ast
import copy
import importlib.util
import os
from pathlib import Path
import shutil
import types
import unittest
from unittest.mock import MagicMock, Mock, patch
import uuid


ROOT = Path(__file__).resolve().parents[1]
BUNDLE = (ROOT / "extensions" / "JPC Admin.extension" / "Vega Admin.tab"
          / "Admin.panel" / "Links.pulldown" / "Relink Textures.pushbutton")
SPEC = importlib.util.spec_from_file_location("relink_core", BUNDLE / "relink_core.py")
core = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(core)


class Id:
    def __init__(self, value):
        self.value = value

    def ToString(self):
        return str(self.value)

    def __eq__(self, other):
        return isinstance(other, Id) and self.value == other.value


class Bitmap:
    def __init__(self, value, valid=True, fail_set=False):
        self._value = value
        self.valid = valid
        self.fail_set = fail_set
        self.NumberOfConnectedProperties = 0

    @property
    def Value(self):
        return self._value

    @Value.setter
    def Value(self, value):
        if self.fail_set:
            raise ValueError("setter failed")
        self._value = value

    def IsValidValue(self, value):
        return self.valid


class Connection:
    def __init__(self, *assets):
        self.assets = assets
        self.NumberOfConnectedProperties = len(assets)

    def GetConnectedProperty(self, idx):
        return self.assets[idx]


class Asset:
    def __init__(self, bitmap=None, *children):
        self.bitmap = bitmap
        self.properties = ([bitmap] if bitmap else []) + [
            Connection(child) for child in children]
        self.Size = len(self.properties)

    def FindByName(self, name):
        return self.bitmap

    def __getitem__(self, idx):
        return self.properties[idx]


def fake_api(assets):
    doc = types.SimpleNamespace(assets=assets)
    events = []
    status = types.SimpleNamespace(Started="started", Committed="committed",
                                   RolledBack="rolled back")

    class Transaction:
        def __init__(self, document, name=None):
            self.kind = "outer" if name else "sub"
            self.status = None

        def Start(self):
            self.snapshot = copy.deepcopy(doc.assets)
            self.status = status.Started
            events.append(self.kind + ":start")
            return self.status

        def GetStatus(self):
            return self.status

        def Commit(self):
            events.append(self.kind + ":commit")
            if self.kind == "outer" and getattr(doc, "fail_commit", False):
                self.RollBack()
                return status.RolledBack
            self.status = status.Committed
            return self.status

        def RollBack(self):
            doc.assets = self.snapshot
            self.status = status.RolledBack
            events.append(self.kind + ":rollback")

        def Dispose(self):
            events.append(self.kind + ":dispose")

    class Scope:
        def __init__(self, document):
            events.append("scope:create")

        def Start(self, asset_id):
            events.append("scope:start:" + asset_id.ToString())
            self.key = asset_id.value
            self.editable = copy.deepcopy(doc.assets[self.key])
            return self.editable

        def Commit(self, update):
            if self.key in getattr(doc, "fail_scope", []):
                raise RuntimeError("scope commit failed")
            doc.assets[self.key] = self.editable
            events.append("scope:commit")

        def Dispose(self):
            events.append("scope:dispose")

    db = types.SimpleNamespace(
        Transaction=Transaction, SubTransaction=Transaction, TransactionStatus=status,
        Visual=types.SimpleNamespace(
            Asset=Asset, AssetPropertyString=Bitmap, AppearanceAssetEditScope=Scope,
            UnifiedBitmap=types.SimpleNamespace(UnifiedbitmapBitmap="bitmap")))
    return doc, db, events


class RelinkTests(unittest.TestCase):
    def setUp(self):
        # Never use the OS temporary directory, even for test fixtures.
        self.scratch = ROOT / "tests" / (".relink-test-" + uuid.uuid4().hex)
        self.scratch.mkdir()
        self.addCleanup(shutil.rmtree, self.scratch)
        self.replacement = self.file("textures/stone.PNG")
        self.missing = str(self.scratch / "missing" / "stone.png")

    def file(self, relative):
        path = self.scratch / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"fixture")
        return str(path)

    def row(self, asset=1, route=(), current=None):
        return {"id": Id(asset), "materials": ["Material A", "Material B"],
                "route": route, "current": current or self.missing,
                "state": "replace", "replacement": self.replacement}

    def test_recursive_index_case_insensitive_and_overlapping_roots(self):
        other = self.file("textures/nested/caf\u00e9.JPG")
        index, errors = core.build_index(
            [str(self.scratch), str(self.scratch / "textures")])
        self.assertEqual(index["stone.png"], [self.replacement])
        self.assertEqual(index["caf\u00e9.jpg"], [other])
        self.assertEqual(errors, [])

    def test_invalid_root_and_file_root_explicitly_reported(self):
        index, errors = core.build_index(
            [str(self.scratch / "absent"), self.replacement])
        self.assertEqual(index, {})
        self.assertEqual(len(errors), 2)

    def test_access_error_is_reported(self):
        def denied(root, onerror, followlinks):
            onerror(PermissionError(13, "access denied", root))
            return iter([])
        with patch.object(core.os, "walk", denied):
            index, errors = core.build_index([str(self.scratch)])
        self.assertEqual(index, {})
        self.assertIn("access denied", errors[0])

    def test_cancel_at_start_and_mid_traversal(self):
        for threshold in (1, 3):
            calls = [0]

            def cancel():
                calls[0] += 1
                return calls[0] >= threshold

            with self.assertRaises(core.Cancelled):
                core.build_index([str(self.scratch)], cancel)

    def test_cancel_after_discovery_before_preview(self):
        with self.assertRaises(core.Cancelled):
            core.make_plan([{"id": Id(1), "materials": ["A"],
                             "slots": [((), self.missing)]}], {}, [], lambda: True)

    def test_duplicates_are_not_arbitrarily_selected(self):
        second = self.file("other/STONE.png")
        index, _ = core.build_index([str(self.scratch)])
        plan = core.make_plan([{"id": Id(1), "materials": ["A"],
                                "slots": [((), self.missing)]}], index, [])
        self.assertEqual(plan[0]["state"], "ambiguous")
        self.assertEqual(plan[0]["replacement"], "")
        self.assertEqual(set(plan[0]["candidates"]), {self.replacement, second})

    def test_existing_absolute_relative_and_pipe_alternatives_preserved(self):
        self.assertEqual(core.path_state(self.replacement, []), "existing")
        self.assertEqual(core.path_state(
            "textures\\stone.PNG", [str(self.scratch)]), "existing")
        self.assertEqual(core.path_state(
            self.missing + "|" + self.replacement, []), "existing")

    def test_unproven_relative_and_access_errors_never_count_as_missing(self):
        self.assertEqual(core.path_state("library\\stone.png", []),
                         "unresolved / inaccessible")
        with patch.object(core.os, "stat", side_effect=PermissionError(13, "denied")):
            self.assertEqual(core.path_state(self.missing, []),
                             "unresolved / inaccessible")

    def test_drive_relative_and_drive_less_rooted_paths_are_preserved(self):
        with patch.object(core.os, "stat", side_effect=FileNotFoundError(2, "missing")):
            for value in (r"C:library\stone.png", r"\library\stone.png",
                          "/library/stone.png"):
                with self.subTest(value=value):
                    self.assertEqual(core.path_state(value, []),
                                     "unresolved / inaccessible")

    def test_plan_missing_not_found_empty_and_existing(self):
        assets = [{"id": Id(1), "materials": ["A", "B"],
                   "slots": [((), self.missing), ((), ""), ((), self.replacement),
                             ((), str(self.scratch / "none.jpg"))]}]
        plan = core.make_plan(assets, {"stone.png": [self.replacement]}, [])
        self.assertEqual([row["state"] for row in plan],
                         ["replace", "empty", "existing", "not found"])
        self.assertEqual(plan[0]["materials"], ["A", "B"])
        self.assertEqual(plan[0]["replacement"], self.replacement)

    def test_candidate_lookup_uses_the_same_normalization_as_path_validation(self):
        variable_path = str(self.scratch / "missing" / "%RELINK_TEST_NAME%")
        with patch.dict(core.os.environ, {"RELINK_TEST_NAME": "stone.png"}):
            for current in ("  " + self.missing + "  ", variable_path):
                with self.subTest(current=current):
                    assets = [{"id": Id(1), "materials": ["A"],
                               "slots": [((), current)]}]
                    plan = core.make_plan(
                        assets, {"stone.png": [self.replacement]}, [])
                    self.assertEqual(plan[0]["state"], "replace")
                    self.assertEqual(plan[0]["current"], current)
                    self.assertEqual(plan[0]["replacement"], self.replacement)

    def test_nested_bitmap_routes_round_trip(self):
        asset = Asset(None, Asset(None, Asset(Bitmap(self.missing))))
        _, db, _ = fake_api({})
        self.assertEqual(core.bitmap_slots(asset, db),
                         [(((0, 0), (0, 0)), self.missing)])

    def test_nested_bitmap_discovery_can_be_cancelled(self):
        asset = Asset(None, Asset(None, Asset(Bitmap(self.missing))))
        _, db, _ = fake_api({})
        progress = Mock(side_effect=[False, False, True])
        with self.assertRaises(core.Cancelled):
            core.bitmap_slots(asset, db, progress=progress)
        self.assertEqual(progress.call_count, 3)

    def test_asset_discovery_propagates_nested_cancellation(self):
        doc, db, events = fake_api({1: Asset(Bitmap(self.missing))})
        db.Material = object
        db.ElementId = types.SimpleNamespace(InvalidElementId=Id(-1))
        db.FilteredElementCollector = Mock(return_value=types.SimpleNamespace(
            OfClass=lambda cls: [types.SimpleNamespace(
                Id=Id(10), Name="A", AppearanceAssetId=Id(1))]))
        doc.GetElement = Mock(return_value=Mock(
            GetRenderingAsset=lambda: doc.assets[1]))
        progress = Mock(return_value=False)
        with patch.object(core, "bitmap_slots", side_effect=core.Cancelled) as slots:
            with self.assertRaises(core.Cancelled):
                core.collect_assets(doc, db, progress)
        slots.assert_called_once_with(doc.assets[1], db, progress=progress)
        self.assertEqual(events, [])

    def test_shared_asset_collected_once_with_all_materials(self):
        doc, db, _ = fake_api({1: Asset(Bitmap(self.missing))})
        rendering = Mock(GetRenderingAsset=lambda: doc.assets[1])
        doc.GetElement = Mock(return_value=rendering)
        db.Material = object
        db.ElementId = types.SimpleNamespace(InvalidElementId=Id(-1))
        materials = [types.SimpleNamespace(
            Id=Id(i), Name=name, AppearanceAssetId=Id(1))
            for i, name in [(10, "A"), (11, "B")]]
        db.FilteredElementCollector = Mock(
            return_value=types.SimpleNamespace(OfClass=lambda cls: materials))
        assets, errors = core.collect_assets(doc, db)
        self.assertEqual(errors, [])
        self.assertEqual(len(assets), 1)
        self.assertEqual(assets[0]["materials"], ["A", "B"])
        doc.GetElement.assert_called_once()

    def test_discovery_failure_not_silently_treated_as_empty_asset(self):
        doc, db, _ = fake_api({})
        db.Material = object
        db.ElementId = types.SimpleNamespace(InvalidElementId=Id(-1))
        db.FilteredElementCollector = Mock(return_value=types.SimpleNamespace(
            OfClass=lambda cls: [types.SimpleNamespace(
                Id=Id(10), Name="Broken", AppearanceAssetId=Id(1))]))
        doc.GetElement = Mock(side_effect=RuntimeError("cannot read"))
        assets, errors = core.collect_assets(doc, db)
        self.assertEqual(assets, [])
        self.assertIn("cannot read", errors[0])

    def test_decline_and_closed_confirmation_are_no_op(self):
        for answer in (False, None):
            doc, db, events = fake_api({1: Asset(Bitmap(self.missing))})
            result = core.apply_plan(doc, db, [self.row()], [], lambda n: answer)
            self.assertEqual(events, [])
            self.assertEqual(result["changed"], 0)
            self.assertEqual(result["skipped"], 1)
            self.assertTrue(result["cancelled"])

    def test_no_candidates_never_confirms_or_opens_transaction(self):
        doc, db, events = fake_api({})
        row = self.row()
        row["state"] = "ambiguous"
        confirm = Mock()
        result = core.apply_plan(doc, db, [row], [], confirm)
        confirm.assert_not_called()
        self.assertEqual(events, [])
        self.assertEqual(result["skipped"], 1)

    def test_nested_edits_one_outer_transaction_and_scope_per_shared_asset(self):
        asset = Asset(None, Asset(Bitmap(self.missing)), Asset(Bitmap(self.missing)))
        doc, db, events = fake_api({1: asset})
        rows = [self.row(route=((0, 0),)), self.row(route=((1, 0),))]
        result = core.apply_plan(doc, db, rows, [], lambda n: n == 2)
        self.assertEqual(result["changed"], 2)
        self.assertEqual(events.count("outer:start"), 1)
        self.assertEqual(events.count("scope:start:1"), 1)
        self.assertEqual(doc.assets[1][0].GetConnectedProperty(0).bitmap.Value,
                         self.replacement)
        self.assertLess(events.index("scope:dispose"), events.index("sub:commit"))

    def test_setter_failure_rolls_back_entire_asset_but_other_asset_commits(self):
        first = Asset(None, Asset(Bitmap(self.missing)),
                      Asset(Bitmap(self.missing, fail_set=True)))
        doc, db, events = fake_api({1: first, 2: Asset(Bitmap(self.missing))})
        rows = [self.row(route=((0, 0),)), self.row(route=((1, 0),)),
                self.row(asset=2)]
        result = core.apply_plan(doc, db, rows, [], lambda n: True)
        self.assertEqual((result["changed"], result["failed"]), (1, 2))
        self.assertEqual(doc.assets[1][0].GetConnectedProperty(0).bitmap.Value,
                         self.missing)
        self.assertEqual(doc.assets[2].bitmap.Value, self.replacement)
        self.assertIn("sub:rollback", events)
        self.assertIn("setter failed", result["errors"][0])

    def test_scope_commit_failure_does_not_count_as_changed(self):
        doc, db, events = fake_api({1: Asset(Bitmap(self.missing))})
        doc.fail_scope = [1]
        result = core.apply_plan(doc, db, [self.row()], [], lambda n: True)
        self.assertEqual((result["changed"], result["failed"]), (0, 1))
        self.assertEqual(doc.assets[1].bitmap.Value, self.missing)
        self.assertIn("outer:rollback", events)
        self.assertEqual(events.count("scope:dispose"), 1)

    def test_outer_rollback_reverses_successes_and_corrects_counts(self):
        doc, db, _ = fake_api({1: Asset(Bitmap(self.missing))})
        doc.fail_commit = True
        result = core.apply_plan(doc, db, [self.row()], [], lambda n: True)
        self.assertEqual((result["changed"], result["failed"]), (0, 1))
        self.assertEqual(doc.assets[1].bitmap.Value, self.missing)

    def test_invalid_revit_value_and_stale_preview_are_failures(self):
        for bitmap in (Bitmap(self.missing, valid=False), Bitmap("changed elsewhere")):
            doc, db, _ = fake_api({1: Asset(bitmap)})
            result = core.apply_plan(doc, db, [self.row()], [], lambda n: True)
            self.assertEqual((result["changed"], result["failed"]), (0, 1))

    def test_replacement_disappearing_after_preview_rolls_back(self):
        doc, db, _ = fake_api({1: Asset(Bitmap(self.missing))})
        os.remove(self.replacement)
        result = core.apply_plan(doc, db, [self.row()], [], lambda n: True)
        self.assertEqual((result["changed"], result["failed"]), (0, 1))
        self.assertIn("disappeared", result["errors"][0])

    def test_current_texture_reappearing_after_preview_preserved(self):
        doc, db, _ = fake_api({1: Asset(Bitmap(self.missing))})
        Path(self.missing).parent.mkdir()
        Path(self.missing).write_bytes(b"existing")
        result = core.apply_plan(doc, db, [self.row()], [], lambda n: True)
        self.assertEqual((result["changed"], result["failed"]), (0, 1))
        self.assertEqual(doc.assets[1].bitmap.Value, self.missing)

    def test_ui_outputs_preview_before_edit_and_requires_explicit_yes(self):
        import sys
        output = Mock()
        forms = MagicMock()
        forms.alert.return_value = False
        doc = types.SimpleNamespace(
            IsReadOnly=False, IsModifiable=False, PathName="")
        pyrevit = types.ModuleType("pyrevit")
        pyrevit.DB = object()
        pyrevit.HOST_APP = types.SimpleNamespace(doc=doc)
        pyrevit.forms = forms
        pyrevit.script = Mock(get_output=Mock(return_value=output))
        spec = importlib.util.spec_from_file_location(
            "relink_ui_under_test", BUNDLE / "script.py")
        ui = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"pyrevit": pyrevit, "relink_core": core}):
            spec.loader.exec_module(ui)
        row = self.row()
        row["candidates"] = [self.replacement]
        with patch.object(ui, "choose_roots", return_value=[str(self.scratch)]), \
                patch.object(ui, "build_index", return_value=({}, [])), \
                patch.object(ui, "collect_assets", return_value=([], [])), \
                patch.object(ui, "make_plan", return_value=[row]):
            def apply(doc, db, plan, roots, confirm):
                output.print_table.assert_called_once()
                self.assertFalse(confirm(1))
                kwargs = forms.alert.call_args.kwargs
                self.assertTrue(kwargs["yes"])
                self.assertTrue(kwargs["no"])
                self.assertFalse(kwargs["ok"])
                return {"changed": 0, "skipped": 1, "failed": 0,
                        "errors": [], "cancelled": True}
            with patch.object(ui, "apply_plan", side_effect=apply):
                ui.main()
        preview = output.print_table.call_args.args[0][0]
        self.assertIn(self.missing, preview)
        self.assertIn(self.replacement, preview)

    def test_bundle_sources_avoid_python3_only_ast_constructs(self):
        forbidden = (ast.JoinedStr, ast.AnnAssign, ast.AsyncFunctionDef,
                     ast.NamedExpr, ast.YieldFrom)
        for filename in ("script.py", "relink_core.py"):
            tree = ast.parse((BUNDLE / filename).read_text(encoding="utf-8"))
            self.assertFalse(any(isinstance(node, forbidden) for node in ast.walk(tree)))


if __name__ == "__main__":
    unittest.main()
