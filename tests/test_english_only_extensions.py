"""English-only metadata and resource checks for the Vega-owned extensions."""

import ast
import os
import pathlib
import re
import types
import unittest
import xml.etree.ElementTree as ET


ROOT = pathlib.Path(__file__).resolve().parents[1]
EXTENSIONS = [
    ROOT / "extensions" / (name + ".extension")
    for name in ("JPC Config", "JPC Admin", "JPC Vega")
]
NON_ENGLISH_KEY = re.compile(
    r"^\s*(?:ko|ru|chinese_s|[a-z]{2}_[a-z]{2})\s*:", re.MULTILINE
)


class EnglishOnlyExtensionTests(unittest.TestCase):
    def test_yaml_has_no_non_english_locale_entries(self):
        count = 0
        for extension in EXTENSIONS:
            for path in extension.rglob("*"):
                if path.suffix not in (".yaml", ".yml"):
                    continue
                count += 1
                text = path.read_text(encoding="utf-8-sig")
                for match in NON_ENGLISH_KEY.finditer(text):
                    with self.subTest(bundle=str(path)):
                        self.assertEqual(match.group().strip().split(":")[0], "en_us")
        self.assertGreater(count, 100)

    def test_only_english_resource_dictionaries_remain(self):
        resources = [
            path
            for extension in EXTENSIONS
            for path in extension.rglob("*.ResourceDictionary.*.xaml")
        ]
        self.assertEqual(len(resources), 9)
        for path in resources:
            with self.subTest(resource=str(path)):
                self.assertTrue(path.name.endswith(".ResourceDictionary.en_us.xaml"))
                ET.parse(path)

    def test_english_resources_resolve_for_non_english_host(self):
        source = ROOT / "pyrevitlib" / "pyrevit" / "coreutils" / "applocales.py"
        tree = ast.parse(source.read_text(encoding="utf-8-sig"))
        function = next(
            node
            for node in tree.body
            if isinstance(node, ast.FunctionDef)
            and node.name == "get_locale_string_from_xaml"
        )
        namespace = {
            "os": os,
            "ET": ET,
            "DEFAULT_LOCALE": types.SimpleNamespace(locale_codes=["en_us"]),
            "get_current_applocale": lambda: types.SimpleNamespace(
                locale_codes=["fr_fr"]
            ),
        }
        exec(
            compile(ast.Module(body=[function], type_ignores=[]), str(source), "exec"),
            namespace,
        )
        lookup = namespace["get_locale_string_from_xaml"]
        tested = 0
        for extension in EXTENSIONS:
            for path in extension.rglob("*.ResourceDictionary.en_us.xaml"):
                base = str(path).replace(".ResourceDictionary.en_us.xaml", ".xaml")
                for element in ET.parse(path).getroot().iter():
                    if element.tag != "{clr-namespace:System;assembly=mscorlib}String":
                        continue
                    key = element.get("{http://schemas.microsoft.com/winfx/2006/xaml}Key")
                    with self.subTest(resource=path.name, key=key):
                        self.assertEqual(lookup(base, key), element.text)
                    tested += 1
        self.assertGreater(tested, 100)


if __name__ == "__main__":
    unittest.main()
