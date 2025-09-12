"""Previews the current output window stylesheet."""

from pyrevit import output
from pyrevit import script

# Create output window
output = script.get_output()

# Write sample elements
output.print_md("# Style Preview")

output.print_md("## Standard Elements")
print("Default text")
output.print_code('Success message', language='python')  # Green text
print('Error message')  # Regular text in red can be done with CSS
print('Warning message')  # Regular text in yellow can be done with CSS

output.print_md("## Tables")
output.print_table(
    [[1, 2, 3], 
     [4, 5, 6],
     [7, 8, 9]],
    columns=["Col A", "Col B", "Col C"]
)

output.print_md("## Dashboard Elements")
html_code = """
<div class="dashboardRectNormal">Normal</div>
<div class="dashboardRectMediocre">Warning</div>
<div class="dashboardRectCritical">Critical</div>
"""
output.inject_html(html_code)
