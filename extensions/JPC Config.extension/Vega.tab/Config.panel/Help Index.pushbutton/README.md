Works regardless of where pyRevit is installed (drive or path).

Points to the deployed clone’s docs folder for user-facing help in production.
Notes on linter warnings

You’ll see “Import pyrevit could not be resolved” locally; that’s expected outside Revit/pyRevit. In Revit, pyRevit injects that runtime context and the imports work.

# Verify

After deploying to a clone, click “Help Index”:
If docs/documented-issues.html exists, it opens (styled, searchable card view generated from Documented_Issues_v1.xml).
If not, it tries the fallback doc files.
If nothing is found, it shows a clear alert listing the expected paths.

Simplified the Help Index script to fail fast when the docs folder is missing and to keep all lookups scoped to that folder.

# What Changed

Immediately checks for the clone’s docs directory and shows a clear alert if it’s missing, then exits early.
Builds the primary and fallback doc paths relative to docs/ only, removing extra path gymnastics.
Keeps your existing preferred doc ordering:
Primary: docs/documented-issues.html (searchable Omada-styled viewer with group filters, generated from Documented_Issues_v1.xml)
Fallbacks: docs/Documented_Issues_v1.xml, docs/v4_JPCVega Extensions Documentation.xml, docs/diagnostics.xml

Regenerating documented-issues.html: this file is static (embeds the XML data as JSON at generation time). If Documented_Issues_v1.xml is updated, regenerate it with:

    python docs/generate_documented_issues.py

# Expected Behavior

If docs/ doesn’t exist: user sees “Documentation Missing” with the expected path; no further work is attempted.
If docs/ exists: it opens the first found target in the intended order.
Notes

Local lint complaints about “import pyrevit” are expected outside Revit; they’re fine at runtime under pyRevit.

# Validate

Ensure docs/ is included in the deployment zip at the clone root so this check passes.
