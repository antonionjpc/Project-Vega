"""
Tiny demo window using pyRevit's forms.WPFWindow to avoid the 'wpf/_wpf' dependency.
Loads XAML, applies shared styles, and wires drag/close/link handlers from VegaWpfBase.
"""

import os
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


class MyWindow(forms.WPFWindow, VegaWpfBase):
    """Window that uses pyRevit forms loader + shared handler mixin."""

    def __init__(self):
        xaml_path = os.path.join(os.path.dirname(__file__), 'window.xaml')
        # Load XAML via pyRevit's WPFWindow (no 'wpf' module needed)
        forms.WPFWindow.__init__(self, xaml_path)
        # Load shared styles/resources relative to this pushbutton folder
        self.add_wpf_resource(os.path.dirname(__file__))


if __name__ == '__main__':
    # Show the window modally in pyRevit
    MyWindow().ShowDialog()
