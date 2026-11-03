# Project Vega 2.0.0 release

## Release boundary

The `Vega-2.0` branch contains the existing Vega interface and tools modernized
onto pinned pyRevit `v7.0.0.26278+2233`, upstream commit
`ccc49398b26fece01eb16ac3c773070c86d9becc`. Vega product version `2.0.0`
is separate from core version `7.0.0.26278`.

Active Inno Setup, Advanced Installer, MSI property, Chocolatey, extension,
README, and deployment-branch metadata are aligned with these two product
versions. The obsolete `deploy/install/1.2.2.txt` marker is removed. About reads
Vega's `2.0.0` from extension metadata instead of falling back to the core version.
Historical release records, dependency versions, MSI tooling/schema values,
and third-party metadata retain their actual versions. Updating installer
metadata does not establish that legacy installer workflows have been rebuilt
or validated; this release remains the coordinated full-clone ZIP.

Eight approved additions are included: Automatic Dimensions, 3D Measure,
Section Box Navigator, Diagnose Invisibility, Relink Textures, Family Test,
Wipe AVF, and Wipe External Services. Their placements use existing panels
and containers. Each has a light/dark icon matching its Admin or Vega tab.
The three JPC extensions use English resources with English fallback.

Help Docs opens the generated tools explainer. Autodesk Troubleshooting opens
the Autodesk article index; its internal Help Index bundle identity is retained.
Settings includes Revit 2027 and refreshes attachment discovery before writing.

### Ribbon layout refinement

The six Families commands are individual buttons directly in the Families
panel, rather than inside the former Families dropdown. Viewport Lineweight
remains an individual button directly in Drawing Set, not inside a dropdown.
Revit can still collapse entire panels when ribbon space is limited.

Moving the Families bundles changes their hierarchy-derived command/control
identifiers. Existing keyboard shortcuts or Quick Access Toolbar entries for
these six commands may need rebinding. Restart Revit after deploying this
layout so removed controls are not retained from the previous session.

Issue Set Check is deferred: it is not an upstream tool and its numbering,
titleblock, revision, and export rules have not been specified. The final
upstream comparison retains List/Select TitleBlocks on Sheets and Find Used
View Templates Filters as future candidates, not approved additions. Query
View Sheet Placement remains potential reuse for existing Preflight reporting.
Previously excluded parameter tools and Filter Legend remain excluded.

## Validation and limitations

The owner reported successful Revit 2025.5 startup, visible tools, and initial
successful use of the coordinated test clone. This is not exhaustive functional,
performance, or multi-version acceptance. Modeless lifecycle, undo/cancel,
destructive utilities, and optional engines still require representative host
testing. Revit 2027 runtime compilation passed for both IronPython lanes, but
execution in Revit 2027 is not established.

The owner approved packaging after further successful live use. This release
does not claim every Revit version and every command has passed acceptance.
Offline probes compile scripts
without running them in Revit. Temporary validation-build DLLs are not promoted;
the package uses the integrated, previously deployed release binaries.

## Package and rollback

Use Python 3.11 or newer from the repository root:

```powershell
python .\dev\Build-VegaRelease.py --ref Vega-2.0 --release --output-dir C:\VegaReleases\2.0.0
```

The packager reads only an exact Git commit, not dirty checkout files. It emits
`Vega-2.0.0.zip`, a SHA-256 sidecar, and a per-file manifest identifying the
commit. Omit `--release` for an explicitly labeled RC. It verifies the complete
ZIP inventory, every payload hash, and resolved Git LFS content. The ZIP
contains the coordinated `bin`, `pyrevitlib`, `site-packages`, `extensions`,
`docs`, `pyRevitfile`, license files, and version metadata.

The ZIP has exactly one top-level folder: **`Vega-2.0/`**. Extract into a
**new, empty parent directory**; it creates this clone structure (do not create
another `Vega-2.0` folder before extraction):

```text
Vega-2.0/
  bin/
  docs/
  extensions/
  pyrevitlib/
  site-packages/
  pyRevitfile
  VEGA-RELEASE.json
  ...other license and version files
```

Manifest file keys are relative to that clone root. Flat archives, repeated
root nesting, unsafe paths, and unresolved LFS pointers fail verification.
Use the uploaded ZIP asset, not GitHub's automatically generated source archive.

This archive is a full clone, not the legacy extensions-only `JPCVega`
installer input. Do not run the legacy deployment stack for this release: it fetches a
separate core and does not reproduce this pinned payload. No automatic installation, process
termination, attachment change, or replacement of a working clone is performed.
Only register/attach a new clone after closing Revit and explicitly choosing
the test target. Keep the existing working clone and verified backups for
rollback; revert the attachment to that clone if host validation fails.

The archive excludes deployment workstation configurations, logs, local SDKs,
environments, source build caches, and Git history. Repository ignore rules are
not a substitute for the local staged-tree/history secrets audit before push.
