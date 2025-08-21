# -*- coding: utf-8 -*-
import webbrowser
import os
from pyrevit import script

__title__ = "Help Docs"
__author__ = "Antonio Norsworthy: JPC Architects, LLC"
__doc__ = """Opens JPCVega documentation and user guides.

Click to access comprehensive documentation including:
- Extension features and capabilities
- Step-by-step usage guides
- Troubleshooting information
- Configuration options
"""

def main():
    """Open the JPCVega documentation in the default web browser."""
    
    # Get the extension's root directory
    script_dir = os.path.dirname(__file__)
    extension_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(script_dir))))
    
    # Primary documentation path - main interactive documentation
    primary_doc_path = os.path.join(extension_root, "docs", "directories.html")
    
    # Fallback documentation paths
    fallback_paths = [
        os.path.join(extension_root, "docs", "v1_JPCVega Extensions Documentation.html"),
        os.path.join(extension_root, "docs", "v4_JPCVega Extensions Documentation.html"),
        os.path.join(extension_root, "docs", "diagnostics.html")
    ]
    
    # Try to open primary documentation first
    if os.path.exists(primary_doc_path):
        try:
            file_url = "file:///" + primary_doc_path.replace(os.sep, '/')
            webbrowser.open(file_url)
            script.get_logger().info("Opened documentation: {}".format(primary_doc_path))
            return
        except (OSError, ImportError, AttributeError) as e:
            script.get_logger().error("Failed to open primary documentation: {}".format(e))
    
    # Try fallback documentation files
    for doc_path in fallback_paths:
        if os.path.exists(doc_path):
            try:
                file_url = "file:///" + doc_path.replace(os.sep, '/')
                webbrowser.open(file_url)
                script.get_logger().info("Opened fallback documentation: {}".format(doc_path))
                return
            except (OSError, ImportError, AttributeError) as e:
                script.get_logger().error("Failed to open fallback documentation: {}".format(e))
                continue
    
    # If no documentation found, show helpful error message
    script.get_logger().error("No documentation files found")
    from pyrevit import forms
    
    error_msg = ("JPCVega documentation files could not be located.\n\n"
                "Expected locations:\n"
                "• {}\n"
                "• {}\\docs\\\n\n"
                "Please ensure the documentation files are properly installed.").format(
                    primary_doc_path, extension_root)
    
    forms.alert(
        "Documentation Not Found",
        msg=error_msg,
        title="Documentation Error"
    )

if __name__ == '__main__':
    main()