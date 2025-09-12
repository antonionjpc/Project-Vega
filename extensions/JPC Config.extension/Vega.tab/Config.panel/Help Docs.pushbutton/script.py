# -*- coding: utf-8 -*-

# TODO
# Update this script to point to the directories.html,
# style.css, and other dependent files from the documentation
# Also, need to resolve a production friendly way to deploy
# these support files so the directories.html file is updated 
# with each package/clone update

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
    
    # Get the current script path to determine the clone directory
    script_dir = os.path.dirname(__file__)  # Help Docs.pushbutton
    
    # Navigate up to find the pyRevit root (C:\pyRevit\<clone>\)
    current_path = script_dir
    pyrevit_clone_root = None
    
    # Walk up the directory tree to find the pyRevit clone root
    while current_path and current_path != os.path.dirname(current_path):
        parent = os.path.dirname(current_path)
        if os.path.basename(parent).lower() == 'pyrevit' and os.path.dirname(parent) == 'C:\\':
            pyrevit_clone_root = current_path
            break
        current_path = parent
    
    # If we couldn't find it through path traversal, try to detect from script path
    if not pyrevit_clone_root:
        # Extract clone name from the known script path pattern
        # C:\pyRevit\<clone>\extensions\JPC Config.extension\...
        path_parts = script_dir.split(os.sep)
        if len(path_parts) >= 3 and path_parts[1].lower() == 'pyrevit':
            clone_name = path_parts[2]
            pyrevit_clone_root = os.path.join('C:', 'pyRevit', clone_name)
    
    if not pyrevit_clone_root:
        script.get_logger().error("Could not determine pyRevit clone directory")
        from pyrevit import forms
        forms.alert(
            title="Path Error",
            msg="Could not determine the pyRevit clone directory.\nPlease check the installation path."
        )
        return
    
    # Primary documentation path - main interactive documentation
    primary_doc_path = os.path.join(pyrevit_clone_root, "docs", "directories.html")
    
    # Fallback documentation paths
    fallback_paths = [
        os.path.join(pyrevit_clone_root, "docs", "v1_JPCVega Extensions Documentation.html"),
        os.path.join(pyrevit_clone_root, "docs", "v4_JPCVega Extensions Documentation.html"),
        os.path.join(pyrevit_clone_root, "docs", "diagnostics.html")
    ]
    
    # Debug: Print paths for troubleshooting
    script.get_logger().info("Script directory: {}".format(script_dir))
    script.get_logger().info("pyRevit clone root: {}".format(pyrevit_clone_root))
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