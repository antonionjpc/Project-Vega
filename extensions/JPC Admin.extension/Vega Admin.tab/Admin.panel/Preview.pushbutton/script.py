"""Previews the current output window stylesheet."""

from pyrevit import script

# Create output window instance
output = script.get_output()


def print_code_compat(out, text, lang='python'):
    # pylint: disable=broad-except
    """Print a code block compatible across pyRevit API versions.

    Tries newer signatures first, then gracefully degrades to older ones,
    finally falling back to a fenced Markdown block if needed.
    """
    try:
        # Newer API: keyword argument supported
        out.print_code(text, language=lang)
        return
    except TypeError:
        pass
    try:
        # Older API: positional language argument
        out.print_code(text, lang)
        return
    except TypeError:
        pass
    try:
        # Oldest API: only the text parameter
        out.print_code(text)
        return
    except Exception:
        # Final fallback: Markdown fenced code block
        out.print_md("```{0}\n{1}\n```".format(lang, text))


def print_error_compat(out, text):
    # pylint: disable=broad-except
    """Print an error-styled line across pyRevit versions.

    Tries newer helper, then falls back to simple HTML styling,
    then to Markdown emphasis.
    """
    try:
        out.print_error(text)
        return
    except AttributeError:
        pass
    try:
        out.inject_html('<div style="color:#d93025;font-weight:600;">{}</div>'.format(text))
        return
    except Exception:
        out.print_md("**Error:** {0}".format(text))


def print_warning_compat(out, text):
    # pylint: disable=broad-except
    """Print a warning-styled line across pyRevit versions.

    Tries newer helper, then falls back to simple HTML styling,
    then to Markdown emphasis.
    """
    try:
        out.print_warning(text)
        return
    except AttributeError:
        pass
    try:
        out.inject_html('<div style="color:#b58900;font-weight:600;">{}</div>'.format(text))
        return
    except Exception:
        out.print_md("> Warning: {0}".format(text))


def inject_html_compat(out, html):
    # pylint: disable=broad-except
    """Inject HTML if supported; otherwise fall back gracefully.

    Tries out.inject_html, then out.print_html, then emits a fenced
    HTML code block so users can still see the snippet.
    """
    try:
        out.inject_html(html)
        return
    except AttributeError:
        pass
    try:
        out.print_html(html)
        return
    except AttributeError:
        pass
    out.print_md("```html\n{0}\n```".format(html))

# Write sample elements
output.print_md("# Style Preview")

output.print_md("## Standard Elements")
print("Default text")
# Print a code block using a compatibility wrapper across API versions
print_code_compat(output, 'Success message', 'python')
# Use compatibility helpers for typical colored messages
print_error_compat(output, 'Error message')    # red
print_warning_compat(output, 'Warning message')  # yellow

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
inject_html_compat(output, html_code)
