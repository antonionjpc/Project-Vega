"""Stub-based checks for the Family Test bundle and its shared helpers."""

import ast
import importlib.util
import os
import pathlib
import sys
import types
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import Mock, patch


ROOT = pathlib.Path(__file__).resolve().parents[1]
BUNDLE = (
    ROOT
    / "extensions"
    / "JPC Admin.extension"
    / "Vega Admin.tab"
    / "Family Fixes.panel"
    / "Family Test.pushbutton"
)


def load_paramutils():
    db = types.SimpleNamespace(
        StorageType=types.SimpleNamespace(
            Double="Double",
            Integer="Integer",
            String="String",
            ElementId="ElementId",
        ),
        SpecTypeId=types.SimpleNamespace(Angle=object()),
    )
    pyrevit = types.ModuleType("pyrevit")
    pyrevit.DB = db
    revit = types.ModuleType("pyrevit.revit")
    revit.is_yesno_parameter = lambda definition: definition.is_yesno
    revit.query = types.SimpleNamespace(
        get_family_label_parameters=lambda doc: doc.label_parameters
    )
    compat = types.ModuleType("pyrevit.compat")
    compat.get_elementid_value_func = lambda: lambda element_id: element_id.value

    modules = {
        "pyrevit": pyrevit,
        "pyrevit.revit": revit,
        "pyrevit.compat": compat,
    }
    source = BUNDLE / "famslide_paramutils.py"
    with patch.dict(sys.modules, modules):
        spec = importlib.util.spec_from_file_location(
            "_family_test_paramutils_under_test", source
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return module, db


class FakeElementId:
    def __init__(self, value):
        self.value = value


class FakeParameter:
    def __init__(
        self,
        name,
        element_id,
        storage_type,
        *,
        is_yesno=False,
        is_angle=False,
        formula=None,
        locked=False,
        associated=False,
    ):
        angle_type = object()
        self.Definition = types.SimpleNamespace(
            Name=name,
            is_yesno=is_yesno,
            GetDataType=lambda: angle_type if is_angle else None,
        )
        self.Id = FakeElementId(element_id)
        self.StorageType = storage_type
        self.IsInstance = False
        self.Formula = formula
        self.IsReadOnly = False
        self.locked = locked
        self.AssociatedParameters = types.SimpleNamespace(IsEmpty=not associated)


class ParameterClassificationTests(unittest.TestCase):
    def test_classification_tags_editability_and_ranges(self):
        paramutils, db = load_paramutils()
        width = FakeParameter("Width", 10, db.StorageType.Double)
        height = FakeParameter("Height", 11, db.StorageType.Double, locked=True)
        area = FakeParameter("Area", 12, db.StorageType.Double, formula="Width * Height")
        visible = FakeParameter(
            "Visible", 13, db.StorageType.Integer, is_yesno=True
        )
        builtin = FakeParameter("BuiltIn", -1, db.StorageType.Integer)
        unused = FakeParameter("Unused", 14, db.StorageType.String)
        doc = types.SimpleNamespace(label_parameters=[width])
        manager = types.SimpleNamespace(
            Parameters=[width, height, area, visible, builtin, unused],
            IsParameterLocked=lambda param: param.locked,
        )

        rows = paramutils.classify_parameters(doc, manager)
        rows_by_name = {row.name: row for row in rows}

        self.assertTrue(rows_by_name["Width"].in_use)
        self.assertTrue(rows_by_name["Width"].used_in_formula)
        self.assertTrue(rows_by_name["Height"].used_in_formula)
        self.assertTrue(rows_by_name["Height"].locked)
        self.assertFalse(rows_by_name["Height"].is_editable)
        self.assertTrue(rows_by_name["Area"].has_formula)
        self.assertFalse(rows_by_name["Area"].is_editable)
        self.assertEqual(rows_by_name["Visible"].group, "yesno")
        self.assertEqual(rows_by_name["BuiltIn"].group, "builtin")
        self.assertEqual(rows_by_name["Unused"].group, "value")
        self.assertEqual(rows_by_name["Width"].tags(), ["in_use", "used_in_formula", "type"])

        self.assertEqual(
            paramutils.default_range(rows_by_name["Width"], 4.0), (0.0, 12.0)
        )
        self.assertEqual(
            paramutils.default_range(rows_by_name["Unused"], -2.0), (-6.0, 0.0)
        )
        integer_row = types.SimpleNamespace(
            storage_type=db.StorageType.Integer, is_angle=False
        )
        self.assertEqual(paramutils.default_range(integer_row, 120), (0.0, 240.0))
        angle_row = types.SimpleNamespace(
            storage_type=db.StorageType.Double, is_angle=True
        )
        self.assertEqual(
            paramutils.default_range(angle_row, 1.0),
            (0.0, paramutils._TWO_PI),
        )


def load_actions(paramutils, db):
    refreshed = []
    revit = types.SimpleNamespace(
        uidoc=types.SimpleNamespace(RefreshActiveView=lambda: refreshed.append(True))
    )

    class FakeTransaction:
        def __init__(self, name, doc=None):
            self.name = name

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

    script = types.SimpleNamespace(get_logger=lambda: Mock())
    pyrevit = types.ModuleType("pyrevit")
    pyrevit.revit = revit
    pyrevit.script = script
    pyrevit.DB = db
    revit_module = types.ModuleType("pyrevit.revit")
    revit_module.Transaction = FakeTransaction

    modules = {
        "pyrevit": pyrevit,
        "pyrevit.revit": revit_module,
        "pyrevit.script": script,
        "famslide_paramutils": paramutils,
    }
    source = BUNDLE / "famslide_actions.py"
    with patch.dict(sys.modules, modules):
        spec = importlib.util.spec_from_file_location(
            "_family_test_actions_under_test", source
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return module, refreshed


class ParameterActionTests(unittest.TestCase):
    def test_shuffle_sets_editable_values_and_refreshes(self):
        paramutils, db = load_paramutils()
        actions, refreshed = load_actions(paramutils, db)
        double_param = object()
        yesno_param = object()
        readonly_param = object()

        class FakeType:
            def AsDouble(self, param):
                return 2.0

        class FakeFamilyManager:
            CurrentType = FakeType()

            def __init__(self):
                self.values = {}

            def Set(self, param, value):
                self.values[param] = value

        manager = FakeFamilyManager()
        rows = [
            types.SimpleNamespace(
                param=double_param,
                is_editable=True,
                group="value",
                storage_type=db.StorageType.Double,
                is_angle=False,
            ),
            types.SimpleNamespace(
                param=yesno_param,
                is_editable=True,
                group="yesno",
                storage_type=db.StorageType.Integer,
                is_angle=False,
            ),
            types.SimpleNamespace(
                param=readonly_param,
                is_editable=False,
                group="value",
                storage_type=db.StorageType.Double,
                is_angle=False,
            ),
        ]
        with patch.object(actions.random, "uniform", return_value=3.5), patch.object(
            actions.random, "randint", return_value=1
        ):
            actions.shuffle_parameter_values(object(), manager, rows)

        self.assertEqual(manager.values, {double_param: 3.5, yesno_param: 1})
        self.assertEqual(refreshed, [True])

    def test_delete_unused_skips_protected_rows(self):
        paramutils, db = load_paramutils()
        actions, refreshed = load_actions(paramutils, db)
        candidates = [
            types.SimpleNamespace(
                name="Unused",
                param=object(),
                is_builtin=False,
                in_use=False,
                has_formula=False,
                used_in_formula=False,
                is_associated=False,
            ),
            types.SimpleNamespace(
                name="Dimension",
                param=object(),
                is_builtin=False,
                in_use=True,
                has_formula=False,
                used_in_formula=False,
                is_associated=False,
            ),
            types.SimpleNamespace(
                name="Formula",
                param=object(),
                is_builtin=False,
                in_use=False,
                has_formula=True,
                used_in_formula=False,
                is_associated=False,
            ),
            types.SimpleNamespace(
                name="Associated",
                param=object(),
                is_builtin=False,
                in_use=False,
                has_formula=False,
                used_in_formula=False,
                is_associated=True,
            ),
        ]

        class FakeFamilyManager:
            def __init__(self):
                self.removed = []

            def RemoveParameter(self, param):
                self.removed.append(param)

        manager = FakeFamilyManager()
        actions.delete_unused_parameters(object(), manager, candidates)

        self.assertEqual(manager.removed, [candidates[0].param])
        self.assertEqual(refreshed, [True])


class DisplayToggleTests(unittest.TestCase):
    def test_toggles_queue_refresh_without_direct_revit_access(self):
        source = BUNDLE / "script.py"
        tree = ast.parse(source.read_text(encoding="utf-8"))
        window_class = next(
            node for node in tree.body
            if isinstance(node, ast.ClassDef) and node.name == "FamSlideWindow"
        )
        for method_name, flag in (
            ("on_toggle_editable_click", "_show_editable_only"),
            ("on_toggle_labels_click", "_show_labels"),
        ):
            with self.subTest(handler=method_name):
                method = next(
                    node for node in window_class.body
                    if isinstance(node, ast.FunctionDef) and node.name == method_name
                )
                bridge = Mock()
                namespace = {
                    "events": types.SimpleNamespace(execute_in_revit_context=bridge)
                }
                isolated = ast.Module(body=[method], type_ignores=[])
                exec(compile(isolated, str(source), "exec"), namespace)
                refresh = Mock()
                window = types.SimpleNamespace(refresh_from_document=refresh)
                setattr(window, flag, False)

                namespace[method_name](window, None, None)

                self.assertTrue(getattr(window, flag))
                bridge.assert_called_once_with(refresh)
                refresh.assert_not_called()


class FamilyTestBundleTests(unittest.TestCase):
    def test_bundle_context_and_required_resources(self):
        bundle = (BUNDLE / "bundle.yaml").read_text(encoding="utf-8")
        self.assertIn("context: doc-family", bundle)
        self.assertIn("min_revit_version: 2022", bundle)
        self.assertIn("persistent: true", bundle)
        self.assertIn("en_us: Family Test", bundle)

        xaml_files = sorted(BUNDLE.glob("*.xaml"))
        self.assertEqual(
            [path.name for path in xaml_files],
            ["FamSlideWindow.ResourceDictionary.en_us.xaml", "FamSlideWindow.xaml"],
        )
        for path in xaml_files:
            with self.subTest(resource=path.name):
                ET.parse(str(path))

        base_xaml = ET.parse(str(BUNDLE / "FamSlideWindow.xaml")).getroot()
        self.assertEqual(base_xaml.get("Title"), "Family Test")
        self.assertTrue(
            any(
                element.get("Text") == "Family Test"
                for element in base_xaml.iter()
            )
        )
        self.assertTrue((BUNDLE / "icon.png").is_file())
        self.assertTrue((BUNDLE / "icon.dark.png").is_file())

    def test_user_facing_brand_is_family_test_and_internal_names_remain(self):
        bundle = (BUNDLE / "bundle.yaml").read_text(encoding="utf-8")
        self.assertNotIn("FamSlide", bundle)

        resource_files = list(BUNDLE.glob("FamSlideWindow.ResourceDictionary.*.xaml"))
        self.assertEqual(
            [path.name for path in resource_files],
            ["FamSlideWindow.ResourceDictionary.en_us.xaml"],
        )
        for path in resource_files:
            with self.subTest(resource=path.name):
                self.assertNotIn("FamSlide", path.read_text(encoding="utf-8"))
                root = ET.parse(str(path)).getroot()
                keys = {
                    element.get("{http://schemas.microsoft.com/winfx/2006/xaml}Key")
                    for element in root
                }
                self.assertIn("AlertFamilyEditorOnly", keys)
                self.assertIn("TooltipClose", keys)

        script = (BUNDLE / "script.py").read_text(encoding="utf-8")
        self.assertIn("class FamSlideWindow", script)
        self.assertIn('FamSlideWindow("FamSlideWindow.xaml")', script)
        self.assertNotIn('"FamSlide:', script)
        actions = (BUNDLE / "famslide_actions.py").read_text(encoding="utf-8")
        self.assertNotIn('"FamSlide:', actions)
        self.assertIn('"Family Test: Set ', script)
        self.assertIn('"Family Test: Shuffle Parameter Values"', actions)

    def test_locale_xaml_lookup_has_local_english_and_key_fallbacks(self):
        source_path = ROOT / "pyrevitlib" / "pyrevit" / "coreutils" / "applocales.py"
        source = source_path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        function = next(
            node
            for node in tree.body
            if isinstance(node, ast.FunctionDef)
            and node.name == "get_locale_string_from_xaml"
        )
        isolated = ast.Module(body=[function], type_ignores=[])
        default_locale = types.SimpleNamespace(locale_codes=["en_us"])
        current_locale = types.SimpleNamespace(locale_codes=["fr_fr"])
        namespace = {
            "os": os,
            "ET": ET,
            "DEFAULT_LOCALE": default_locale,
            "get_current_applocale": lambda: current_locale,
        }
        exec(compile(isolated, str(source_path), "exec"), namespace)
        lookup = namespace["get_locale_string_from_xaml"]

        class FakeElement:
            def __init__(self, key, text):
                self.key = key
                self.text = text

            def get(self, attribute):
                if attribute == "{http://schemas.microsoft.com/winfx/2006/xaml}Key":
                    return self.key

        class FakeRoot:
            def __init__(self, elements):
                self.elements = elements

            def iter(self, tag):
                return iter(self.elements)

        def parse_resource(path):
            if path.endswith(".fr_fr.xaml"):
                return types.SimpleNamespace(
                    getroot=lambda: FakeRoot([FakeElement("Greeting", "Bonjour")])
                )
            return types.SimpleNamespace(
                getroot=lambda: FakeRoot([FakeElement("Greeting", "Hello")])
            )

        with patch("os.path.isfile", return_value=True), patch(
            "xml.etree.ElementTree.parse", side_effect=parse_resource
        ):
            self.assertEqual(lookup("FamilyTest.xaml", "Greeting"), "Bonjour")

            def parse_fallback(path):
                if path.endswith(".fr_fr.xaml"):
                    return types.SimpleNamespace(
                        getroot=lambda: FakeRoot([FakeElement("Other", "Autre")])
                    )
                return types.SimpleNamespace(
                    getroot=lambda: FakeRoot([FakeElement("Greeting", "Hello")])
                )

            with patch("xml.etree.ElementTree.parse", side_effect=parse_fallback):
                self.assertEqual(lookup("FamilyTest.xaml", "Greeting"), "Hello")

                def parse_missing(path):
                    return types.SimpleNamespace(
                        getroot=lambda: FakeRoot([FakeElement("Other", "Autre")])
                    )

                with patch("xml.etree.ElementTree.parse", side_effect=parse_missing):
                    self.assertEqual(
                        lookup("FamilyTest.xaml", "MissingKey"), "MissingKey"
                    )


def load_window_position_helpers():
    source_path = ROOT / "pyrevitlib" / "pyrevit" / "script.py"
    tree = ast.parse(source_path.read_text(encoding="utf-8"))
    functions = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name in {"restore_window_position", "save_window_position"}
    ]
    startup_location = types.SimpleNamespace(Manual="Manual", CenterScreen="Center")
    namespace = {
        "EXEC_PARAMS": types.SimpleNamespace(command_name="Family Test"),
        "framework": types.SimpleNamespace(
            Windows=types.SimpleNamespace(
                WindowStartupLocation=startup_location
            )
        ),
        "coreutils": types.SimpleNamespace(
            is_box_visible_on_screens=lambda left, top, width, height: True
        ),
        "mlogger": Mock(),
    }
    module = ast.Module(body=functions, type_ignores=[])
    exec(compile(module, str(source_path), "exec"), namespace)
    return namespace, startup_location


class WindowPositionHelperTests(unittest.TestCase):
    def test_save_and_restore_window_position(self):
        helpers, startup_location = load_window_position_helpers()
        stored = []
        helpers["store_data"] = lambda key, data, this_project: stored.append(
            (key, data, this_project)
        )
        window = types.SimpleNamespace(
            Left=25,
            Top=50,
            ActualWidth=420,
            ActualHeight=760,
            Width=0,
            Height=0,
        )

        helpers["save_window_position"](window)
        self.assertEqual(
            stored,
            [
                (
                    "last_window_position_Family Test",
                    {"Left": 25, "Top": 50, "Width": 420, "Height": 760},
                    False,
                )
            ],
        )

        helpers["load_data"] = lambda key, this_project: {
            "Left": 100,
            "Top": 200,
            "Width": 500,
            "Height": 600,
        }
        self.assertTrue(helpers["restore_window_position"](window))
        self.assertEqual(window.WindowStartupLocation, startup_location.Manual)
        self.assertEqual((window.Left, window.Top), (100, 200))
        self.assertEqual((window.Width, window.Height), (500, 600))

    def test_unavailable_position_falls_back_to_center(self):
        helpers, startup_location = load_window_position_helpers()
        helpers["load_data"] = lambda key, this_project: {"Left": 1}
        helpers["coreutils"].is_box_visible_on_screens = (
            lambda left, top, width, height: False
        )
        window = types.SimpleNamespace(Width=420, Height=760)

        self.assertFalse(helpers["restore_window_position"](window))
        self.assertEqual(
            window.WindowStartupLocation, startup_location.CenterScreen
        )


if __name__ == "__main__":
    unittest.main()
