"""Focused checks for the runtime engine search path."""

import ast
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = ROOT / "pyrevitlib" / "pyrevit" / "__init__.py"


def load_engines_dir_setup(engine_path):
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
    setup_nodes = []
    for node in tree.body:
        if isinstance(node, ast.If) and any(
            isinstance(child, ast.Name) and child.id == "ENGINES_DIR"
            for child in ast.walk(node)
        ):
            setup_nodes.append(node)
            break

    if not setup_nodes:
        raise AssertionError("ENGINES_DIR setup block was not found")

    isolated = ast.Module(body=setup_nodes, type_ignores=[])
    namespace = {
        "eng": type("Engine", (), {"EnginePath": engine_path})(),
    }
    exec(compile(isolated, str(SOURCE), "exec"), namespace)
    return namespace["ENGINES_DIR"]


class EnginePathResolutionTests(unittest.TestCase):
    def test_loaded_engine_uses_actual_loaded_assembly_directory(self):
        engine_path = r"C:\pyRevit\bin\netcore\engines\IPY2712PR"

        self.assertEqual(load_engines_dir_setup(engine_path), engine_path)

    def test_non_engine_context_keeps_path_unset(self):
        self.assertIsNone(load_engines_dir_setup(""))


if __name__ == "__main__":
    unittest.main()
