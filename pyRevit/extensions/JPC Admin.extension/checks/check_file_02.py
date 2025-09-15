"""Check File 02 Description"""

def run_check(doc, output):
    """Main check logic"""
    # Import necessary modules here
    import pyrevit
    from pyrevit import revit
    from pyrevit import forms

    output.print_md("# Running Check File 02")

    # Access the Revit document using the 'doc' variable
    # Print results using the 'output' variable

    # *** PASTE YOUR ORIGINAL CHECK FILE 02 LOGIC HERE ***
    # Example:
    # for element in revit.doc.elements:
    #     output.print_md("Element: {}".format(element.Name))

    # Your check logic here
    pass

if __name__ == '__main__':
    # The 'doc' and 'output' variables are provided by the main script
    run_check(doc, output)
