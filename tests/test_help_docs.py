"""Verify generated Vega help is portable and covers the integrated tools."""

import ast
import json
import struct
from html.parser import HTMLParser
from pathlib import Path
import unittest
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


class HelpPageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.embedded_data = []
        self.assets = []
        self.in_tree_data = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script":
            self.in_tree_data = attrs.get("id") == "tree-data"
            if attrs.get("src"):
                self.assets.append(attrs["src"])
        elif tag == "link" and attrs.get("href"):
            self.assets.append(attrs["href"])

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_tree_data = False

    def handle_data(self, data):
        if self.in_tree_data:
            self.embedded_data.append(data)


def walk(items, path=()):
    if not isinstance(items, list):
        raise AssertionError("Help children must remain arrays: {}".format(path))
    for item in items:
        item_path = path + (item["title"],)
        yield item_path, item
        yield from walk(item.get("children", []), item_path)


class HelpDocsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((DOCS / "tree-data.json").read_text(encoding="utf-8-sig"))
        cls.nodes = dict(walk(cls.data))
        cls.page = HelpPageParser()
        cls.page.feed((DOCS / "directories.html").read_text(encoding="utf-8-sig"))

    def test_embedded_and_standalone_tree_match(self):
        for name in ("directories.html", "tree-data.json"):
            self.assertNotIn(b"\r\n", (DOCS / name).read_bytes())
        self.assertEqual(
            json.loads("".join(self.page.embedded_data)), self.data
        )
        self.assertEqual(
            [item["title"] for item in self.data],
            ["JPC Admin", "JPC Vega", "JPC Config"],
        )

    def test_integrated_tools_have_english_descriptions_in_approved_locations(self):
        admin = ("JPC Admin", "Vega Admin")
        vega = ("JPC Vega", "Vega")
        expected = [
            admin + ("Admin", "Diagnostics", "Wipe AVF"),
            admin + ("Admin", "Diagnostics", "Wipe External Services"),
            admin + ("Admin", "Links", "Relink Textures"),
            admin + ("Family Fixes", "Family Test"),
            vega + ("Drawing set", "Automatic Dimensions"),
            vega + ("Drawing set", "3D Measure"),
            vega + ("UI", "Diagnose Invisibility"),
            vega + ("UI", "SectionBox Navigator"),
        ]
        for path in expected:
            with self.subTest(path=path):
                self.assertTrue(path in self.nodes, "Missing help entry: {}".format(path))
                description = self.nodes[path]["description"]
                self.assertGreater(len(description), 30)
                self.assertNotIn(description, ("|", ">", "|-", ">-"))
                self.assertNotRegex(
                    description, r"\b(?:de_de|fr_fr|chinese_s|ko|ru|pt_br):"
                )

    def test_icon_paths_are_portable_and_resolve(self):
        icons = [item["icon"] for item in self.nodes.values() if item.get("icon")]
        self.assertGreater(len(icons), 0)
        for icon in icons:
            with self.subTest(icon=icon):
                self.assertFalse(urlsplit(icon).scheme)
                self.assertTrue(icon.startswith("../extensions/"), icon)
                self.assertNotIn("\\", icon)
                self.assertNotIn("//", icon)
                self.assertTrue((DOCS / unquote(icon)).is_file(), icon)

    def test_family_commands_and_viewport_lineweight_are_standalone(self):
        families = ("JPC Vega", "Vega", "Families")
        expected = {
            "Cycle Types", "Load More Types", "Load Families",
            "Save Families", "Easy Swap", "InPlace to Loadable",
        }
        children = self.nodes[families]["children"]
        self.assertEqual({item["title"] for item in children}, expected)
        self.assertEqual(len(children), 6)
        self.assertTrue(all(not item.get("children") for item in children))
        viewport = ("JPC Vega", "Vega", "Drawing set", "Viewport Lineweight")
        self.assertIn(viewport, self.nodes)
        panel = (
            ROOT / "extensions" / "JPC Vega.extension" / "Vega.tab"
            / "Families.panel"
        )
        self.assertFalse((panel / "Family3.pulldown").exists())
        self.assertEqual(
            {path.stem for path in panel.glob("*.pushbutton")},
            {
                "Cycle Family Types", "Load More Types", "Load Families",
                "Save Families", "Easy Swap", "InPlace to Loadable",
            },
        )
        self.assertTrue(
            (panel / "Load Families.pushbutton" / "lib" / "family_utils.py").is_file()
        )

    def test_new_tool_icons_have_matching_light_and_dark_pngs(self):
        names = {
            "Wipe AVF", "Wipe External Services", "Relink Textures", "Family Test",
            "Automatic Dimensions", "3D Measure", "Diagnose Invisibility",
            "SectionBox Navigator",
        }
        found = set()
        for path, item in self.nodes.items():
            if path[-1] not in names:
                continue
            found.add(path[-1])
            with self.subTest(tool=path[-1]):
                icon = DOCS / unquote(item["icon"])
                light = icon.read_bytes()
                dark = icon.with_name("icon.dark.png").read_bytes()
                for data in (light, dark):
                    self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
                    self.assertEqual(struct.unpack(">II", data[16:24]), (96, 96))
                    self.assertEqual(data[25], 6)  # RGBA supports transparent corners.
                self.assertNotEqual(light, dark)
        self.assertEqual(found, names)

    def test_required_page_assets_exist(self):
        self.assertIn("style.css", self.page.assets)
        self.assertIn("script.js", self.page.assets)
        for asset in self.page.assets:
            with self.subTest(asset=asset):
                self.assertTrue((DOCS / asset).is_file())

    def test_user_descriptions_have_no_testing_status_boilerplate(self):
        for path, item in self.nodes.items():
            with self.subTest(path=path):
                self.assertNotRegex(
                    item.get("description", ""),
                    r"(?i)unvalidated|test in revit|test environment|"
                    r"not release.ready|validation pending|pending validation",
                )

    def test_tools_help_and_troubleshooting_have_distinct_titles_and_targets(self):
        config = ("JPC Config", "Vega", "Config")
        self.assertIn(config + ("Help Docs",), self.nodes)
        articles = [
            item for path, item in self.nodes.items()
            if path[:-1] == config
            and path[-1].replace("\n", " ") == "Autodesk Troubleshooting"
        ]
        self.assertEqual(len(articles), 1)
        self.assertIn("diagnostics", articles[0]["description"])
        panel = (
            ROOT / "extensions" / "JPC Config.extension" / "Vega.tab" / "Config.panel"
        )
        for bundle, target in (
            ("Help Docs.pushbutton", "directories.html"),
            ("Help Index.pushbutton", "documented-issues.html"),
        ):
            tree = ast.parse((panel / bundle / "script.py").read_text(encoding="utf-8-sig"))
            assignment = next(
                node for node in ast.walk(tree)
                if isinstance(node, ast.Assign)
                and any(
                    isinstance(name, ast.Name) and name.id == "primary_doc_path"
                    for name in node.targets
                )
            )
            self.assertEqual(ast.literal_eval(assignment.value.args[-1]), target)

    def test_no_unimplemented_issue_set_check_is_advertised(self):
        self.assertFalse(any(path[-1] == "Issue Set Check" for path in self.nodes))

    def test_ribbon_deployment_profiles_include_help(self):
        manifest = (ROOT / "pyRevitfile").read_text(encoding="utf-8-sig")
        deployments = ast.parse(manifest.split("[deployments]", 1)[1])
        profiles = {
            node.targets[0].id: ast.literal_eval(node.value)
            for node in deployments.body
            if isinstance(node, ast.Assign)
        }
        for name in ("corex", "base", "basepublic", "basex"):
            with self.subTest(profile=name):
                self.assertIn("docs", profiles[name])
                self.assertIn("bin", profiles[name])
                self.assertIn("pyrevitlib", profiles[name])


if __name__ == "__main__":
    unittest.main()
