"""Example preflight check"""
# You must import any modules you need within this script

def run_check(doc, output):
    """Main check logic"""
    import pyrevit
    from pyrevit import revit
    from pyrevit import forms
    output.print_md("# Running Example Check")
    # Access the Revit document using the 'doc' variable
    # Print results using the 'output' variable
    # Example:
    # for element in revit.doc.elements:
    #     output.print_md("Element: {}".format(element.Name))
    pass

if __name__ == '__main__':
    # The 'doc' and 'output' variables are provided by the main script
    run_check(doc, output)
