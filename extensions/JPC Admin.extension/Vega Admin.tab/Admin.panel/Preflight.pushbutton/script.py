# -*- coding: utf-8 -*-

"""Run preflight checks on current model (refactored with styled WPF window)."""
# pylint: disable=invalid-name,broad-except,superfluous-parens,unused-argument
import os
from pyrevit import preflight
from pyrevit import forms
from pyrevit import script
from pyrevit import HOST_APP

# Styled output helpers (graceful fallback if unavailable)
try:
    from ui.output_style import ensure_css, banner, status  # type: ignore
except Exception:  # pragma: no cover - fallback paths
    def ensure_css(_=None):
        """Fallback no-op when shared output styling is unavailable."""
        return

    def banner(_output, text, kind='info'):
        """Fallback banner renderer using markdown only."""
        _output.print_md('**[%s]** %s' % (kind.upper(), text))

    def status(_output, label, value, kind='pending'):
        """Fallback status renderer using markdown only."""
        _output.print_md('*%s:* %s (%s)' % (label, value, kind.upper()))

# Attempt to import shared VegaWpfBase utilities (drag, close, etc.)
try:
    from ui.template_wpf import VegaWpfBase  # type: ignore
except Exception:
    # Fallback: try local lib path structure similar to TestWindow
    import sys
    here = os.path.dirname(__file__)
    lib_dir = os.path.abspath(os.path.join(here, '..', '..', '..', 'lib'))
    ui_dir = os.path.join(lib_dir, 'ui')
    if os.path.isdir(lib_dir) and lib_dir not in sys.path:
        sys.path.append(lib_dir)
    try:
        from ui.template_wpf import VegaWpfBase  # type: ignore
    except Exception:
        if os.path.isdir(ui_dir) and ui_dir not in sys.path:
            sys.path.append(ui_dir)
        try:
            import template_wpf as _tw  # type: ignore
            VegaWpfBase = _tw.VegaWpfBase  # type: ignore
        except Exception:
            VegaWpfBase = object  # graceful noop base


logger = script.get_logger()
output = script.get_output()


def _check_label(check):
    return getattr(check, 'name', None) or str(check)


def _extension_root_dir():
    return os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))


def _checks_dir():
    return os.path.join(_extension_root_dir(), 'checks')


def _extension_label():
    return os.path.splitext(os.path.basename(_extension_root_dir()))[0]


def _extension_source_label():
    try:
        return _extension_root_dir()
    except Exception:
        return 'Unknown extension source'


def _expected_check_scripts():
    checks_dir = _checks_dir()
    try:
        return sorted(
            os.path.join(checks_dir, item)
            for item in os.listdir(checks_dir)
            if item.lower().endswith('_check.py')
        )
    except Exception:
        return []


def _normalize_path(path):
    return os.path.normcase(os.path.normpath(path or ''))


def _load_extension_checks():
    checks_dir = _normalize_path(_checks_dir())
    expected_scripts = _expected_check_scripts()
    expected_set = set(_normalize_path(path) for path in expected_scripts)
    local_checks = []

    for check in preflight.get_all_preflight_checks():
        script_path = _normalize_path(getattr(check, 'script_path', None))
        if script_path and os.path.dirname(script_path) == checks_dir:
            local_checks.append(check)

    local_checks.sort(key=lambda check: _check_label(check).lower())
    loaded_set = set(_normalize_path(getattr(check, 'script_path', None)) for check in local_checks)
    missing_scripts = [path for path in expected_scripts if _normalize_path(path) in expected_set - loaded_set]
    return local_checks, missing_scripts


def _run_preflight(check):
    """Run a selected preflight check inside the shared styled report shell."""
    check_name = _check_label(check)
    ensure_css(output)

    banner(output, 'Running Preflight: {}'.format(check_name), kind='info')
    status(output, 'Source', _extension_source_label(), kind='active')
    try:
        logger.debug('Running preflight: {}'.format(check))
        preflight.run_preflight_check(check, doc=HOST_APP.doc, output=output)
        status(output, 'Result', check_name, kind='done')
        banner(output, 'Preflight Complete: {}'.format(check_name), kind='success')
        return True
    except Exception as ex:
        logger.error('Error running preflight check | {}'.format(ex))
        status(output, 'Result', 'Failed: {}'.format(ex), kind='fail')
        banner(output, 'Preflight Failed: {}'.format(check_name), kind='fail')
        raise


class PreflightWindow(forms.WPFWindow, VegaWpfBase):
    """Styled window listing all available preflight checks for selection/run."""

    def __init__(self, xaml_path, checks):
        forms.WPFWindow.__init__(self, xaml_path)
        # Load shared theme resources if available
        try:
            self.add_wpf_resource(os.path.dirname(xaml_path))  # type: ignore[attr-defined]
        except Exception:
            pass
        self._checks = checks or []
        self._bind_events()
        self._populate_checks()
        self._apply_accent_styles()
        # Enable scroll-on-hover across window
        try:
            from System.Windows import UIElement
            # Attach a routed handler so any child hover will trigger scroll
            self.AddHandler(UIElement.PreviewMouseWheelEvent, self._on_preview_mousewheel, True)
        except Exception:
            pass

    # ---- UI Wiring -----------------------------------------------------
    def _bind_events(self):
        try:
            if hasattr(self, 'RunButton'):
                self.RunButton.Click += self._run_selected
            if hasattr(self, 'CloseButton'):
                self.CloseButton.Click += self._close
            if hasattr(self, 'ChecksList'):
                self.ChecksList.SelectionChanged += self._selection_changed
        except Exception:
            pass

    def _populate_checks(self):
        try:
            if hasattr(self, 'ChecksList'):
                self.ChecksList.ItemsSource = self._checks
        except Exception:
            pass

    def _apply_accent_styles(self):
        """Apply accent background to Run button with safe fallback.

        If AccentActive resource exists, use it; otherwise apply #F0ABFF.
        """
        try:
            if hasattr(self, 'RunButton') and self.RunButton is not None:
                # Try to resolve AccentActive brush from resources
                try:
                    brush = self.RunButton.TryFindResource('AccentActive')
                except Exception:
                    brush = None
                if brush is not None:
                    self.RunButton.Background = brush
                else:
                    from System.Windows.Media import SolidColorBrush, Color
                    self.RunButton.Background = SolidColorBrush(Color.FromRgb(240, 171, 255))
        except Exception:
            pass

    # ---- Scrolling on hover ------------------------------------------
    def _on_preview_mousewheel(self, sender, e):
        try:
            sv = self._find_scrollviewer_under_mouse()
            if sv is not None:
                if e.Delta > 0:
                    sv.LineUp()
                else:
                    sv.LineDown()
                e.Handled = True
        except Exception:
            pass

    def _find_scrollviewer_under_mouse(self):
        try:
            from System.Windows.Input import Mouse
            from System.Windows.Media import VisualTreeHelper
            dobj = Mouse.DirectlyOver
            # climb visual tree to find nearest ScrollViewer
            while dobj is not None:
                # isinstance check via FullName to avoid type import hassles
                tname = dobj.GetType().FullName if hasattr(dobj, 'GetType') else ''
                if 'ScrollViewer' in tname:
                    return dobj
                try:
                    dobj = VisualTreeHelper.GetParent(dobj)
                except Exception:
                    break
        except Exception:
            pass
        return None

    # ---- Event Handlers ------------------------------------------------
    def _close(self, sender=None, args=None):  # noqa: D401,E251
        try:
            self.Close()
        except Exception:
            pass

    def _selection_changed(self, sender=None, args=None):  # noqa: D401,E251
        try:
            sel = self.ChecksList.SelectedItem if hasattr(self, 'ChecksList') else None
            if sel and hasattr(self, 'DetailsText'):
                # Attempt to expose description attribute; fall back to repr
                desc = getattr(sel, 'description', None) or getattr(sel, 'subtitle', None) or str(sel)
                # pad content to trigger scrollbar visibility if very short
                if len(desc) < 120:
                    desc = desc + '\n\n' + ' ' * 20
                self.DetailsText.Text = desc
                try:
                    if hasattr(self, 'DetailsScroll'):
                        self.DetailsScroll.ScrollToVerticalOffset(0)
                except Exception:
                    pass
        except Exception:
            pass

    def _run_selected(self, sender=None, args=None):  # noqa: D401,E251
        sel = None
        try:
            sel = self.ChecksList.SelectedItem if hasattr(self, 'ChecksList') else None
        except Exception:
            sel = None
        if not sel:
            forms.alert('Select a preflight check first.')
            return
        try:
            _run_preflight(sel)
            if hasattr(self, 'StatusText'):
                self.StatusText.Text = 'Completed: {}'.format(_check_label(sel))
        except Exception as ex:
            if hasattr(self, 'StatusText'):
                self.StatusText.Text = 'Failed: {}'.format(ex)
            forms.alert('Check failed. See log for details.')


def launch_preflight_window():
    """Load checks and show styled window; fallback to legacy picker on failure.

    Prints a styled banner introducing the session and a status line per check
    (name only) to give quick visibility into available items.
    """
    try:
        checks, missing_scripts = _load_extension_checks()
        if not checks:
            forms.alert('No valid preflight checks found.', exitscript=True)
            return
    except Exception as ex:
        logger.error('Failed loading preflight checks | {}'.format(ex))
        forms.alert('Error loading preflight checks. See log for details.', exitscript=True)
        return
    # Styled intro output
    ensure_css(output)
    banner(
        output,
        '{} Preflight Checks Loaded: {}'.format(_extension_label(), len(checks)),
        kind='info'
    )
    status(output, 'Source', _extension_source_label(), kind='active')
    for c in checks:
        # Use name attribute if present; fallback to string
        cname = _check_label(c)
        status(output, 'Check', cname, kind='pending')
    for missing_script in missing_scripts:
        missing_name = os.path.splitext(os.path.basename(missing_script))[0]
        logger.error('Skipped preflight check during discovery | {}'.format(missing_script))
        status(output, 'Skipped', missing_name, kind='fail')
    # Attempt new styled window
    xaml = script.get_bundle_file('PreflightWindow.xaml')
    if not os.path.exists(xaml):
        # Fallback to legacy selection if XAML missing
        _legacy_picker(checks)
        return
    try:
        PreflightWindow(xaml, checks).ShowDialog()
    except Exception as ex:
        logger.error('Styled preflight window failed | {}'.format(ex))
        _legacy_picker(checks)


def _legacy_picker(checks):
    """Legacy SelectFromList UI as fallback."""
    selected = forms.SelectFromList.show(
        checks,
        title='Select Preflight Check',
        button_name='Run Check',
        multiselect=False,
        info_panel=True,
        checked_only=True,
        height=400,
        width=750,
        item_template=forms.utils.load_ctrl_template(
            script.get_bundle_file('PreflightCheckTemplate.xaml')
        ),
    )
    if selected:
        try:
            _run_preflight(selected)
        except Exception:
            forms.alert('Check failed to run. See log for details.')


if __name__ == '__main__':
    launch_preflight_window()