# Vega 2.0 – New tools, proposed ribbon placement, and icon list

Source: `deploy/dependencies/7.x/changelog.md`. Placement is a **proposal** for your decision.
Extension roots: `JPC Vega.extension` (daily tools), `JPC Admin.extension` (QA/diagnostics), `JPC Config.extension` (help/config).

**Final 2.0.0 candidate scope (2026-10-29):** eight implemented commands in
rows 1–8 ship. Row 9, Issue Set Check, is deferred pending its original rules;
it is not part of this release. The owner selected the new `Vega-2.0` branch.
See [release notes](vega-2.0-release.md) for packaging and validation limits.
The historical proposal and open questions below remain for future work.

## Current layout (for reference)

| Extension / Tab | Panel | Existing contents |
|---|---|---|
| JPC Vega / Vega | Drawing Set | Stand-alone buttons: Print Sheets, Viewport Lineweight; pulldowns: Legend Components, Legends, Revision, Sheets, Views |
| | Families | Stand-alone buttons: Cycle Types, Load More Types, Load Families, Save Families, Easy Swap, InPlace to Loadable |
| | Keynotes | Find Unused, Keynotes, Open Keynotes File |
| | Modify | Compare Properties, Match Paint, Match Properties, Overkill, Pin Categories, ReNumber, ReValue, Sum, Patterns (split) |
| | UI | Highlight 2D, MinifyUI, ShowBox, sync, Tabbly |
| JPC Admin / Vega Admin | Admin | Admin stack, Diagnostics, Inspect, Links, Sanitize pulldowns, Preflight, etc. |
| | Family Fixes | Config1, Interop, Status pulldowns |
| JPC Config / Vega | Config | About, Feedback, Help Docs, Help Index, Reload, Search, Settings |

## A. New buttons (9 commands) – placement APPROVED

Dropped (will not be included): Pick Elements by Parameter Value, Parameters-to-Parameter, Filter Legend. **No new containers** (no new pulldowns/stacks); every tool goes in an existing panel/pulldown or stands alone in an existing panel.
Each bundle needs `script.py`, `bundle.yaml`, `icon.png` and `icon.dark.png`.

| # | Tool | Proposed location | Bundle path (under extension `Vega.tab`) | Needs shared infra | New icon? |
|---|---|---|---|---|---|
| 1 | Automatic Dimensions | Drawing Set (stand-alone) | `Drawing Set.panel\Automatic Dimensions.pushbutton` | Ported; dry-run default retained; host validation pending | Yes; upstream placeholders included |
| 2 | Relink Textures | Admin | `Admin.panel\Links.pulldown\Relink Textures.pushbutton` | Ported with preview/confirmation and conservative matching; host validation pending | Yes; upstream placeholders included |
| 3 | Family Test (upstream FamSlide) | Admin, Family Fixes (stand-alone) | `Vega Admin.tab\Family Fixes.panel\Family Test.pushbutton` (Admin extension). Ported with Family Test ribbon/window branding; internal upstream module/resource names retained | Parameter, locale, window-position and event helpers integrated; host validation pending | Yes; upstream placeholders included |
| 4 | Section Box Navigator | UI (stand-alone) | `UI.panel\Section Box Navigator.pushbutton` | Ported with local `sbox` dependency and lifecycle guards; host validation pending | Yes; upstream placeholders included |
| 5 | 3D Measure | Drawing Set (stand-alone) | `Drawing Set.panel\3D Measure.pushbutton` | Ported with pure measurement math and close/cleanup guards; ExternalEvent and DirectContext3D host validation pending | Yes; upstream placeholders included |
| 6 | Wipe AVF | Admin | `Admin.panel\Diagnostics.pulldown\Wipe AVF.pushbutton` | none | Yes |
| 7 | Wipe External Services | Admin | `Admin.panel\Diagnostics.pulldown\Wipe External Services.pushbutton` | none | Yes |
| 8 | Diagnose Invisibility | UI (stand-alone) | `UI.panel\Diagnose Invisibility.pushbutton` | none | Yes |
| 9 | Issue Set Check | Drawing Set (stand-alone) | `Drawing Set.panel\Issue Set Check.pushbutton` | none; Vega-original build (see section B2) | Yes |

Dropped from scope: Pick Elements by Parameter Value, Parameters-to-Parameter, Filter Legend.

## B. Existing tools that will be extended (no new button, icon unchanged)

| Changelog item | Extends | Decision needed |
|---|---|---|
| Sheet production / issue-set readiness | Batch Sheet Maker, Print Sheets, Revision pulldown, XLS | Approved: new stand-alone `Issue Set Check` (row 9, section B2) |
| Corporate standards preflight | Admin `Preflight.pushbutton` | Likely none |
| Match/ReValue parameter selection/history | Match Properties, ReValue | None |
| QA result handling (filter/export) | Preflight and Admin checks | None |

## B2. Issue Set Check – verified requirements

**Upstream verification:** pyRevit v7.0.0.26278 (local copy) and a live search of `pyrevitlabs/pyRevit` contain **no tool named Issue Set Check** (the only "Issue Set" hit is a path-template unit test). It is a Vega-original build derived from changelog item "Sheet production and issue-set readiness". If you saw it somewhere upstream, send me the path/PR and I'll re-verify.

**Upstream pieces to reuse/extend instead of rewriting** (all exist in v7 `Drawing Set.panel`):
- `Revision.pulldown\Find All Sheets Missing Revision Number` (revision check)
- `Sheets.pulldown\List TitleBlocks on Sheets` (titleblock inventory)
- `views.stack\Views.pulldown\Query View Sheet Placement` (unplaced views)
- `Sheets.pulldown\Rename PDF Sheets`, `Print Sheets` (export readiness / naming)
- `Preflight Checks` framework (`pyrevit.preflight`; present in Vega as Admin `Preflight` – same lineage) for result reporting

**Required checks (from changelog), each needing a Vega rule definition from you:**
1. Duplicate / missing sheet numbers (missing = gaps in a numbering sequence; need your numbering pattern).
2. Empty sheets and unplaced views (sheets with no viewports; views not on any sheet).
3. Revision mismatches (sheets vs. selected/issued revision; clouds on views not on sheets).
4. Required titleblock fields blank (need the field list).
5. Export readiness (need rule: e.g. print-setting/PDF name template resolves, no blank sheet names).
6. Consolidated issue-set summary shown before any output.

**Required behaviour (changelog "Improved" items):** read-only (no transaction); show target counts/scope first; progress with safe cancel; results filterable by category/workset/view/linked model where applicable; export findings (CSV/XLS) with severity and affected elements.

**Open spec questions for you:** sheet-number pattern, required titleblock fields, which revision counts as "current", export-ready definition.

## C. Icon work summary

- **Eight implemented tools now have local light/dark icon pairs** (`icon.png` + `icon.dark.png`, 96×96 RGBA), revised against existing tab assets: charcoal `#333333` Admin tiles, purple `#504277` Vega tiles, rounded-square corners, and mint/pink glyphs. Owner visual acceptance in Revit remains pending. Revit loading and tool visibility have been reported, not full functional validation.
- Issue Set Check is not implemented and has no generated icon; resolve its release scope before treating section A as complete.
- Match the existing assets (size and style) in the neighbouring bundles, e.g. `Modify.panel\Match Properties.pushbutton\icon.png`.

## D. Ship checklist: regenerate Help before deploy

Run only after the new bundles (with `bundle.yaml`) exist, so they appear in the tree.

1. Rebuild the directory help (generates `docs\directories.html` and `docs\tree-data.json`):
   `powershell -File "docs\Generate-DirectoryDocs-Optimized.ps1" -SkipBrowser`
2. Rebuild the documented-issues page if `Documented_Issues_v1.xml` changed:
   `python docs\generate_documented_issues.py`
3. Confirm `docs\` ships with the clone (the Help Docs button needs `docs\directories.html`, with fallbacks).
4. In Revit, click **Help Docs** and **Help Index** to confirm both open and list the new tools.
5. Perform a final Project Vega comparison against the approved upstream pyRevit Labs v7 source: inventory additional useful tools, check overlap with existing Vega commands, and record dependencies, supported Revit versions, proposed ribbon placement, icon/help needs, and host-test requirements. Present candidates for owner approval before adding them; retain the explicit tool exclusions above. If approved additions change the deployment, repeat help generation and release validation before shipping.
6. After live validation and owner acceptance, review the exact release diff and run a local secret scan; confirm that local/private files are neither staged nor tracked. Confirm whether `Vega-2.0` means a branch, a local clone, or a new repository. As the last release-preparation step, push the approved revision to that destination and create a release package from that exact revision, recording its contents and SHA-256 checksum. Do not publish a test snapshot or assume `.gitignore` removes previously committed sensitive data.

Note: the **Help Docs** button only opens the HTML; it does not generate it. Generation is step 1.

## E. Offline upstream tool-gap review (2026-10-26)

Final candidate disposition, 2026-10-29: the integrated eight-tool inventory
and existing Vega overlap remain unchanged. Retain the two candidates and
Preflight reuse proposal below for future approval; do not expand this release.

Compared the pinned `v7.0.0.26278+2233` source at commit
`ccc49398b26fece01eb16ac3c773070c86d9becc` with the installed JPC Vega/Admin
bundle inventory and relevant existing command/check sources. This is an
initial candidate review, not approval to add commands or completion of the
final post-host-test release comparison. No new bundles or containers were added.

Paths in the source column are relative to upstream
`extensions/pyRevitTools.extension/pyRevit.tab/`.

| Candidate / decision | Verified upstream source | Existing Vega overlap and value | Dependency / compatibility evidence | Proposed existing location if approved | Assets and host-test gate |
|---|---|---|---|---|---|
| List/Select TitleBlocks on Sheets: useful candidate | `Drawing Set.panel/Sheets.pulldown/List TitleBlocks on Sheets.pushbutton/script.py` | Batch Sheet Maker selects titleblock types when creating sheets, but no matching titleblock-instance inventory command was found. Upstream lists titleblocks per selected sheet and offers linked selection; Shift+Click changes the current selection, not the model. | Uses `forms.select_sheets`, `revit.query.get_sheet_tblocks`, selection, and `output.linkify`; no custom companion module or explicit minimum version in the inspected bundle. API/engine compatibility remains unverified. | Vega / Drawing Set / existing Sheets pulldown | Review/add light/dark icon pair and help after approval. Test zero/one/multiple titleblocks, placeholder sheets, cancel, browser preselection, and Shift+Click selection. |
| Find Used View Templates Filters: useful candidate | `Drawing Set.panel/views.stack/Views.pulldown/Find Used View Templates Filters.pushbutton/script.py` | Diagnose Invisibility examines filters on an individual view; this command instead inventories filters assigned to all templates. No equivalent standalone inventory bundle was found. This is not the excluded Filter Legend tool. | Uses `revit`, `DB.FilteredElementCollector`, view `IsTemplate`/`GetFilters()`, and script output. No custom module or explicit minimum version in the inspected bundle; it is read-only but needs validation for template types that do not support filters. | Vega Admin / Admin / existing Inspect pulldown | Review/add icon pair and regenerate help. Test templates with no filters, mixed view types, deleted references, large models, and readable results. Do not copy unchanged until unsupported-template behavior is checked. |
| Query View Sheet Placement: reuse in Preflight rather than add a duplicate button | `Drawing Set.panel/views.stack/Views.pulldown/Query View Sheet Placement.pushbutton/script.py` | Existing [Model Health check](../../extensions/JPC%20Admin.extension/checks/model_health_check.py) already reports placement and separately collects schedule instances. Upstream's linked lists of unplaced drafting/model/legend/schedule views may inform actionable findings or the future Issue Set Check. | Uses view/sheet collectors, `GetAllViewports`, `ScheduleSheetInstance`, and `output.linkify`; no custom companion module or explicit minimum version in inspected metadata. It performs repeated list membership checks; assess scale and internal/revision schedule handling before reuse. | Existing Admin Preflight; only propose a Views pulldown command if owner needs a separate report | No new icon needed for a Preflight enhancement. Test legends placed on multiple sheets, internal schedules, templates, working views, placeholders, and performance on large projects. |

### Preserve rather than duplicate

- Print Sheets, Batch Sheet Maker, revision commands, family loading/saving,
  Match Properties, Compare Properties, ReValue, and Overkill already have Vega
  surfaces. Review individual upstream behavior changes against those tools
  rather than importing parallel buttons or replacing Vega enhancements wholesale.
- The eight integrated approved tools remain in their agreed locations. FamSlide
  maps to Family Test and upstream Measure maps to 3D Measure.
- Pick Elements by Parameter Value, Parameters-to-Parameter/Param2Param, and
  Filter Legend remain excluded.
- Issue Set Check is not an upstream bundle. Its required sheet-number,
  titleblock-field, revision, and export rules remain owner decisions; no
  invented checks or placeholder button were deployed.

### Decision and release boundary

The two new-button candidates above require owner approval before implementation;
the placement-query proposal is a reuse/overlap decision, not a new task.
Source presence and read-only intent do not prove Revit compatibility. The
2.0.0 candidate is a full-clone package from an exact Git commit, not input to
the legacy extensions-only installer. Before any production release, complete
separate-clone host validation, .NET 10 build validation, Vega overlay review,
and final assets/help checks; repeat this comparison against the candidate
commit as required by section D.
