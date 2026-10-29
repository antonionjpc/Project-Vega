# Next block: port three diagnostic commands

## Overview

Implement **Wipe AVF**, **Wipe External Services**, and **Diagnose Invisibility** in `C:\Tinker\pyRevit\Project Vega` (`Vega-1.3.2`). Follow the [approved ribbon placement](new-tools-ribbon-layout.md). Do not modify, attach, or copy files to `Vega-test`; owner-controlled host testing follows approval.

**Done:** three complete bundles in the approved locations, minimal dependency adaptation, passing focused checks, and recorded Revit smoke-test results (or an explicit host-unverified gate). Allow **one developer-day**, plus owner availability for host tests.

## Technical approach

All three commands were verified in upstream tag `v7.0.0.26278+2233`, commit [`ccc49398b26fece01eb16ac3c773070c86d9becc`](https://github.com/pyrevitlabs/pyRevit/tree/ccc49398b26fece01eb16ac3c773070c86d9becc). Use that pin, not moving `master`.

Upstream bundle paths, relative to `extensions/pyRevitTools.extension/pyRevit.tab/`:

- `Project.panel/Wipe.pulldown/Wipe AVF.pushbutton/`
- `Project.panel/Wipe.pulldown/Wipe External Services.pushbutton/`
- `Analysis.panel/Tools.stack/Inspect.pulldown/Diagnose Invisibility.pushbutton/`

### Exact target bundles

Paths below are relative to the Project Vega repository root:

| Command | Target bundle |
|---|---|
| Wipe AVF | `extensions/JPC Admin.extension/Vega Admin.tab/Admin.panel/Diagnostics.pulldown/Wipe AVF.pushbutton/` |
| Wipe External Services | `extensions/JPC Admin.extension/Vega Admin.tab/Admin.panel/Diagnostics.pulldown/Wipe External Services.pushbutton/` |
| Diagnose Invisibility | `extensions/JPC Vega.extension/Vega.tab/UI.panel/Diagnose Invisibility.pushbutton/` |

**Each bundle requires:** `script.py`, `bundle.yaml`, `icon.png`, `icon.dark.png`. Use exact approved titles, Vega-style English title/tooltip metadata, and icon dimensions/style matching neighboring bundles. The pinned upstream bundles have no icons: supply approved Vega assets rather than assuming they can be copied.

**Diagnose Invisibility additionally requires:** upstream `resources.ResourceDictionary.<locale>.xaml` for `en_us`, `chinese_s`, `de_de`, `es_es`, `fr_fr`, `ko`, `pt_br`, and `ru`. There is no required `resources.xaml` window: upstream uses that nominal path to resolve resource filenames.

**Other scoped files:**

- `pyrevitlib/pyrevit/coreutils/applocales.py`: minimally port `get_locale_string_from_xaml()` and its necessary imports; it is absent in Vega. Preserve current-locale → English → key fallback.
- `extensions/JPC Vega.extension/Vega.tab/UI.panel/bundle.yaml`: append `Diagnose Invisibility` to the existing explicit layout.
- Existing `Diagnostics.pulldown/bundle.yaml`: currently has no explicit layout; leave unchanged unless ordering is required. Do not create another container or replace existing children.
- `tests/test_diagnostic_tools.py`: new host-independent bundle, localization, and behavior regression tests using the existing standard-library `unittest`/stub pattern.

## Implementation plan

| Step | Action / exit condition | Size | Estimate | Depends on |
|---|---|---|---|---|
| 1 | Record working-tree status; obtain pinned source and inspect compatibility-sensitive API calls. Preserve unrelated edits, especially `events.py` and the main implementation plan. | S | 30 min | None |
| 2 | Add the missing localization helper, resource files, and fallback tests. No wholesale `applocales.py` replacement. | S | 1 h | 1 |
| 3 | Port both wipe scripts; add metadata/icons, document guards, explicit destructive scope, and cancellation/error handling. | M | 1.5 h | 1 |
| 4 | Port Diagnose Invisibility, wire its stand-alone UI entry, and retain upstream reporting/selection behavior. Guard unsupported APIs without presenting incomplete checks as certainty. | M | 1.5 h | 2 |
| 5 | Finish stub tests, run focused validation, and review only scoped diffs. | M | 1 h | 3–4 |
| 6 | Owner tests disposable models in an explicitly approved host setup; record Revit version/engine/results, then regenerate Help. | M | 1–2 h | 5 |

### Behavior and dependency gates

- **Wipe AVF:** existing `query.get_all_views()`, `forms.SelectFromList`, and transaction wrappers are available. Preserve selected-view-only `SpatialFieldManager.Clear()`, upstream transaction handling, view refresh, and success/failure counts. No eligible views or canceled selection must cause no mutation.
- **Wipe External Services:** Vega already exports `pyrevit.api.ExternalService`. Preserve active-server enumeration for `DirectContext3DService` and `TemporaryGraphicsHandlerService`, selection, and `RemoveServer()` checks. Resolve optional service properties defensively on older hosts. Distinguish unavailable APIs/failures from a genuine empty result.
- **Destructive scope:** require an active project document before either wipe workflow. State selected target counts and obtain clear confirmation before mutation. External-service registrations are application/session state, **not model cleanup or a normal undoable transaction**; warn that add-in functionality may stop and recovery may require an add-in reload or Revit restart.
- **Diagnose Invisibility:** existing selection/view dialogs, `query.get_all_elements_in_view()`, output/linkify APIs, and `get_elementid_value_func()` are available. Remain read-only, reuse one visible-element collection per chosen view, and preserve per-element error isolation. Check version-sensitive workset, phase, design-option, filter, crop, section-box, and view-range APIs. Unsupported checks must be reported as incomplete, not “visible.” Do not claim definitive visibility for every Revit rendering condition.
- **No runtime foundation dependency:** these are synchronous commands; no ExternalEvent, modeless WPF, unit-helper, binary, or engine changes are needed.

## Focused validation

Run from **Project Vega**, after implementation:

```powershell
Set-Location 'C:\Tinker\pyRevit\Project Vega'
git --no-pager status --short
pipenv run python -m unittest discover -s tests -p "test_diagnostic_tools.py" -v
pipenv run python -m unittest discover -s tests -p "test_*.py" -v
git diff --check -- extensions pyrevitlib/pyrevit/coreutils/applocales.py tests/test_diagnostic_tools.py
```

The new tests must verify bundle files/metadata/layout, parse all three scripts, validate resource XML and locale fallback, and exercise cancel/empty paths, selected-target-only mutations, unavailable services, per-item failures, and partial-diagnosis reporting with fakes. CPython/stub success does **not** establish IronPython or Revit API compatibility.

**Host smoke gate:** use disposable project copies with Vega's default IronPython engine, at least Revit 2022 and 2025/2026 if available. Confirm all three buttons/icons load in the correct locations; cancel each dialog; clear AVF in one selected view while leaving another unchanged; remove only a known disposable test server; test missing-service handling; diagnose known hidden/category/filter cases with clickable output and an unchanged document. Check selection/pick cancellation and an unsupported view/API case. Broader legacy-version support remains unverified until tested.

After bundles and host checks are accepted:

```powershell
powershell -File "docs\Generate-DirectoryDocs-Optimized.ps1" -SkipBrowser
```

Inspect generated Help changes; confirm the three commands appear. No installer/DLL rebuild is required for this Python-only block.

## Risks, rollback, and exclusions

- **Primary risks:** mixed runtime versions, optional Revit APIs, destructive session changes, and misleading “visible” results after skipped checks. Keep guards/output explicit and record host limitations before release.
- **Rollback:** revert only this block's bundles, UI layout entry, helper addition, tests, and generated Help changes; preserve unrelated work. Reverting files does not restore removed service registrations or cleared AVF results. Restart/reload the affected add-in for service recovery; use a disposable model/backup for AVF recovery rather than assuming Undo.
- **Not included:** Family Test, Section Box Navigator, 3D Measure, Issue Set Check, new containers, shared-runtime modernization, bulk refactoring, deployment, or edits to Vega-test.
