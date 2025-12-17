# -*- coding: utf-8 -*-
"""
Reusable WPF helpers for pyRevit windows.

Place this in extensions/JPC Admin.extension/lib/ui/template_wpf.py
Import from pushbuttons as:
    from ui.template_wpf import VegaWpfBase

Then subclass VegaWpfBase, load your XAML, and call add_wpf_resource(dir_of_this_script).
"""

import os
import clr

clr.AddReference("System")
clr.AddReference("PresentationFramework")
clr.AddReference("PresentationCore")

from System import Uri
from System.Diagnostics.Process import Start
from System.Windows import Window, ResourceDictionary
from System.Windows.Input import MouseButtonState
from System.Windows.Window import DragMove


class VegaWpfBase(Window):
    """Base window with common helpers: drag-move, close, and hyperlink navigation.

    Usage:
        class MyWin(VegaWpfBase):
            def __init__(self):
                VegaWpfBase.__init__(self)
                wpf.LoadComponent(self, xaml_path)
                self.add_wpf_resource(os.path.dirname(__file__))
    """

    def add_wpf_resource(self, base_dir, rel_path=os.path.join('Resources', 'WPF_styles.xaml')):
        """Load a ResourceDictionary relative to base_dir (optional)."""
        try:
            path_styles = os.path.join(base_dir, rel_path)
            if os.path.exists(path_styles):
                r = ResourceDictionary()
                r.Source = Uri(path_styles)
                self.Resources = r
        except Exception:
            # Resources are optional; continue without them
            pass

    # GUI event handlers expected in XAML
    def button_close(self, sender, e):
        self.Close()

    def header_drag(self, sender, e):
        if e.LeftButton == MouseButtonState.Pressed:
            DragMove(self)

    def Hyperlink_RequestNavigate(self, sender, e):
        try:
            Start(e.Uri.AbsoluteUri)
        except Exception:
            pass
