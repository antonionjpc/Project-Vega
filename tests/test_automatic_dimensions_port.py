"""Focused, host-independent checks for the Automatic Dimensions port."""

import ast
import importlib.util
import os
import sys
import types
import unittest


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUNDLE = os.path.join(
    ROOT,
    "extensions",
    "JPC Vega.extension",
    "Vega.tab",
    "Drawing Set.panel",
    "Automatic Dimensions.pushbutton",
)
SCRIPT = os.path.join(BUNDLE, "script.py")


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _import_revit_io(geometry):
    """Import the Revit adapter with only its import-time API names stubbed."""
    db = types.ModuleType("Autodesk.Revit.DB")
    db_names = (
        "UV",
        "XYZ",
        "Line",
        "Options",
        "FamilyInstance",
        "FamilyInstanceReferenceType",
        "FilteredElementCollector",
        "BuiltInCategory",
        "BuiltInParameter",
        "ElementId",
        "PlanViewPlane",
        "Reference",
        "ReferenceArray",
        "SpatialElementBoundaryLocation",
        "SpatialElementBoundaryOptions",
        "Wall",
        "WallKind",
    )
    for name in db_names:
        setattr(db, name, type(name, (object,), {}))

    revit = types.ModuleType("Autodesk.Revit")
    revit.DB = db
    autodesk = types.ModuleType("Autodesk")
    autodesk.Revit = revit
    stubs = {
        "Autodesk": autodesk,
        "Autodesk.Revit": revit,
        "Autodesk.Revit.DB": db,
        "dim_geometry": geometry,
    }
    previous = {name: sys.modules.get(name) for name in stubs}
    sys.modules.update(stubs)
    try:
        return _load_module(
            "automatic_dimensions_revit_io_test",
            os.path.join(BUNDLE, "dim_revit_io.py"),
        )
    finally:
        for name, module in previous.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module


def _imports(path):
    with open(path, encoding="utf-8") as source_file:
        tree = ast.parse(source_file.read(), path)
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module)
        elif isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
    return tree, found


def _function(tree, name):
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            return node
    raise AssertionError("Function not found: {0}".format(name))


def _call_names(node):
    names = set()
    for child in ast.walk(node):
        if not isinstance(child, ast.Call):
            continue
        func = child.func
        names.add(func.attr if isinstance(func, ast.Attribute) else func.id)
    return names


def _if_with_name(function_node, name):
    for node in ast.walk(function_node):
        if isinstance(node, ast.If) and isinstance(node.test, ast.Name):
            if node.test.id == name:
                return node
    raise AssertionError("if {0}: block not found".format(name))


class AutomaticDimensionsPortTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.geometry = _load_module(
            "automatic_dimensions_geometry_test",
            os.path.join(BUNDLE, "dim_geometry.py"),
        )
        cls.standards = _load_module(
            "automatic_dimensions_standards_test",
            os.path.join(BUNDLE, "dim_standards.py"),
        )
        cls.revit_io = _import_revit_io(cls.geometry)
        cls.script_tree, cls.script_imports = _imports(SCRIPT)

    def test_bundle_is_standalone_and_contains_ported_resources(self):
        self.assertEqual(os.path.basename(os.path.dirname(BUNDLE)), "Drawing Set.panel")
        expected_files = (
            "script.py",
            "dim_geometry.py",
            "dim_revit_io.py",
            "dim_standards.py",
            "AutoDimWindow.xaml",
            "bundle.yaml",
            "icon.png",
            "icon.dark.png",
        )
        for filename in expected_files:
            with self.subTest(filename=filename):
                self.assertTrue(os.path.isfile(os.path.join(BUNDLE, filename)))
        with open(os.path.join(BUNDLE, "bundle.yaml"), encoding="utf-8") as bundle_file:
            metadata = bundle_file.read()
        self.assertIn("context: doc-project", metadata)
        self.assertIn("Run a Dry run first", metadata)
        with open(
            os.path.join(BUNDLE, "dim_standards.py"), encoding="utf-8"
        ) as standards_file:
            standards = " ".join(standards_file.read().split())
        self.assertIn(
            "NOT been verified against a licensed primary NCS copy", standards
        )

    def test_direct_and_transitive_bundle_imports_resolve(self):
        self.assertEqual(
            self.script_imports,
            {
                "pyrevit",
                "pyrevit.revit.units",
                "dim_geometry",
                "dim_standards",
                "dim_revit_io",
            },
        )
        _, geometry_imports = _imports(os.path.join(BUNDLE, "dim_geometry.py"))
        _, standards_imports = _imports(os.path.join(BUNDLE, "dim_standards.py"))
        _, io_imports = _imports(os.path.join(BUNDLE, "dim_revit_io.py"))
        self.assertEqual(geometry_imports, {"__future__", "math"})
        self.assertEqual(standards_imports, {"__future__", "math"})
        self.assertEqual(io_imports, {"dim_geometry", "Autodesk.Revit.DB"})
        self.assertIs(self.revit_io.dim_geometry, self.geometry)

        units_path = os.path.join(ROOT, "pyrevitlib", "pyrevit", "revit", "units.py")
        _, unit_symbols = _imports(units_path)
        self.assertIn("pyrevit", unit_symbols)
        with open(units_path, encoding="utf-8") as units_file:
            units_tree = ast.parse(units_file.read(), units_path)
        self.assertTrue(any(
            isinstance(node, ast.FunctionDef) and node.name == "format_length"
            for node in units_tree.body
        ))

    def test_wall_run_geometry_and_room_scanline_are_pure(self):
        runs = self.geometry.order_segments(
            [
                ((0.0, 0.0), (10.0, 0.0)),
                ((10.0, 0.0), (10.0, 8.0)),
                ((10.0, 8.0), (0.0, 8.0)),
                ((0.0, 8.0), (0.0, 0.0)),
            ]
        )
        self.assertEqual(len(runs), 1)
        points, indices, closed = runs[0]
        self.assertTrue(closed)
        parts = self.geometry.split_runs(points, indices, closed)
        self.assertEqual(len(parts), 4)
        tiers = self.geometry.build_tiers(
            [(0.0, 0.0), (10.0, 0.0)], [(4.0, 0.0)]
        )
        self.assertEqual(tiers["axis"], "x")
        self.assertEqual(tiers["tier1"], [0.0, 4.0, 10.0])
        self.assertEqual(
            self.geometry.polygon_span_at(
                [(0, 0), (10, 0), (10, 8), (0, 8)], "x", 2
            ),
            ((0.0, 3), (10.0, 1)),
        )

    def test_offsets_and_scale_presets(self):
        self.assertEqual(
            self.geometry.tier_positions(10.0, 1.0, 2.0, 1.0, 3),
            [12.0, 13.0, 14.0],
        )
        self.assertEqual(self.geometry.snap_base_outward(10.0, 1.0, [10.5]), 10.5)
        self.assertEqual(self.geometry.snap_base_outward(10.0, -1.0, [9.5]), 9.5)
        self.assertEqual(self.standards.first_offset_for_scale(96), 0.5)
        self.assertEqual(self.standards.first_offset_for_scale(48), 0.75)
        self.assertEqual(self.standards.first_offset_for_scale(40), 0.75)
        self.assertEqual(self.standards.parse_paper_inches('1 1/2"'), 1.5)
        self.assertEqual(self.standards.parse_paper_inches("1-1/2"), 1.5)
        for invalid in ("-1", "-1/2", "nan", "inf", "1e309"):
            with self.subTest(invalid=invalid):
                self.assertIsNone(self.standards.parse_paper_inches(invalid))
        self.assertIsNone(self.standards.parse_paper_inches("Auto (by view scale)"))

    def test_dry_run_is_default_and_has_no_mutating_calls(self):
        init = _function(self.script_tree, "__init__")
        dry_default_found = False
        for node in ast.walk(init):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
                continue
            if node.func.attr == "get_option" and len(node.args) > 1:
                if (
                    isinstance(node.args[0], ast.Constant)
                    and node.args[0].value == "dry_run"
                    and isinstance(node.args[1], ast.Constant)
                    and node.args[1].value is True
                ):
                    dry_default_found = True
        self.assertTrue(dry_default_found)

        mutating_calls = {"Transaction", "NewDimension", "create_dimension_tier", "Delete"}
        interior = _function(self.script_tree, "run_interior")
        interior_dry = _if_with_name(interior, "dry")
        self.assertIn("show_interior_dry_run", _call_names(interior_dry))
        self.assertIsInstance(interior_dry.body[-1], ast.Return)
        self.assertFalse(mutating_calls.intersection(_call_names(interior_dry)))
        self.assertTrue(
            mutating_calls.intersection(_call_names(interior)),
            "The live interior path should remain available after the dry-run return.",
        )

        main = _function(self.script_tree, "main")
        exterior_dry = _if_with_name(main, "dry")
        self.assertIn("show_dry_run", _call_names(exterior_dry))
        self.assertIsInstance(exterior_dry.body[-1], ast.Return)
        self.assertFalse(mutating_calls.intersection(_call_names(exterior_dry)))
        self.assertTrue(
            mutating_calls.intersection(_call_names(main)),
            "The live exterior path should remain available after the dry-run return.",
        )


if __name__ == "__main__":
    unittest.main()
