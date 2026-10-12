Vega

## [7.x] - 2024-06-12
### Added - Frontend
 Initial release of Vega for 7.x dependencies.


## Platform and Runtime

- **Upgrade the pyRevit core/runtime** from Vega’s recorded `5.2.0.25181` baseline to the approved upstream 7.x release. Upgrade the loader, engines, runtime assemblies, and required shared APIs as one coordinated change—not as isolated tool-script copies.
- **Bring in shared tool infrastructure** required by the new workflows, including modeless-window/ExternalEvent dispatch, selection and parameter helpers, filter/legend utilities, section-box helpers, and family/graphics helpers where dependencies require them.
- **Verify compatibility** against the project’s Revit 2022+ targets before release, with a smoke-test matrix for each supported Revit version. Validate existing Vega/Admin commands and deployment before enabling new tools broadly.

## Added

- **Automatic Dimensions** — Generate interior and exterior dimension strings for tenant layouts. Validate on representative TI plans, including angled wings, rooms with irregular boundaries, and views with templates, before general rollout.
- **Relink Textures** — Help repair material texture paths when project assets move or are consolidated. Include a preview of affected materials and missing files before applying path changes.
- **FamSlide family utility** — Add a family presentation/review workflow alongside the existing family loading, swapping, type-cycling, and save tools. Check for overlap with Vega’s current Families panel before adding a separate command.
- **Section Box Navigator** — Provide level/grid-based navigation for model coordination and focused review. Requires the upgraded modeless UI and ExternalEvent infrastructure.
- **3D Measure** — Add an interactive measurement aid for coordination and field/layout review, subject to validation on supported Revit versions.
- **Temporary graphics cleanup** — Add upstream-style **Wipe AVF** and **Wipe External Services** commands to clear stale temporary graphics state. Clearly distinguish temporary graphics cleanup from persistent model/view changes.
- **Diagnose Invisibility** — Report why selected or picked elements are not visible in a chosen view, helping resolve coordination and documentation issues.
- **Filter Legend** — Create a view-filter legend to make filter-driven graphics easier to review and document.
- **Parameter-based selection and transfer** — Add **Pick Elements by Parameter Value** and **Parameters-to-Parameter** for selecting matching elements and propagating data across large tenant scopes.

## Improved

- **Sheet production and issue-set readiness** — Extend Vega’s existing Batch Sheet Maker, Print Sheets, revision, and XLS workflows rather than duplicating them. Add pre-issue checks for duplicate/missing sheet numbers, unplaced or empty views, revision mismatches, required titleblock fields, and export readiness. Show a consolidated issue-set summary before output.
- **Corporate standards preflight** — Build on the existing Admin checks and Preflight command. Provide a repeatable project QA report with severity, affected elements, and actionable guidance. Support project-configured rules for required room/door/finish data, view templates, naming, and documentation completeness.
- **Existing Match/ReValue workflows** — Integrate parameter selection/history capabilities with Vega’s existing Match Properties and ReValue commands where they add distinct value; avoid duplicate ribbon commands.
- **Long-running and bulk tools** — Show target counts and scope before changes, provide progress and safe cancellation points, summarize changed/skipped/failed items, and use a clear undoable transaction where practical. Avoid per-element transactions and repeated model-wide collection passes.
- **QA result handling** — Make check results filterable by category, workset, view, and linked model where applicable; support exporting findings so teams can track corrections through review cycles.

## Delivery order

1. Upgrade and validate the core runtime plus shared code.
2. Improve sheet-set checks and Admin standards preflight—the broadest recurring TI deliverables benefit first.
3. Add parameter-based selection/transfer and the family/texture utilities with preview and safe bulk execution.
4. Add Automatic Dimensions, Diagnose Invisibility, and Filter Legend after targeted Revit-model validation.
5. Add Section Box Navigator, 3D Measure, and temporary-graphics cleanup as coordination-focused tools.

Language, localization, and translation changes are out of scope.