# Project Vega 2.0.0 release

## Release contents and provenance

The `Vega-2.0` branch contains the existing Vega interface and tools modernized
onto pinned pyRevit `v7.0.0.26278+2233`, upstream commit
`ccc49398b26fece01eb16ac3c773070c86d9becc`. Vega product version `2.0.0` is
separate from core version `7.0.0.26278`. Active installer, extension, README,
and deployment-branch metadata identify these product versions. Historical
records and third-party version metadata retain their actual versions.

This is a coordinated full-clone ZIP, not the legacy extensions-only
`JPCVega` installer input. Aligning installer metadata does not mean legacy
installer workflows were rebuilt or validated.

Eight tools are included: Automatic Dimensions, 3D Measure, Section Box
Navigator, Diagnose Invisibility, Relink Textures, Family Test, Wipe AVF, and
Wipe External Services. Their placements use existing panels and containers.
The six Families commands are individual buttons directly in the Families
panel; Viewport Lineweight is a direct button in Drawing Set. HelpDocs opens
the generated tools documentation, and AutodeskTroubleshooting opens
Autodesk's troubleshooting article index (the internal bundle identity may
remain Help Index). See [ribbon layout](new-tools-ribbon-layout.md) for the
integrated inventory and deferred candidates.

Issue Set Check is deferred because its numbering, titleblock, revision, and
export rules are undefined. Pick Elements by Parameter Value,
Parameters-to-Parameter, and Filter Legend are excluded. No unapproved tool or
rule is implied by this release.

## Validation and limitations

Live use in Revit 2025.5 verified startup, visibility of the tools, and basic
use. This does not establish exhaustive functional or performance acceptance,
nor compatibility across Revit versions. Modeless lifecycle, undo/cancel,
destructive utilities, and optional engines still need representative host
testing. Revit 2027 runtime compilation passed for both IronPython lanes, but
execution in Revit 2027 has not been established. Offline probes compile
scripts without running them in Revit. Temporary validation-build DLLs are
not promoted; the package uses the integrated, previously deployed release
binaries.

## Build and package

Use Python 3.11 or newer from the repository root:

```powershell
python .\dev\Build-VegaRelease.py --ref Vega-2.0 --release --output-dir C:\VegaReleases\2.0.0
```

The packager reads an exact Git commit, not dirty checkout files. It emits
`Vega-2.0.0.zip`, a SHA-256 sidecar, and a per-file manifest identifying the
commit. Omit `--release` to produce an explicitly labeled RC. Verification
checks the complete ZIP inventory, payload hashes, and resolved Git LFS
content. The archive includes the coordinated `bin`, `pyrevitlib`,
`site-packages`, `extensions`, `docs`, `pyRevitfile`, license files, and version
metadata.

The ZIP has exactly one top-level folder, **`Vega-2.0/`**. Extract it into a
**new, empty parent directory**; do not create an additional `Vega-2.0` folder
before extraction:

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

Manifest paths are relative to that clone root. Flat archives, repeated root
nesting, unsafe paths, and unresolved LFS pointers fail verification. Use the
uploaded ZIP asset, not GitHub's automatically generated source archive.

## Installation and rollback

Do not run the legacy deployment stack for this release: it fetches a separate
core and does not reproduce this pinned payload. No automatic installation,
process termination, attachment change, or replacement of a working clone is
performed. Close Revit before registering or attaching a new clone, and
explicitly choose the test target. Keep the existing working clone and
verified backups for rollback; if host validation fails, restore the
attachment to that clone.

The archive excludes deployment workstation configurations, logs, local SDKs,
environments, source build caches, and Git history. Before publishing, perform
a local staged-tree and history secrets audit; repository ignore rules alone
are not sufficient.
