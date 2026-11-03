"""Verify active Vega and pinned pyRevit product-version surfaces."""

import ast
import hashlib
import io
import json
import os
from pathlib import Path
import re
import symtable
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
CORE = "7.0.0.26278"
BUILD = CORE + "+2233"
VEGA = "2.0.0"
ABOUT = (
    ROOT / "extensions" / "JPC Config.extension" / "Vega.tab" / "Config.panel"
    / "About.pushbutton" / "aboutscript.py"
)


class VersionReferenceTests(unittest.TestCase):
    def test_primary_markers_and_extension_versions(self):
        for path, version in (
            ("version", CORE), ("release/version", CORE),
            ("pyrevitlib/pyrevit/version", BUILD),
            ("deploy/install/version.txt", VEGA),
        ):
            with self.subTest(path=path):
                self.assertEqual((ROOT / path).read_text().strip(), version)
        for extension in ("JPC Config", "JPC Vega", "JPC Admin"):
            metadata = ROOT / "extensions" / (extension + ".extension") / "extension.json"
            self.assertEqual(json.loads(metadata.read_text())["version"], VEGA)
        self.assertFalse((ROOT / "deploy/install/1.2.2.txt").exists())

    def test_build_and_installer_metadata(self):
        for path, expected in (
            ("dev/Directory.Build.props", BUILD),
            ("release/pyrevit-common.props", CORE),
        ):
            root = ET.parse(ROOT / path).getroot()
            self.assertEqual(root.find(".//{*}Version").text, expected)
        for name in ("pyrevit", "pyrevit-admin", "pyrevit-cli", "pyrevit-cli-admin"):
            text = (ROOT / "release" / (name + ".iss")).read_text(encoding="utf-8")
            expected = CORE if "cli" in name else VEGA
            self.assertEqual(
                re.findall(r'^#define MyAppVersion "([^"]+)"$', text, re.M), [expected]
            )
            if "pyRevitVersion" in text:
                self.assertIn('#define pyRevitVersion "{}"'.format(CORE), text)
            self.assertNotRegex(text, r"(?m)^pyRevitVersion=")
        for name, expected in (("pyrevit.aip", VEGA), ("pyrevit-cli.aip", CORE)):
            tree = ET.parse(ROOT / "release" / name)
            self.assertEqual(
                tree.find(".//ROW[@Property='ProductVersion']").get("Value"), expected
            )

    def test_chocolatey_and_branch_references(self):
        metadata = ET.parse(ROOT / "release/choco/pyrevit-cli.nuspec").getroot()
        self.assertEqual(metadata.find(".//{*}version").text, CORE)
        self.assertIn("v" + BUILD.replace("+", "%2B"), metadata.find(".//{*}releaseNotes").text)
        install = (ROOT / "release/choco/tools/chocolateyinstall.ps1").read_text()
        self.assertIn("v" + BUILD.replace("+", "%2B"), install)
        binary = ROOT / "deploy/dependencies/7.x" / (
            "pyRevit_CLI_" + CORE + "_admin_signed.exe"
        )
        self.assertIn(hashlib.sha256(binary.read_bytes()).hexdigest().upper(), install)
        self.assertEqual(
            (ROOT / "release/.pyrevitargs").read_text().splitlines()[-2], "Vega-2.0"
        )
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("Version-2.0.0-blue", readme)
        self.assertIn("pyRevit-7.0.0-green", readme)

    def test_about_reads_vega_not_core_version_and_reports_invalid_metadata(self):
        source_text = ABOUT.read_text(encoding="utf-8")
        symbols = symtable.symtable(source_text, str(ABOUT), "exec")
        window = next(
            child for child in symbols.get_children()
            if child.get_name() == "AboutWindow"
        )
        constructor = next(
            child for child in window.get_children()
            if child.get_name() == "__init__"
        )
        self.assertTrue(constructor.lookup("os").is_global())
        source = ast.parse(source_text)
        helper = next(
            node for node in source.body
            if isinstance(node, ast.FunctionDef) and node.name == "get_vega_version"
        )
        namespace = {"os": os, "io": io, "json": json, "sys": sys}
        exec(compile(ast.Module(body=[helper], type_ignores=[]), str(ABOUT), "exec"), namespace)
        get_version = namespace["get_vega_version"]
        self.assertEqual(get_version(str(ABOUT.parent)), VEGA)
        with tempfile.TemporaryDirectory() as temp:
            extensions = Path(temp)
            metadata = extensions / "JPC Vega.extension" / "extension.json"
            metadata.parent.mkdir()
            bundle = extensions / "JPC Config.extension" / "Vega.tab" / "Config.panel" / "About.pushbutton"
            for value in (None, "", 7):
                metadata.write_text(json.dumps({"version": value}))
                with self.assertRaises(ValueError):
                    get_version(str(bundle))
            metadata.unlink()
            with self.assertRaises(IOError):
                get_version(str(bundle))
