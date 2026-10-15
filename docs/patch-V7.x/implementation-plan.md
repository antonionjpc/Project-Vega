# Project Vega pyRevit 7.0 Modernization Plan

## Goal

Move the Vega fork from its recorded pyRevit 5.2 baseline toward upstream pyRevit 7.0 while preserving Vega-specific behavior. Use [the 7.x changelog](../../deploy/dependencies/7.x/changelog.md) as the feature brief. Integrate runtime and shared dependencies before tools; do not bulk-copy upstream files without first mapping their dependencies and Vega-specific changes.

## Baseline and working rules

- Recorded source version: `5.2.0.25181`.
- Target: upstream stable tag `v7.0.0.26278+2233` at `ccc49398b26fece01eb16ac3c773070c86d9becc` (`release/version` = `7.0.0.26278`). Key DLL metadata in `Vega-test` identifies this upstream commit, but its top-level metadata remains 5.2.0.25181; this is not evidence of a complete v7 installation. Validate the supported Revit/.NET smoke matrix before implementation.
- Keep the existing `Vega-test` clone and current source worktree intact as rollback references. Perform code integration in a separate worktree/branch.
- Existing worktree changes include the 7.x changelog and tracked generated files under `dev/**/obj/**`. Preserve them. Never stage broadly, clean, reset, or restore them as part of this effort.
- Do not run build/clean commands in the current worktree because tracked generated outputs are already dirty. Run mutating build steps only in the isolated integration worktree and review the complete diff.
- Keep each tool or cohesive infrastructure change in a bounded task block. Record baseline, focused diff, verification evidence, and rollback point before proceeding.
- Confirm the current `Vega-test` path, Revit attachment, and installed engine before using it. Do not overwrite its known-working state.

## Phase 0 — Protect and characterize the baseline

### 0.1 Record working state

Capture current branch, commit, remotes, `git status --short`, and the diff of the existing changelog outside the repository. Verify no additional user edits before creating an integration branch or worktree.

**Gate:** dirty paths are recorded and excluded from staging.

### 0.2 Verify local environment

Run `pipenv run pyrevit check` without building or cleaning. Record Python/Pipenv availability and clone/engine status if reported. Establish the supported Revit version list and actual runtime target per version.

**Gate:** environment failures are distinguished from regressions; the version matrix is explicit before implementation.

## Phase 1 — Upstream and Vega delta inventory

### 1.1 Pin upstream

Confirm the official pyRevit upstream repository and inspect available 7.0 tags without changing current remotes or branches. Verify whether the stable tag `v7.0.0.26278+2233` (release version `7.0.0.26278`), whose commit is identified by key DLL metadata in the mixed-generation `Vega-test` clone, is the intended upstream source. Locate release/patch notes; if historical `docs/patch-V7.x/` material is unavailable, use the selected source diff and changelog as evidence.

**Gate:** exact source ref and provenance are recorded.

### 1.2 Classify subsystem deltas

Compare source baseline to the approved upstream ref and classify each changed path as upstream-only, Vega-only, or modified by both:

- C# loader, runtime, common libraries, WPF forms, CLI and build scripts.
- `pyRevitfile`, engine definitions, `bin/` and runtime deployment assets.
- `pyrevitlib/` and `site-packages/`.
- Vega extensions, Admin tools and deployment configuration.

For each changelog item, record direct imports and transitive shared-library dependencies. Start with sheet/preflight improvements, then parameter selection/transfer, family/texture utilities, visibility/filter/dimensioning, and coordination tools.

**Gate:** reviewed conflict/dependency map; no code copied before Vega-specific differences and runtime/API dependencies are understood.

## Phase 2 — Isolated runtime foundation

### 2.1 Create integration workspace

Create a new branch and separate Git worktree from the recorded Vega baseline. Keep the original dirty checkout and existing `Vega-test` installation untouched. Record clean status and rollback commit.

### 2.2 Integrate runtime as a coordinated unit

Port approved upstream runtime/build changes as one cohesive block: loader, runtime and supporting C# libraries, engine/build configuration, and binary assets required by those sources. Reapply Vega-specific changes identified in Phase 1 and track copied-file provenance.

### 2.3 Build and unit-test

From the isolated worktree, run applicable repo-native checks:

```powershell
pipenv run pyrevit check
pipenv run pyrevit build products Debug
pipenv run pyrevit build engines
dotnet test dev\pyRevitLabs\pyRevitLabs.UnitTests
```

Run existing Python unit tests with their supported interpreter. Review generated output and stage only intentional paths.

**Gate:** applicable runtime products and engines build; tests are no worse than baseline; no unexplained generated-file churn. Record `pyrevit check` results separately from build results: the baseline check reported missing release/build tools, while the isolated `labs` build succeeded after the installed MSBuild path was exposed. That `labs` result does not establish that product or engine builds pass.

### 2.4 Validate a separate test clone

Register a new test clone pointing at the integration worktree; do not replace `Vega-test`. Test startup, ribbon loading, reload/logging, representative existing Vega/Admin commands, and each included engine across the agreed Revit matrix.

**Stop/go:** any new load or existing-command regression blocks tool work until fixed or explicitly accepted. Keep the previous clone attached for rollback.

## Phase 3 — Shared APIs required by the changelog

Integrate and validate only shared API changes required by planned tools, in dependent blocks:

1. Modeless forms and ExternalEvent dispatch.
2. Selection, parameter and history helpers.
3. Filter/legend, section-box, family and graphics helpers.

Preserve existing Vega public behavior and import compatibility. Add targeted tests or dev-only Revit probes; do not ship test harnesses as production ribbon commands.

**Gate:** focused API tests pass, existing commands remain functional, and every helper has a documented consumer.

## Phase 4 — Sheet production and Admin preflight

In separate reviewable blocks, extend existing sheet/revision/XLS/export workflows with issue-set readiness checks, then extend Admin/Preflight with configurable rules and actionable findings. Avoid duplicate commands. Add filtering/export only where existing architecture supports it. Test representative projects, including linked-model cases; record performance, false positives, cancellation, and baseline behavior.

**Gate:** owner review of findings/output; no release until useful results and clean regression checks.

## Phase 5 — Parameter, family and texture tools

Implement independently after dependency review:

1. Pick Elements by Parameter Value and Parameters-to-Parameter; integrate with Match Properties/ReValue without duplicate ribbon actions.
2. Relink Textures with affected/missing-file preview.
3. FamSlide after checking overlap with existing family tools.

Bulk operations must show scope/count, provide safe cancellation, use an undoable transaction where practical, and report changed/skipped/failed items.

**Gate:** representative large-model tests cover performance, undo, cancel and result summaries.

## Phase 6 — View/model validation tools

1. Diagnose Invisibility.
2. Filter Legend.
3. Automatic Dimensions after focused geometry validation is available.

Validate view templates, linked elements where applicable, angled layouts and irregular room boundaries.

**Gate:** independent Revit validation and owner acceptance for each tool.

## Phase 7 — Coordination tools

1. Section Box Navigator (requires Phase 3 modeless/ExternalEvent support).
2. 3D Measure.
3. Wipe AVF and Wipe External Services, clearly distinguishing temporary-graphics cleanup from persistent model changes.

**Gate:** validate each supported Revit version and verify cleanup tools do not alter persistent model data.

## Phase 8 — Release readiness

Run the full version/engine regression matrix. Build release products/installers only from the integration worktree. Update changelog and per-tool documentation to describe what actually shipped; language/localization remains out of scope. Pilot using the new test clone before broader rollout, retaining the original clone and baseline commit for rollback.

**Gate:** reproducible build, complete test evidence, clean reviewed diff, and owner sign-off.

## Execution status

### Task block 0 — baseline protection

- Source checkout: branch `Vega-1.3.2`, commit `6b28b5c2d6b6842027bfe8be79d46acd07debf62`, version `5.2.0.25181`.
- Existing modified files are the 7.x changelog and tracked generated files under `dev/**/obj/**`. Their status and changelog diff were saved outside the repository and remain untouched.
- A side-by-side Python 3.10.11 runtime and an isolated Pipenv tooling environment were provisioned outside the repository. `pipenv verify` passed and `pipenv sync` installed the locked dependencies into an external user virtualenv; the checkout's `Pipfile`/`Pipfile.lock` were not edited, and the existing `.venv` was not repurposed.
- `pipenv run pyrevit check` was run with Python 3.10.11 and reported missing `msbuild`, `go`, `gcc`, `iscc`, `signtool`, `nuget`, and `choco`; `dotnet` and `certutil` passed. The check covers both build and release tool requirements; its missing-tool list is not a build result. A targeted `pipenv run pyrevit build labs` passed in a clean, detached worktree at the recorded baseline after the installed Visual Studio 2022 MSBuild path was exposed. This successful labs build does not verify product or engine builds. Its artifacts stayed in that isolated worktree; this checkout was not modified.
- `pipenv run pyrevit build engines` failed in the detached baseline worktree with 60 compiler errors and 28 warnings. MSBuild could not resolve the baseline projects' `IronPython`, `IronPython.Modules`, `IronPython.SQLite`, `IronPython.Wpf`, `Microsoft.Dynamic`, and `Microsoft.Scripting` references, leading to missing `IronPython`/`Microsoft.Scripting` types in `ScriptExecutor.cs`. Baseline projects reference engine IDs `IPY2711PR`/`IPY340PR` and renamed `pyRevitLabs.IronPython*` assemblies under `bin/engines`; that directory is absent. The checked-in `bin/netcore/engines` tree instead contains `IPY2712PR`/`IPY342` and unprefixed `IronPython*` assemblies. Installing compilers does not resolve this source/binary-generation mismatch; using the verified release assets requires coordinated engine/runtime project configuration, and each integrated binary still needs file-level compatibility checks.
- The public upstream v7 release asset `bin-v7.0.0.26278+2233.zip` was downloaded outside the checkout and verified against its published SHA-256 (`222a5ee66e8f413609714b32dff1bf8a3051e5ed18a1ccd638963b2a44615da9`). It contains the expected `bin/netcore/engines/IPY2712PR` and `IPY342` layout. A hash comparison with Vega's local tree found, respectively, IPY2712PR: 14 matching, 11 differing, and 41 missing files; IPY342: 8 matching, 4 differing, and 5 missing files. This identifies a verified upstream binary source but does not establish that Vega's old engine build configuration can consume it; no binaries were copied into the checkout.
- `dotnet test dev\pyRevitLabs\pyRevitLabs.UnitTests` exited 0 in the detached baseline worktree but emitted no test output. The `Template.cs` class is an MSTest scaffold with no substantive `[TestMethod]` cases, so this result does not establish unit-test coverage.
- Registry inspection shows Revit installations for 2020 and 2022–2026; no Revit 2027 installation was found. Revit was not launched. The `Vega-test` folder contains loader/common DLLs whose file metadata identifies upstream tag commit `ccc49398b26fece01eb16ac3c773070c86d9becc`, and its `sessionmgr.py` has `perform_postload`; however, its top-level `version` and `pyRevitfile` still say 5.2.0.25181. Treat it as a mixed-generation diagnostic clone, not a validated full v7 integration or a binary source of record.

### Task block 1.1 — planning-only upstream pin

- The official upstream stable tag `v7.0.0.26278+2233` resolves to `ccc49398b26fece01eb16ac3c773070c86d9becc`; `release/version` at that commit is `7.0.0.26278`. This matches the commit identified by key `Vega-test` DLL metadata, not the clone's top-level version metadata.
- Upstream `develop` reports `7.0.1`; the stable tag is selected to match the changelog's pyRevit 7.0 scope. The DLL evidence in `Vega-test` is corroborative only because the clone's top-level metadata remains 5.2.0.25181.
- The pinned `pyRevitfile` declares IronPython 2.7.12, IronPython 3.4, and CPython 3.12.3 engines.
- At this checkpoint, no source merge or code port had started; Phase 1.2 had begun, and semantic conflict/dependency mapping remained pending.

### Next safe block

Python 3.10/Pipenv is available without changing project manifests, and the baseline labs build passes in a detached clean worktree. Finish the provisional upstream conflict/dependency inventory in the isolated integration worktree, then record the final compatibility map. Keep the helper prototype isolated; do not copy it into the source checkout or begin ribbon-tool ports until the remaining dependencies and behavior are reviewed.

### Task block 1.2 — provisional path/dependency inventory

A clean archive of source `HEAD` and the pinned upstream tag was compared by relative path and SHA-256; the detailed path list is not included here. This is a presence/content inventory, not yet a semantic merge/conflict map.

- High-level counts: `dev` has 420 upstream-only, 406 Vega-only, and 126 differing-in-both paths; `pyrevitlib` has 52, 3, and 203 respectively; `site-packages` has 73, 5, and 419; `extensions` has 1,928, 549, and 1.
- `site-packages` is heavily divergent; do not wholesale replace it. `extensions` is mostly separate Vega and upstream tools; select only changelog tools after dependency analysis. `extensions/extensions.json` is a shared-path collision requiring an explicit merge.
- The upstream source archive does not include the tracked Vega `bin/` tree. Runtime binaries must come from verified upstream release artifacts or individually verified assets in `Vega-test`, with per-file version/hash checks; do not assume the source tag contains deployable binaries or that the mixed-generation clone is a complete v7 installation.
- The source baseline has runtime projects for Revit 2017–2024. The pinned upstream tag has projects for 2021–2027, including Revit 2025 on `net8.0-windows` and Revit 2027 on `net10.0-windows`. The desired changelog scope is 2022+, but actual smoke coverage must be limited to installed Revit versions and recorded explicitly.
- Existing Vega functionality overlaps with the planned improvements: Batch Sheet Maker, Print Sheets, Admin Preflight, Match Properties, ReValue, and family tools. These must be extended rather than duplicated. Upstream bundles for the requested tools are present in `pyRevitTools.extension`.
- Runtime delta counts confirm substantial bespoke work: `pyRevitLoader` has 150 upstream-only, 43 Vega-only, and 7 modified-in-both paths; `PyRevit.Runtime` has 63, 75, and 3; `Runtime.Shared` has 1, 11, and 2; `pyRevitLabs.Common` has 8, 11, and 14. These counts remain a path inventory, not merge decisions. The loader and runtime contain many Vega-only files; replacing either directory wholesale is unsafe.
- Tool import map (first pass): Diagnose Invisibility, Parameter Values to Parameter, Relink Textures, Pick Elements by Parameter Value, and Wipe AVF/External Services use baseline-present top-level helpers, but Revit API behavior still needs validation. Automatic Dimensions requires missing `pyrevit.revit.units.format_length`. 3D Measure requires missing `format_length` and `get_unit_info`, as well as `revit.events.execute_in_revit_context`. Section Box Navigator requires `compat.get_elementid_from_value_func` and `events.execute_in_revit_context`; its use of `get_elementid_value_func` is baseline-compatible. FamSlide requires `revit.is_yesno_parameter` and `events.execute_in_revit_context`; its `get_elementid_value_func` and existing event subscriptions are present in Vega. FilterLegend requires missing `forms.settings_window` and `coreutils.extensible_storage`. The upstream `execute_in_revit_context` queued-ExternalEvent helper is IronPython-only; do not assume it works under CPython. The `format_length`, `get_unit_info`, `get_elementid_from_value_func`, `is_yesno_parameter`, and `execute_in_revit_context` helpers are now prototyped in the isolated `integration/v7-api-compat-task` worktree and validated with stubbed Python tests; Revit-host validation still remains.
- In upstream `revit.events`, the added modeless `execute_in_revit_context` implementation queues an `ExternalEvent` and logs failures; Vega has only the older subscription/deferred-unregistration API. Upstream registers `selection-changed` only for Revit 2023 and later. The selected FamSlide bundle instead registers `doc-changed`, `view-activated`, and `doc-opened`, so the `selection-changed` difference alone does not block that bundle on Revit 2022; it does not establish overall FamSlide compatibility.
- For Section Box Navigator, preserve the upstream `compat.get_elementid_from_value_func` conversion boundary: pass an `int` to `DB.ElementId` through Revit 2023 and cast to `System.Int64` for Revit 2024+. This describes the helper's version-specific conversion, not a general claim about every `ElementId` call.
- The registry collision is understood: Vega has 12 entries and upstream has 28; all 12 Vega entry names are common, leaving 16 upstream-only entries. The common entries match except `pyTiBa`, where Vega uses `author-url` and upstream uses `author_profile`. Preserve the Vega field or normalize it only after confirming the consumer schema.
- Registry inspection found installed Revit versions 2020 and 2022–2026; no 2027 installation was found. Revit was not launched, so these are installation candidates, not validated smoke coverage. The changelog target is 2022+. `Vega-test` top-level metadata still identifies 5.2.0.25181, while key DLL metadata identifies the pinned v7 upstream commit. Do not treat it as a clean integration candidate until its metadata and all runtime/library assets are reconciled.

The provisional inventory is not a completed conflict/dependency map: inspect transitive imports and behavioral diffs for every selected tool, runtime source deltas, and required binary provenance, then record the final compatibility map. A first shared-API helper prototype is now in the isolated `integration/v7-api-compat-task` worktree; it is not yet a runtime release or Revit-validated integration.


#### Direct API gaps found

A first import-to-library check for the selected upstream bundles found likely shared-API prerequisites that are absent from the clean Vega baseline:

- Automatic Dimensions imports `pyrevit.revit.units.format_length`; 3D Measure imports `get_unit_info`, `format_length`, and `format_slope`. The baseline has `format_slope` but lacks `format_length` and `get_unit_info`.
- Section Box Navigator imports `pyrevit.compat.get_elementid_from_value_func`, which has been ported as an isolated prototype to `integration/v7-api-compat-task`; Revit-host validation is still pending. It also uses `get_elementid_value_func` (present in the baseline). FamSlide uses the existing `get_elementid_value_func` and `pyrevit.revit.is_yesno_parameter`; both helpers have been ported as isolated prototypes in `integration/v7-api-compat-task`, but Revit-host validation is still pending. Both tools also depend on `pyrevit.revit.events`, which now has an isolated `execute_in_revit_context` prototype in the same worktree, but it still needs Revit-host validation before any ribbon tool can rely on it.
- FilterLegend imports `pyrevit.coreutils.extensible_storage` and `pyrevit.forms.settings_window`; these are absent from the baseline.
- Diagnose Invisibility, Parameter Values to Parameter, Relink Textures and the wipe tools use existing namespaces, but still require compatibility checks against Vega's changes and the chosen Revit matrix.

These are dependency leads, not approved edits. A first bounded helper prototype was implemented in a clean isolated worktree; it does not authorize copying a ribbon tool or broad shared-library replacement.

#### Task block 2.3a — ElementId constructor compatibility prototype

- Created branch `integration/v7-api-compat-task` and short-path worktree `C:\VegaV7Compat` from the clean recorded baseline commit. The original checkout and `Vega-test` were not changed.
- Added upstream-compatible `pyrevit.compat.get_elementid_from_value_func`: use `int` through Revit 2023 and `System.Int64` from Revit 2024 onward before constructing `DB.ElementId`. The helper is a direct prerequisite for Section Box Navigator.
- Focused Python 3.10 tests loaded the helpers with controlled `System`, `Autodesk`, and Revit API stubs and passed the ElementId 2023/2024/2025 type/value assertions plus the old/new Yes/No parameter assertions. A stubbed IronPython-path test also verified `execute_in_revit_context` schedules and runs a callback through the queued ExternalEvent helper. A stubbed units test verified `format_length`, `get_unit_info`, and existing `format_slope` behavior. These are not in-Revit API smoke tests; Revit validation remains pending.
- No persistent test harness or binaries were added. Keep downstream tool port blocked until the event helper and remaining transitive dependencies are reviewed; keep this prototype isolated until the runtime/build foundation is integrated.

### Task block 2.3b — Extensible Storage prerequisite

- In `C:\VegaV7Compat` (`integration/v7-api-compat-task`), added `pyrevit.coreutils.extensible_storage` from pinned upstream commit `ccc49398b26fece01eb16ac3c773070c86d9becc`; its Git blob SHA matches the pinned source (`52b575742a0289283d769188d78623cfa66fa819`). Added the cross-engine `pyrevit.framework.to_clr_list` helper required by array fields.
- Stub tests passed schema validation, no-schema reads, unknown-field rejection, simple/array write-read, clear behavior, and CLR-list construction. Python syntax compilation and `git diff --check` passed. Revit-host Extensible Storage serialization and transaction checks remain pending.

### Task block 2.3c — Settings window prerequisite

- Added `pyrevit.forms.settings_window` from the same pinned commit (source blob SHA `5dece40073180a8c26426a6d0701047b8867254c`) in the isolated worktree. The baseline already provides its WPF window, file picker, color picker, config parser, and appdata dependencies.
- Fixed integration defects found during the focused review: use a valid custom-config section name (`Settings`); use schema defaults when config options are absent; normalize valid six-digit colors to ARGB before calling the picker; call the existing folder picker without its unsupported `init_dir` argument; and serialize multi-file selections as a documented `; `-separated string.
- Stub tests passed well-formed XAML generation for all setting types, missing-value defaults, custom-config initialization, picker calls, color normalization, and multi-file serialization. Python syntax compilation and whitespace checks passed. Actual WPF interaction in Revit remains untested.

### Current gate and next block

The runtime/build foundation remains incomplete. Two shared helpers (`get_elementid_from_value_func` and `to_clr_list`) have been integrated and tested in the active `Vega-1.3.2` workspace; the other helper prototypes remain isolated in `C:\VegaV7Compat`. No changes were made to the attached `C:\pyRevit\Vega\Vega-test` clone. No FilterLegend bundle has been ported. Its `match.filter_utils` dependency is absent from the Vega source tree and must be resolved before enabling that command. Unit/stub tests do not substitute for the planned Revit smoke matrix.

### Task block 2.3d — engine build and dependency diagnosis

- Reproduced `pipenv run pyrevit build engines` in the isolated baseline worktree after restoring its existing lockfile dependencies. The initial invocation created a path-specific virtualenv and failed before the build because `docopt` was not installed; `pipenv sync` resolved that environment issue without changing either dependency manifest.
- The engine build then failed with **60 C# errors and 28 warnings** across the four legacy loader/runner projects (`IPY2711PR` and `IPY340PR`). The 24 `MSB3245` warnings are six unresolved references repeated in each project: `IronPython`, `IronPython.Modules`, `IronPython.SQLite`, `IronPython.Wpf`, `Microsoft.Dynamic`, and `Microsoft.Scripting`. The 60 compiler errors are secondary missing types/namespaces (`ScriptEngine`, `IronPython`, `Microsoft.Scripting`, `ScriptScope`, `ErrorListener`, `ScriptSource`, `Severity`, and `SourceSpan`). The other four warnings are `MSB3539` about `BaseIntermediateOutputPath` being set after MSBuild has consumed it; this warning is separate from the unresolved-reference failure.
- Source-layout comparison confirms the incompatibility is structural, not a one-line reference-path defect. Vega's shared `dev/Directory.Build.props` pins `net48` and `bin/engines`; its two engine projects build `IPY2711PR`/`IPY340PR` from the shared legacy loader targets and expect prefixed `pyRevitLabs.IronPython*` binaries. The checked-in engine payload instead uses `bin/netcore/engines/IPY2712PR` and `IPY342` with unprefixed `IronPython*` files. Pinned v7 has separate `pyRevitLoader.2712PR` and `pyRevitLoader.342` project directories, feature-driven shared loader targets and updated runtime target-framework configuration (including `net8.0-windows` for Revit 2025). Its release asset tree also differs materially from Vega's local DLL hashes.
- **Decision: no-go on copying DLLs or making a narrow build-file patch.** The failure involves coordinated engine IDs, assembly naming, output layout, target frameworks, project composition, and deployment behavior. Next runtime work must first map Vega-only loader/runtime changes and reconcile the entire engine/runtime build graph against verified v7 sources/assets; do not replace whole directories or treat a successful `labs` build as runtime validation.
- FilterLegend's `match.filter_utils` source is present upstream at `extensions/pyRevitTools.extension/lib/match/filter_utils.py` but is absent from the Vega integration worktree. Do not assume that deploying Vega also deploys the upstream pyRevitTools extension. Before porting FilterLegend, either include and review the required library (including its transitive imports) in the Vega extension or refactor the tool to an approved local dependency.
- The build reproduction and output log are in session storage, outside the repository. The diagnostic worktree already contains generated build artifacts from prior validation; no cleanup or restoration was run. The integration helper worktree remains unchanged by this reproduction.

### Task block 2.3e — integrate ElementId and CLR-list prerequisites

- In the active `C:\Tinker\pyRevit\Project Vega` checkout on branch `Vega-1.3.2`, added `pyrevit.compat.get_elementid_from_value_func()` with the upstream Revit 2024+ `System.Int64` constructor boundary and added `pyrevit.framework.to_clr_list()` using `List[T].Add()` for cross-engine Python iterable conversion. Corrected two directly related ElementId helper docstring examples/description.
- Added `tests/test_compat_shared_api.py` using standard-library `unittest` and lightweight .NET/Revit stubs. Both tests passed: ElementId integer type/value behavior for Revit 2022, 2023, 2024, and 2025; CLR-list element type, ordering, generator input, and empty input.
- Python 3.10 `py_compile` passed for both library modules and the test. `git diff --check` passed for the three code/test paths. No dependency manifests, loader/build files, binaries, changelog, or `Vega-test` files were changed.
- Revit-host validation remains outstanding. The helper changes are uncommitted in the active working tree and have not been copied to `Vega-test`; host testing must be done by the owner after manually copying the scoped changes, or after a new dedicated test clone is prepared.
- **Next block:** port the parameter data-type and Yes/No helpers from the isolated prototype into the active workspace, add focused tests for pre-2022 and 2022+ behavior, then move to the units helpers. Keep ExternalEvent, WPF, and Extensible Storage helpers gated on Revit-host validation and runtime-foundation progress.
### Task block 2.3f — integrate parameter type helpers

- Added `get_parameter_data_type` and `is_yesno_parameter` to `pyrevit.revit.db` and exported both via `__all__`. The 2022 boundary is explicit: Revit 2021 and earlier use `ParameterType`; Revit 2022+ uses `GetDataType` and compares Yes/No against `DB.SpecTypeId.Boolean.YesNo`.
- Kept failures from unexpected Revit API calls visible rather than converting broad exceptions to `None`/`False`. `is_yesno_parameter(None)` returns `False` for the ordinary absent-definition case.
- Extended `tests/test_compat_shared_api.py`; standard-library unit tests now cover the old/new API split in Revit 2021–2025, positive/negative Yes/No results, absent definitions, propagated API errors, and exports. All three top-level tests passed; the version cases run as subtests.
- These tests use controlled fakes and do not verify Revit API behavior in a host. No callers were rewired and no Revit-host validation has occurred. All edits are in the active `Vega-1.3.2` workspace; `Vega-test` remains untouched.