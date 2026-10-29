"""Focused, host-independent checks for the Vega Section Box Navigator port."""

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
    "UI.panel",
    "Section Box Navigator.pushbutton",
)
NAVIGATION = os.path.join(BUNDLE, "sectionbox_navigation.py")
LIFECYCLE = os.path.join(BUNDLE, "sectionbox_lifecycle.py")


def _load_module(name, path, db_stub=None):
    if db_stub is not None:
        pyrevit = types.ModuleType("pyrevit")
        pyrevit.DB = db_stub
        sys.modules["pyrevit"] = pyrevit
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakeXYZ(object):
    def __init__(self, x, y, z=0):
        self.X, self.Y, self.Z = x, y, z

    def __sub__(self, other):
        return FakeXYZ(self.X - other.X, self.Y - other.Y, self.Z - other.Z)

    def DotProduct(self, other):
        return self.X * other.X + self.Y * other.Y + self.Z * other.Z

    def GetLength(self):
        return (self.X ** 2 + self.Y ** 2 + self.Z ** 2) ** 0.5

    def Normalize(self):
        length = self.GetLength()
        if not length:
            raise ValueError("Cannot normalize zero vector")
        return FakeXYZ(self.X / length, self.Y / length, self.Z / length)


class FakeLine(object):
    def __init__(self, start, end):
        self.points = (start, end)

    def GetEndPoint(self, index):
        return self.points[index]


class FakeDB(object):
    XYZ = FakeXYZ
    Line = FakeLine


class NavigatorPortTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.navigation = _load_module(
            "vega_sbox_navigation_test", NAVIGATION, FakeDB
        )
        cls.lifecycle = _load_module(
            "vega_sbox_lifecycle_test", LIFECYCLE
        )

    def test_bundle_resources_and_runtime_metadata(self):
        bundle_yaml = os.path.join(BUNDLE, "bundle.yaml")
        with open(bundle_yaml, encoding="utf-8") as bundle_file:
            metadata = bundle_file.read()

        self.assertIn("min_revit_version: 2022", metadata)
        self.assertIn("engine:\n  persistent: true", metadata)
        expected_files = (
            "script.py",
            "sectionbox_geometry.py",
            "sectionbox_navigation.py",
            "sectionbox_utils.py",
            "sectionbox_lifecycle.py",
            "SectionBoxNavigator.xaml",
            "icon.png",
            "icon.dark.png",
        )
        for filename in expected_files:
            with self.subTest(filename=filename):
                self.assertTrue(os.path.isfile(os.path.join(BUNDLE, filename)))
        locales = [
            name
            for name in os.listdir(BUNDLE)
            if name.startswith("SectionBoxNavigator.ResourceDictionary.")
        ]
        self.assertEqual(
            locales, ["SectionBoxNavigator.ResourceDictionary.en_us.xaml"]
        )

    def test_direct_python_imports_are_available_in_port(self):
        expected = {
            "script.py": {
                "sectionbox_navigation",
                "sectionbox_utils",
                "sectionbox_geometry",
                "sectionbox_lifecycle",
                "sbox.sbox_actions",
            },
            "sectionbox_navigation.py": set(),
            "sectionbox_geometry.py": set(),
            "sectionbox_utils.py": set(),
        }
        for filename, imports in expected.items():
            path = os.path.join(BUNDLE, filename)
            with open(path, encoding="utf-8") as source_file:
                tree = ast.parse(source_file.read(), filename)
            actual = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module:
                    actual.add(node.module)
                elif isinstance(node, ast.Import):
                    actual.update(alias.name for alias in node.names)
            local_imports = {
                item for item in actual if item.startswith(("sectionbox_", "sbox"))
            }
            self.assertEqual(local_imports, imports)

        self.assertTrue(
            os.path.isfile(
                os.path.join(ROOT, "extensions", "JPC Vega.extension", "lib", "sbox", "sbox_actions.py")
            )
        )

    def test_known_upstream_helper_mismatches_are_resolved_locally(self):
        with open(NAVIGATION, encoding="utf-8") as source_file:
            navigation_source = source_file.read()
        with open(
            os.path.join(ROOT, "extensions", "JPC Vega.extension", "lib", "sbox", "sbox_actions.py"),
            encoding="utf-8",
        ) as source_file:
            sbox_source = source_file.read()

        self.assertNotIn("geom.intersect_curves", navigation_source)
        self.assertNotIn("detail_level=", sbox_source)
        self.assertNotIn("revit.query.get_elements_bounding_box", sbox_source)
        self.assertIn("_get_elements_bounding_box(selection, padding)", sbox_source)

    def test_level_navigation_skips_levels_inside_tolerance(self):
        levels = [
            types.SimpleNamespace(ProjectElevation=0.0),
            types.SimpleNamespace(ProjectElevation=10.0),
            types.SimpleNamespace(ProjectElevation=20.0),
        ]
        above = self.navigation.get_next_level_above(10.0, levels, 0.01)
        below = self.navigation.get_next_level_below(10.0, levels, 0.01)

        self.assertEqual(above[1], 20.0)
        self.assertEqual(below[1], 0.0)

    def test_grid_navigation_returns_nearest_forward_segment_hit(self):
        start = FakeXYZ(0, 0, 7)
        direction = FakeXYZ(1, 0, 0)
        farther = types.SimpleNamespace(
            Curve=FakeLine(FakeXYZ(8, -2), FakeXYZ(8, 2))
        )
        nearer = types.SimpleNamespace(
            Curve=FakeLine(FakeXYZ(3, -2), FakeXYZ(3, 2))
        )
        behind = types.SimpleNamespace(
            Curve=FakeLine(FakeXYZ(-2, -2), FakeXYZ(-2, 2))
        )

        grid, intersection = self.navigation.find_next_grid_in_direction(
            start, direction, [farther, behind, nearer], 1e-5
        )

        self.assertIs(grid, nearer)
        self.assertEqual((intersection.X, intersection.Y, intersection.Z), (3, 0, 7))

    def test_grid_navigation_rejects_parallel_and_zero_directions(self):
        start = FakeXYZ(0, 0)
        vertical = types.SimpleNamespace(
            Curve=FakeLine(FakeXYZ(3, -2), FakeXYZ(3, 2))
        )
        parallel = types.SimpleNamespace(
            Curve=FakeLine(FakeXYZ(-2, 3), FakeXYZ(2, 3))
        )

        self.assertEqual(
            self.navigation.find_next_grid_in_direction(
                start, FakeXYZ(0, 0), [vertical], 1e-5
            ),
            (None, None),
        )
        self.assertEqual(
            self.navigation.find_next_grid_in_direction(
                start, FakeXYZ(1, 0), [parallel], 1e-5
            ),
            (None, None),
        )

    def test_lifecycle_rejects_closed_disposed_and_stale_contexts(self):
        class ValidObject(object):
            IsValidObject = True

        document = ValidObject()
        view = ValidObject()
        view.Document = document
        lifecycle = self.lifecycle.ActionLifecycle()
        token = lifecycle.capture(document, view)

        self.assertTrue(lifecycle.accepts(token, document, view))
        self.assertFalse(lifecycle.accepts(token, ValidObject(), view))
        self.assertFalse(lifecycle.accepts(token, document, ValidObject()))
        view.IsValidObject = False
        self.assertFalse(lifecycle.accepts(token, document, view))

        view.IsValidObject = True
        lifecycle.close()
        self.assertFalse(lifecycle.accepts(token, document, view))

    def test_lifecycle_rejects_view_bound_to_another_document(self):
        class ValidObject(object):
            IsValidObject = True

        document = ValidObject()
        other_document = ValidObject()
        view = ValidObject()
        view.Document = other_document
        lifecycle = self.lifecycle.ActionLifecycle()
        token = lifecycle.capture(document, view)

        self.assertFalse(lifecycle.accepts(token, document, view))


if __name__ == "__main__":
    unittest.main()
