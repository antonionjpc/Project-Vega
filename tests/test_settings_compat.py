"""Host-free checks for the retained Settings attachment controls."""

import ast
import pathlib
import types
import unittest
from unittest.mock import Mock, call


ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (
    ROOT
    / "extensions"
    / "JPC Config.extension"
    / "Vega.tab"
    / "Config.panel"
    / "Settings.smartbutton"
    / "script.py"
)


def load_settings_helpers(namespace):
    tree = ast.parse(SOURCE.read_text(encoding="utf-8-sig"))
    nodes = []
    methods = {
        "_setup_addinfiles",
        "is_same_version_as_running",
        "update_addinfiles",
    }
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "available_revit_versions"
            for target in node.targets
        ):
            nodes.append(node)
        elif isinstance(node, ast.ClassDef) and node.name == "RevitVersionCB":
            nodes.append(node)
        elif isinstance(node, ast.ClassDef) and node.name == "SettingsWindow":
            node.bases = []
            node.body = [
                method
                for method in node.body
                if isinstance(method, ast.FunctionDef) and method.name in methods
            ]
            nodes.append(node)
    isolated = ast.Module(body=nodes, type_ignores=[])
    exec(compile(isolated, str(SOURCE), "exec"), namespace)
    return namespace


class SettingsAttachmentTests(unittest.TestCase):
    def setUp(self):
        self.attachments = types.SimpleNamespace(
            GetAttachments=Mock(return_value=[]),
            Attach=Mock(),
            Detach=Mock(),
        )
        self.products = Mock(return_value=[])
        self.fresh_clone = object()
        self.current = types.SimpleNamespace(
            Clone=self.fresh_clone, AttachmentType="CurrentUser"
        )
        self.config = types.SimpleNamespace(
            get_current_attachment=Mock(
                side_effect=lambda cached=True: (
                    types.SimpleNamespace(Clone=object(), AttachmentType="CurrentUser")
                    if cached
                    else self.current
                )
            )
        )
        self.alert = Mock()
        self.logger = Mock()
        self.namespace = load_settings_helpers(
            {
                "user_config": self.config,
                "HOST_APP": types.SimpleNamespace(version="2025"),
                "EXEC_PARAMS": types.SimpleNamespace(engine_ver="2712"),
                "TargetApps": types.SimpleNamespace(
                    Revit=types.SimpleNamespace(
                        RevitProduct=types.SimpleNamespace(
                            ListInstalledProducts=self.products
                        )
                    )
                ),
                "PyRevit": types.SimpleNamespace(
                    PyRevitAttachments=self.attachments,
                    PyRevitAttachmentType=types.SimpleNamespace(AllUsers="AllUsers"),
                ),
                "forms": types.SimpleNamespace(alert=self.alert),
                "logger": self.logger,
            }
        )
        self.window = self.namespace["SettingsWindow"]()
        self.window.get_locale_string = lambda key: " [{}]".format(key)
        self.window.availableEngines = types.SimpleNamespace(
            SelectedItem=types.SimpleNamespace(
                engine=types.SimpleNamespace(Version=2712)
            )
        )
        self.window.supported_revit_versions_CB = [
            self.namespace["RevitVersionCB"](version)
            for version in self.namespace["available_revit_versions"]
        ]

    def checkbox(self, version):
        return next(
            box
            for box in self.window.supported_revit_versions_CB
            if box.Version == version
        )

    def test_supported_versions_include_2027_and_preserve_legacy_years(self):
        self.assertEqual(
            self.namespace["available_revit_versions"],
            [str(year) for year in range(2027, 2016, -1)],
        )

    def test_setup_marks_installed_current_all_users_and_unattached(self):
        self.products.return_value = [
            types.SimpleNamespace(
                ProductYear=year, Name="Revit", BuildNumber="build", BuildTarget="x64"
            )
            for year in (2024, 2025, 2027)
        ]
        self.attachments.GetAttachments.return_value = [
            types.SimpleNamespace(
                Product=types.SimpleNamespace(ProductYear=year),
                AttachmentType=kind,
            )
            for year, kind in ((2024, "AllUsers"), (2025, "CurrentUser"))
        ]

        self.window._setup_addinfiles()

        current = self.checkbox("2025")
        self.assertTrue(current.IsEnabled)
        self.assertTrue(current.IsChecked)
        self.assertIn("RevitAttachment.Current", current.Content)
        locked = self.checkbox("2024")
        self.assertTrue(locked.IsChecked)
        self.assertFalse(locked.IsEnabled)
        self.assertIn("RevitAttachment.AllUsers", locked.Content)
        newest = self.checkbox("2027")
        self.assertTrue(newest.IsEnabled)
        self.assertFalse(newest.IsChecked)
        self.assertIn("RevitAttachment.NotAttached", newest.Content)
        missing = self.checkbox("2026")
        self.assertFalse(missing.IsEnabled)
        self.assertFalse(missing.IsChecked)
        self.assertIn("RevitAttachment.NotInstalled", missing.Content)
        self.attachments.Attach.assert_not_called()
        self.attachments.Detach.assert_not_called()

    def test_save_uses_fresh_attachment_clone(self):
        self.window.update_addinfiles()

        self.config.get_current_attachment.assert_called_once_with(cached=False)
        self.attachments.Attach.assert_called_once_with(
            2025, self.fresh_clone, 2712, False
        )
        self.alert.assert_not_called()

    def test_save_only_changes_enabled_version_controls(self):
        attached = self.checkbox("2026")
        attached.IsEnabled = True
        attached.IsChecked = True
        detached = self.checkbox("2024")
        detached.IsEnabled = True
        disabled = self.checkbox("2023")
        disabled.IsChecked = True

        self.window.update_addinfiles()

        self.assertEqual(
            self.attachments.Attach.call_args_list,
            [
                call(2025, self.fresh_clone, 2712, False),
                call(2026, self.fresh_clone, 2712, False),
            ],
        )
        self.attachments.Detach.assert_called_once_with(2024)

    def test_save_does_not_rewrite_all_users_attachment(self):
        self.current.AttachmentType = "AllUsers"
        self.window.update_addinfiles()

        self.attachments.Attach.assert_not_called()
        self.attachments.Detach.assert_not_called()
        self.alert.assert_not_called()

    def test_save_without_attachment_logs_error_and_does_not_write(self):
        self.current = None
        self.window.update_addinfiles()

        self.logger.error.assert_called_once_with(
            "Error determining current attached clone."
        )
        self.attachments.Attach.assert_not_called()
        self.attachments.Detach.assert_not_called()

    def test_save_without_selected_engine_does_not_write(self):
        self.window.availableEngines.SelectedItem = None
        self.window.update_addinfiles()

        self.attachments.Attach.assert_not_called()
        self.attachments.Detach.assert_not_called()
        self.alert.assert_not_called()

    def test_engine_change_requests_restart_and_uses_selected_version(self):
        self.window.availableEngines.SelectedItem.engine.Version = 342
        self.window.update_addinfiles()

        self.alert.assert_called_once_with(" [Engines.WasChanged]")
        self.attachments.Attach.assert_called_once_with(
            2025, self.fresh_clone, 342, False
        )

    def test_attachment_write_failure_propagates(self):
        self.attachments.Attach.side_effect = RuntimeError("write denied")

        with self.assertRaisesRegex(RuntimeError, "write denied"):
            self.window.update_addinfiles()

        self.attachments.Detach.assert_not_called()


if __name__ == "__main__":
    unittest.main()
