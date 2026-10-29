# -*- coding: utf-8 -*-

import webbrowser
import os
from pyrevit import script

__title__ = "Autodesk\nTroubleshooting"
__author__ = "Antonio Norsworthy | JPC Architects, LLC"
__doc__ = """Search advanced Revit diagnostics and troubleshooting articles.

Find solutions for crashes, model corruption, synchronization, and other Revit
issues from Autodesk support, Autodesk forums, and other sources:
- Use the search bar to filter the list
- Click an article to open it in your default web browser
"""

def main():
    """Open the searchable Autodesk Troubleshooting article index."""
    # Resolve paths relative to the installed clone without assuming C:\pyRevit
    script_dir = os.path.dirname(__file__)  # ...\Help Index.pushbutton

    # Strategy:
    # 1) Walk up to find the nearest parent that contains a 'docs' directory (ideal).
    # 2) Otherwise, walk up to find an 'extensions' directory and use its parent as clone root.
    pyrevit_clone_root = None
    current_path = script_dir
    while current_path and current_path != os.path.dirname(current_path):
        candidate_docs = os.path.join(current_path, 'docs')
        if os.path.isdir(candidate_docs):
            pyrevit_clone_root = current_path
            break
        # If we find 'extensions', its parent is likely the clone root
        if os.path.basename(current_path).lower() == 'extensions':
            pyrevit_clone_root = os.path.dirname(current_path)
            break
        current_path = os.path.dirname(current_path)
    
    if not pyrevit_clone_root:
        script.get_logger().error("Could not determine pyRevit clone directory")
        from pyrevit import forms
        forms.alert(
            title="Path Error",
            msg="Could not determine the pyRevit clone directory.\nPlease check the installation path."
        )
        return
    
    # Fail fast if docs directory is missing
    docs_dir = os.path.join(pyrevit_clone_root, "docs")
    if not os.path.isdir(docs_dir):
        from pyrevit import forms
        script.get_logger().error("Docs directory not found: {}".format(docs_dir))
        forms.alert(
            title="Documentation Missing",
            msg=(
                "JPCVega documentation folder was not found.\n\n"
                "Expected folder: {}\n\n"
                "Please ensure the deployed package includes the 'docs' folder."
            ).format(docs_dir)
        )
        return

    # Primary documentation path - searchable documented issues/solutions viewer
    primary_doc_path = os.path.join(docs_dir, "documented-issues.html")
    
    # Fallback documentation paths
    fallback_paths = [
        os.path.join(docs_dir, "Documented_Issues_v1.xml"),
        os.path.join(docs_dir, "v4_JPCVega Extensions Documentation.xml"),
        os.path.join(docs_dir, "diagnostics.xml"),
    ]
    
    # Debug: Print paths for troubleshooting
    script.get_logger().info("Script directory: {}".format(script_dir))
    script.get_logger().info("pyRevit clone root: {}".format(pyrevit_clone_root))
    script.get_logger().info("Docs dir: {}".format(docs_dir))
    script.get_logger().info("Primary doc path: {}".format(primary_doc_path))
    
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
                    primary_doc_path, pyrevit_clone_root)
    
    forms.alert(
        title="Documentation Error",
        msg=error_msg
    )

if __name__ == '__main__':
    main()