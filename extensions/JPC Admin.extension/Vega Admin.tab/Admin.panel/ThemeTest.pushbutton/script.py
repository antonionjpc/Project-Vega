# -*- coding: utf-8 -*-
"""Test Vega dark theme output styling."""

from pyrevit import script
from ui.output_style import ensure_css, banner, status, table, phase_block, divider, apply_vega_output_theme

# Get output window
output = script.get_output()

# Apply our theme
apply_vega_output_theme()

# Test all styling elements
banner(output, 'Vega Dark Theme Test', kind='info')

phase_block(output, 'Testing Phase Styles', [
    'Standard text output',
    'Multiple line testing',
    'Phase completion verification'
], kind='active')

status(output, 'Initialization', 'Complete', kind='done')
status(output, 'Theme Loading', 'In Progress', kind='active')
status(output, 'Error Handling', 'Failed Test', kind='fail')
status(output, 'Pending Tasks', 'Waiting', kind='pending')

divider(output)

banner(output, 'Tests Completed Successfully', kind='success')
banner(output, 'Some Tests Failed', kind='fail')

# Test table
table(output, ['Component', 'Status', 'Notes'], [
    ['Output Window', 'Dark Theme', 'Background: Black'],
    ['Text Color', 'Light Gray', 'Contrast: Good'],
    ['Accent Colors', 'Purple/Cyan', 'Matches UI'],
    ['Tables', 'Styled', 'Headers: Purple']
])

# Test standard outputs
output.print_md("## Standard pyRevit Outputs")
print("Normal text should appear in light color")

# Test logging classes
output.print_html('<div class="logsuccess">Success message test</div>')
output.print_html('<div class="logerror">Error message test</div>')
output.print_html('<div class="logwarning">Warning message test</div>')
output.print_html('<div class="logcritical">Critical message test</div>')

# Test code blocks
output.print_code('def test_function():\n    return "Dark theme code"')

# Test dashboard elements
output.print_html('''
<div class="dashboardRectNormal">Normal</div>
<div class="dashboardRectMediocre">Mediocre</div>
<div class="dashboardRectCritical">Critical</div>
''')

output.print_md("**Test Complete:** Dark theme should be visible throughout output window.")