Works regardless of where pyRevit is installed (drive or path).

Points to the deployed clone’s docs folder, which is what you want for user-facing help in production.
Notes on linter warnings

You’ll see “Import pyrevit could not be resolved” locally; that’s expected outside Revit/pyRevit. In Revit, pyRevit injects that runtime context and the imports work.

# Verify

After deploying to a clone, click “Help Docs”:
If directories.html exists, it opens.
If not, it tries the fallback doc files.
If nothing is found, it shows a clear alert listing the expected paths.

Simplified the Help Docs script to fail fast when the docs folder is missing and to keep all lookups scoped to that folder.

# What Changed

Immediately checks for the clone’s docs directory and shows a clear alert if it’s missing, then exits early.
Builds the primary and fallback doc paths relative to docs/ only, removing extra path gymnastics.
Keeps your existing preferred doc ordering:
Primary: directories.html
Fallbacks: docs/Directories.html, docs/v4_JPCVega Extensions Documentation.html, docs/diagnostics.html

# Expected Behavior

If docs/ doesn’t exist: user sees “Documentation Missing” with the expected path; no further work is attempted.
If docs/ exists: it opens the first found target in the intended order.
Notes

Local lint complaints about “import pyrevit” are expected outside Revit; they’re fine at runtime under pyRevit.

# Validate

Ensure docs/ is included in the deployment zip at the clone root so this check passes.
