"""Tests for shared compatibility helpers that can run outside Revit."""

import ast
import importlib.util
import pathlib
import sys
import types
import unittest
from unittest.mock import patch


ROOT = pathlib.Path(__file__).resolve().parents[1]


class FakeInt64(int):
    """Distinguishable stand-in for System.Int64."""


class FakeElementId:
    def __init__(self, value):
        self.value = value


class FakeClrList(list):
    def __init__(self, item_type):
        super().__init__()
        self.item_type = item_type

    def Add(self, item):
        if not isinstance(item, self.item_type):
            raise TypeError("Item does not match CLR list element type")
        self.append(item)


class FakeGenericList:
    def __class_getitem__(cls, item_type):
        return lambda: FakeClrList(item_type)


class CompatibilityHelperTests(unittest.TestCase):
    def test_elementid_constructor_uses_version_appropriate_integer(self):
        fake_system = types.ModuleType("System")
        fake_system.Int64 = FakeInt64
        fake_system.Environment = types.SimpleNamespace(
            Version=types.SimpleNamespace(Major=8)
        )

        fake_pyrevit = types.ModuleType("pyrevit")
        fake_pyrevit.__path__ = []
        fake_api = types.ModuleType("pyrevit.api")
        fake_api.DB = types.SimpleNamespace(ElementId=FakeElementId)
        fake_winreg = types.ModuleType("winreg")
        fake_requests = types.ModuleType("requests")

        with patch.dict(
            sys.modules,
            {
                "System": fake_system,
                "pyrevit": fake_pyrevit,
                "pyrevit.api": fake_api,
                "winreg": fake_winreg,
                "requests": fake_requests,
            },
        ):
            module_name = "_vega_compat_under_test"
            spec = importlib.util.spec_from_file_location(
                module_name, ROOT / "pyrevitlib" / "pyrevit" / "compat.py"
            )
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            for version, expected_type in (
                (2022, int),
                (2023, int),
                (2024, FakeInt64),
                (2025, FakeInt64),
            ):
                with self.subTest(revit_version=version):
                    module.__revit__ = types.SimpleNamespace(
                        Application=types.SimpleNamespace(VersionNumber=str(version))
                    )
                    constructor = module.get_elementid_from_value_func()
                    element_id = constructor(123456)
                    self.assertIs(type(element_id.value), expected_type)
                    self.assertEqual(element_id.value, 123456)

    def test_parameter_type_helpers_follow_revit_api_generation(self):
        source = (
            ROOT / "pyrevitlib" / "pyrevit" / "revit" / "db" / "__init__.py"
        ).read_text(encoding="utf-8")
        parsed = ast.parse(source)
        functions = [
            node
            for node in parsed.body
            if isinstance(node, ast.FunctionDef)
            and node.name in {"get_parameter_data_type", "is_yesno_parameter"}
        ]
        module = ast.Module(body=functions, type_ignores=[])

        yes_no = object()
        other_type = object()
        old_yes_no = object()
        old_other = object()

        class FakeHostApp:
            def __init__(self, version):
                self.version = version

            def is_newer_than(self, version, or_equal=False):
                return self.version > version or (or_equal and self.version == version)

        class FakeDefinition:
            def __init__(self, data_type=None, parameter_type=None, error=None):
                self.data_type = data_type
                self.ParameterType = parameter_type
                self.error = error

            def GetDataType(self):
                if self.error:
                    raise self.error
                return self.data_type

        fake_db = types.SimpleNamespace(
            SpecTypeId=types.SimpleNamespace(
                Boolean=types.SimpleNamespace(YesNo=yes_no)
            ),
            ParameterType=types.SimpleNamespace(YesNo=old_yes_no),
        )

        for version in (2021, 2022, 2023, 2024, 2025):
            with self.subTest(revit_version=version):
                helpers = {"HOST_APP": FakeHostApp(version), "DB": fake_db}
                exec(compile(module, "revit/db/__init__.py", "exec"), helpers)
                get_data_type = helpers["get_parameter_data_type"]
                is_yesno = helpers["is_yesno_parameter"]

                if version < 2022:
                    definition = FakeDefinition(
                        data_type=other_type, parameter_type=old_yes_no
                    )
                    self.assertIs(get_data_type(definition), old_yes_no)
                    self.assertTrue(is_yesno(definition))
                    self.assertFalse(
                        is_yesno(FakeDefinition(parameter_type=old_other))
                    )
                else:
                    definition = FakeDefinition(data_type=yes_no)
                    self.assertIs(get_data_type(definition), yes_no)
                    self.assertTrue(is_yesno(definition))
                    self.assertFalse(
                        is_yesno(FakeDefinition(data_type=other_type))
                    )

                self.assertFalse(is_yesno(None))
                if version == 2022:
                    with self.assertRaises(RuntimeError):
                        get_data_type(
                            FakeDefinition(error=RuntimeError("API failure"))
                        )

        all_names = next(
            node.value.elts
            for node in parsed.body
            if isinstance(node, ast.Assign)
            and any(
                isinstance(target, ast.Name) and target.id == "__all__"
                for target in node.targets
            )
        )
        exported = {ast.literal_eval(name) for name in all_names}
        self.assertIn("get_parameter_data_type", exported)
        self.assertIn("is_yesno_parameter", exported)

    def test_to_clr_list_preserves_type_order_and_empty_input(self):
        source = (ROOT / "pyrevitlib" / "pyrevit" / "framework.py").read_text(
            encoding="utf-8"
        )
        parsed = ast.parse(source)
        function = next(
            node
            for node in parsed.body
            if isinstance(node, ast.FunctionDef) and node.name == "to_clr_list"
        )
        isolated_module = ast.Module(body=[function], type_ignores=[])
        helpers = {"List": FakeGenericList}
        exec(compile(isolated_module, "framework.py", "exec"), helpers)
        to_clr_list = helpers["to_clr_list"]

        values = to_clr_list(int, [3, 1, 2])
        self.assertIsInstance(values, FakeClrList)
        self.assertIs(values.item_type, int)
        self.assertEqual(values, [3, 1, 2])
        self.assertEqual(to_clr_list(int, (value for value in (4, 5))), [4, 5])
        self.assertEqual(to_clr_list(int, []), [])


if __name__ == "__main__":
    unittest.main()