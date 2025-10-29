# -*- coding: utf-8 -*-
"""
Tiny demo window using pyRevit's forms.WPFWindow to avoid the 'wpf/_wpf' dependency.
Loads XAML, applies shared styles, and wires drag/close/link handlers from VegaWpfBase.
"""

import os
import clr
from pyrevit import forms

# Prefer package import; fall back to dynamic sys.path injection if needed
try:
    from ui.template_wpf import VegaWpfBase
except ImportError:
    import sys
    here = os.path.dirname(__file__)
    lib_dir = os.path.abspath(os.path.join(here, '..', '..', '..', 'lib'))
    ui_dir = os.path.join(lib_dir, 'ui')
    # Add lib root for package import
    if os.path.isdir(lib_dir) and lib_dir not in sys.path:
        sys.path.append(lib_dir)
    try:
        from ui.template_wpf import VegaWpfBase  # retry as package
    except ImportError:
        # Final fallback: add ui dir directly and import module
        if os.path.isdir(ui_dir) and ui_dir not in sys.path:
            sys.path.append(ui_dir)
        import template_wpf as _tw
        VegaWpfBase = _tw.VegaWpfBase


class PreviewWindow(forms.WPFWindow, VegaWpfBase):
    """Generic preview window that loads an arbitrary XAML file."""

    def __init__(self, xaml_path):
        # Load XAML via pyRevit's WPFWindow (no 'wpf' module needed)
        forms.WPFWindow.__init__(self, xaml_path)
        # Load shared styles/resources relative to the selected XAML file
        self.add_wpf_resource(os.path.dirname(xaml_path))


def _pick_xaml(start_dir):
    """Open a file picker for .xaml using pyRevit; fallback to WinForms dialog."""
    # First try pyRevit's picker (native file dialog wrapper)
    try:
        return forms.pick_file(file_ext='xaml', title='Select XAML file to preview', default_dir=start_dir)
    except TypeError:
        try:
            return forms.pick_file(file_ext='xaml', title='Select XAML file to preview')
        except Exception:
            pass
    # Fallback: .NET WinForms OpenFileDialog
    try:
        clr.AddReference('System.Windows.Forms')
        from System.Windows.Forms import OpenFileDialog, DialogResult
        dlg = OpenFileDialog()
        try:
            if start_dir and os.path.isdir(start_dir):
                dlg.InitialDirectory = start_dir
        except Exception:
            pass
        dlg.Filter = 'XAML files (*.xaml)|*.xaml|All files (*.*)|*.*'
        dlg.CheckFileExists = True
        dlg.Multiselect = False
        res = dlg.ShowDialog()
        if res == DialogResult.OK:
            return dlg.FileName
    except Exception:
        pass
    return None


def _discover_candidates():
    """Return a list of candidate XAML files to preview (common windows)."""
    here = os.path.dirname(__file__)
    root = os.path.abspath(os.path.join(here, '..', '..', '..', '..', '..'))
    candidates = []
    # Local demo window
    local_demo = os.path.join(here, 'window.xaml')
    if os.path.exists(local_demo):
        candidates.append(local_demo)
    # New Cloud Workshared Model windows (progress + confirm)
    cloud_btn = os.path.join(root, 'todo', 'beta.extension', 'beta.tab', 'beta1.panel', 'New Cloud Workshared Model.pushbutton')
    for name in ('progress.xaml', 'confirm_params.xaml'):
        p = os.path.join(cloud_btn, name)
        if os.path.exists(p):
            candidates.append(p)
    return candidates


if __name__ == '__main__':
    # Offer quick picks plus a Browse option
    candidates = _discover_candidates()
    menu = []
    index_to_path = {}
    for p in candidates:
        # Keep label ASCII-only for IronPython parser compatibility
        label = "{} - ({})".format(os.path.basename(p), os.path.dirname(p))
        menu.append(label)
        index_to_path[label] = p
    menu.append('Browse...')

    choice = forms.SelectFromList.show(menu, title='Select XAML to Preview', multiselect=False)
    xaml_path = None
    here = os.path.dirname(__file__)
    root = os.path.abspath(os.path.join(here, '..', '..', '..', '..', '..'))
    cloud_btn = os.path.join(root, 'todo', 'beta.extension', 'beta.tab', 'beta1.panel', 'New Cloud Workshared Model.pushbutton')
    cloud_progress = os.path.join(cloud_btn, 'progress.xaml')
    cloud_confirm = os.path.join(cloud_btn, 'confirm_params.xaml')
    local_demo = os.path.join(here, 'window.xaml')

    if choice is None:
        # Cancelled: default to local demo
        xaml_path = local_demo if os.path.exists(local_demo) else (cloud_progress if os.path.exists(cloud_progress) else cloud_confirm)
    elif choice == 'Browse...':
        # Try to start in the Cloud tool folder for convenience
        start_dir = cloud_btn if os.path.isdir(cloud_btn) else here
        xaml_path = _pick_xaml(start_dir)
        if not xaml_path:
            xaml_path = local_demo if os.path.exists(local_demo) else (cloud_progress if os.path.exists(cloud_progress) else cloud_confirm)
    else:
        xaml_path = index_to_path.get(choice)
        # Guard against missing mapping entries
        if not xaml_path:
            xaml_path = local_demo if os.path.exists(local_demo) else (cloud_progress if os.path.exists(cloud_progress) else cloud_confirm)
    # Normalize and validate
    if xaml_path:
        xaml_path = os.path.abspath(xaml_path)
    if (not xaml_path) or (not os.path.isfile(xaml_path)):
        # Offer a retry picker immediately
        xr = _pick_xaml(here)
        if xr and os.path.isfile(xr):
            xaml_path = os.path.abspath(xr)
        else:
            forms.alert('Failed to preview XAML: {}'.format(xaml_path), exitscript=False)
            raise SystemExit
    try:
        PreviewWindow(xaml_path).ShowDialog()
    except Exception:
        # As a fallback, try to show non-modally
        try:
            PreviewWindow(xaml_path).Show()
        except Exception:
            forms.alert('Failed to preview XAML: {}'.format(xaml_path), exitscript=False)
