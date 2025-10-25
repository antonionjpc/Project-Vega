# -*- coding: utf-8 -*-
"""
Tiny demo window that uses the my_WPF class template for a styled, draggable WPF Window in pyRevit.

Place this pushbutton in an active pyRevit extension and click it from the Vega Admin panel.
"""

from __future__ import print_function
import os
import clr
import wpf

clr.AddReference("System")
clr.AddReference("PresentationFramework")
clr.AddReference("PresentationCore")

from ui.template_wpf import VegaWpfBase


class MyWindow(VegaWpfBase):
    """Window that uses shared VegaWpfBase for handlers and resource loading."""

    def __init__(self):
        VegaWpfBase.__init__(self)
        # Load XAML into this instance
        xaml_path = os.path.join(os.path.dirname(__file__), 'window.xaml')
        wpf.LoadComponent(self, xaml_path)
        # Load shared styles/resources relative to this pushbutton folder
        self.add_wpf_resource(os.path.dirname(__file__))


if __name__ == '__main__':
    # When run as a standalone script in pyRevit, show the window modally
    win = MyWindow()
    win.ShowDialog()
