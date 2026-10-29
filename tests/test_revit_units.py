"""Tests for Revit unit helpers that can run outside Revit."""

import ast
import pathlib
import unittest
from unittest.mock import Mock


ROOT = pathlib.Path(__file__).resolve().parents[1]
UNIT_FUNCTIONS = {"get_unit_info", "format_length"}


class FakeHostApp:
    def __init__(self, version):
        self.version = version

    def is_newer_than(self, version):
        return self.version > version

    def is_older_than(self, version):
        return self.version < version


class FakeDocument:
    def __init__(self, units):
        self.units = units

    def GetUnits(self):
        return self.units


class FakeSymbol:
    def __init__(self, empty):
        self.empty = empty

    def Empty(self):
        return self.empty


class FakeFormatOptions:
    def __init__(self, unit, symbol):
        self.unit = unit
        self.symbol = symbol

    def GetUnitTypeId(self):
        return self.unit

    def GetSymbolTypeId(self):
        return self.symbol


class FakeUnits:
    def __init__(self, format_options=None):
        self.format_options = format_options

    def GetFormatOptions(self, spec_type_id):
        self.requested_spec = spec_type_id
        return self.format_options


class RevitUnitHelperTests(unittest.TestCase):
    def setUp(self):
        source_path = ROOT / "pyrevitlib" / "pyrevit" / "revit" / "units.py"
        source = source_path.read_text(encoding="utf-8")
        parsed = ast.parse(source)
        functions = [
            node
            for node in parsed.body
            if isinstance(node, ast.FunctionDef) and node.name in UNIT_FUNCTIONS
        ]
        isolated_module = ast.Module(body=functions, type_ignores=[])

        self.current_units = FakeUnits()
        self.current_doc = FakeDocument(self.current_units)
        self.length_spec = object()
        self.legacy_length_unit = object()
        self.format = Mock(return_value="formatted length")
        self.label_for_unit = Mock(return_value="unit label")
        self.label_for_symbol = Mock(return_value="symbol label")

        def operation(*args, **kwargs):
            return lambda function: function

        self.helpers = {
            "DOCS": type("Docs", (), {"doc": self.current_doc})(),
            "HOST_APP": FakeHostApp(2022),
            "automation": type("Automation", (), {"operation": operation})(),
            "DB": type(
                "DB",
                (),
                {
                    "UnitFormatUtils": type(
                        "UnitFormatUtils", (), {"Format": self.format}
                    ),
                    "SpecTypeId": type(
                        "SpecTypeId", (), {"Length": self.length_spec}
                    ),
                    "UnitType": type(
                        "UnitType", (), {"UT_Length": self.legacy_length_unit}
                    ),
                    "LabelUtils": type(
                        "LabelUtils",
                        (),
                        {
                            "GetLabelForUnit": self.label_for_unit,
                            "GetLabelForSymbol": self.label_for_symbol,
                        },
                    ),
                },
            ),
            "PyRevitException": type("PyRevitException", (Exception,), {}),
        }
        exec(compile(isolated_module, str(source_path), "exec"), self.helpers)

    def test_format_length_uses_legacy_args_for_revit_2021(self):
        units = FakeUnits()
        doc = FakeDocument(units)
        self.helpers["HOST_APP"] = FakeHostApp(2021)

        result = self.helpers["format_length"](12.5, doc=doc)

        self.assertEqual(result, "formatted length")
        self.format.assert_called_once_with(
            units=units,
            unitType=self.legacy_length_unit,
            value=12.5,
            maxAccuracy=False,
            forEditing=False,
        )

    def test_format_length_uses_forge_type_id_args_for_revit_2022_plus(self):
        for version in (2022, 2025):
            with self.subTest(revit_version=version):
                self.format.reset_mock()
                units = FakeUnits()
                doc = FakeDocument(units)
                self.helpers["HOST_APP"] = FakeHostApp(version)

                result = self.helpers["format_length"](3.25, doc=doc)

                self.assertEqual(result, "formatted length")
                self.format.assert_called_once_with(
                    units=units,
                    specTypeId=self.length_spec,
                    value=3.25,
                    forEditing=False,
                )

    def test_format_length_uses_default_document(self):
        self.helpers["format_length"](1.0)

        self.format.assert_called_once_with(
            units=self.current_units,
            specTypeId=self.length_spec,
            value=1.0,
            forEditing=False,
        )

    def test_get_unit_info_returns_unit_and_symbol_labels(self):
        unit = object()
        symbol = FakeSymbol(empty=False)
        spec_type_id = object()
        units = FakeUnits(FakeFormatOptions(unit, symbol))
        doc = FakeDocument(units)

        result = self.helpers["get_unit_info"](spec_type_id, doc=doc)

        self.assertEqual(result, (unit, "unit label", symbol, "symbol label"))
        self.assertIs(units.requested_spec, spec_type_id)
        self.label_for_unit.assert_called_once_with(unit)
        self.label_for_symbol.assert_called_once_with(symbol)

    def test_get_unit_info_empty_symbol_has_no_symbol_label(self):
        unit = object()
        symbol = FakeSymbol(empty=True)
        self.current_units.format_options = FakeFormatOptions(unit, symbol)

        result = self.helpers["get_unit_info"](self.length_spec)

        self.assertEqual(result, (unit, "unit label", symbol, None))
        self.label_for_unit.assert_called_once_with(unit)
        self.label_for_symbol.assert_not_called()
        self.assertIs(self.current_units.requested_spec, self.length_spec)

    def test_get_unit_info_rejects_pre_2022_revit(self):
        self.helpers["HOST_APP"] = FakeHostApp(2021)

        with self.assertRaisesRegex(
            self.helpers["PyRevitException"],
            "get_unit_info\\(\\) requires Revit 2022 or newer",
        ):
            self.helpers["get_unit_info"](self.length_spec)


if __name__ == "__main__":
    unittest.main()