# Project Vega pyRevit 7.0 Modernization Plan

## Goal

Move the Vega fork from its recorded pyRevit 5.2 baseline toward upstream pyRevit 7.0 while preserving Vega-specific behavior. Use [the 7.x changelog](../../deploy/dependencies/7.x/changelog.md) as the feature brief. Integrate runtime and shared dependencies before tools; do not bulk-copy upstream files without first mapping their dependencies and Vega-specific changes.

## Baseline and working rules

**Current release disposition (2026-10-29):** the owner has authorized completion
and a push to a new `Vega-2.0` branch. Earlier branch/copy restrictions below are
historical; subsequent authorized copies and this release decision supersede
them. See [Vega 2.0 release notes](vega-2.0-release.md) for the current candidate
boundary, deferred tools, host-validation limits, packaging, and rollback.

- Recorded source version: `5.2.0.25181`.
- Target: upstream stable tag `v7.0.0.26278+2233` at `ccc49398b26fece01eb16ac3c773070c86d9becc` (`release/version` = `7.0.0.26278`). Key DLL metadata in `Vega-test` identifies this upstream commit, but its top-level metadata remains 5.2.0.25181; this is not evidence of a complete v7 installation. Validate the supported Revit/.NET smoke matrix before implementation.
- Perform all source edits in the active Project Vega checkout on branch `Vega-1.3.2`. Keep the attached `C:\pyRevit\Vega\Vega-test` clone untouched; the owner copies approved files there manually for Revit testing.
- Existing worktree changes include the 7.x changelog and tracked generated files under `dev/**/obj/**`. Preserve them. Never stage broadly, clean, reset, or restore them as part of this effort.
- Avoid build/clean commands in the active checkout while tracked generated outputs are dirty. Run focused source-level checks here; use a disposable validation workspace for builds without moving source edits out of the active checkout.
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

### 2.1 Confirm integration workspace

Use the active Project Vega checkout on `Vega-1.3.2` as the source integration workspace. Preserve unrelated dirty paths and record scoped diffs per task block. Keep `Vega-test` untouched; use a separate disposable clone only for later Revit-host validation.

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

The runtime/build foundation remains incomplete. Six shared helpers (`get_elementid_from_value_func`, `to_clr_list`, `get_parameter_data_type`, `is_yesno_parameter`, `format_length`, `get_unit_info`) are integrated and covered by stub-based tests in the active `Vega-1.3.2` workspace; the ExternalEvent, WPF and Extensible Storage prototypes remain isolated in `C:\VegaV7Compat`. No changes were made to the attached `C:\pyRevit\Vega\Vega-test` clone. No FilterLegend bundle has been ported. Its `match.filter_utils` dependency is absent from the Vega source tree and must be resolved before enabling that command. Unit/stub tests do not substitute for the planned Revit smoke matrix.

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
- **Next block (superseded by 2.3f and 2.3g):** review remaining shared prerequisites and pick the next independently testable block. Keep ExternalEvent, WPF, and Extensible Storage helpers gated on Revit-host validation and runtime-foundation progress.

### Task block 2.3f — integrate parameter type helpers

- Added `get_parameter_data_type` and `is_yesno_parameter` to `pyrevit.revit.db` and exported both via `__all__`. The 2022 boundary is explicit: Revit 2021 and earlier use `ParameterType`; Revit 2022+ uses `GetDataType` and compares Yes/No against `DB.SpecTypeId.Boolean.YesNo`.
- Kept failures from unexpected Revit API calls visible rather than converting broad exceptions to `None`/`False`. `is_yesno_parameter(None)` returns `False` for the ordinary absent-definition case.
- Extended `tests/test_compat_shared_api.py`; standard-library unit tests now cover the old/new API split in Revit 2021–2025, positive/negative Yes/No results, absent definitions, propagated API errors, and exports. All three top-level tests passed; the version cases run as subtests.
- These tests use controlled fakes and do not verify Revit API behavior in a host. No callers were rewired and no Revit-host validation has occurred. All edits are in the active `Vega-1.3.2` workspace; `Vega-test` remains untouched.

### Task block 2.3g — integrate unit formatting helpers

- Added `pyrevit.revit.units.format_length()` (Revit 2021 `UT_Length` path, 2022+ `SpecTypeId.Length` path) and `get_unit_info()` (Revit 2022+; empty symbol has no label; older Revit raises `PyRevitException`).
- Added `tests/test_revit_units.py`; 6 focused tests passed (9 total with `test_compat_shared_api.py`). Stub-based only; no Revit-host validation. No tool consumers wired. `Vega-test` untouched.

### Task block 2.3h — integrate `execute_in_revit_context`

- Extended the existing `pyrevit/revit/events.py` with `execute_in_revit_context()` (queue plus a lazily created ExternalEvent; IronPython only), ported from the `C:\VegaV7Compat` prototype. Deviation from the prototype: the non-IronPython guard now `raise`s `PyRevitCPythonNotSupported` (the prototype built the exception without raising it).
- Added `tests/test_revit_events.py` (4 tests: non-IronPython guard, deferred execution with args, denied request discards the callback, an error does not stop the queue). 13 tests pass in total. Stub-based only; **not validated in a Revit host** (ExternalEvent timing and modeless-window use must be checked in Revit before Section Box Navigator, 3D Measure or FamSlide depend on it).
- Unblocks: Section Box Navigator, 3D Measure, FamSlide (together with the earlier helpers). `Vega-test` untouched.

### Task block 2.3i — port diagnostic cleanup commands

- Ported three upstream v7 commands into the agreed Vega locations without changing behavior:
  - `Wipe AVF` -> `extensions/JPC Admin.extension/Vega Admin.tab/Admin.panel/Diagnostics.pulldown/Wipe AVF.pushbutton/`
  - `Wipe External Services` -> `extensions/JPC Admin.extension/Vega Admin.tab/Admin.panel/Diagnostics.pulldown/Wipe External Services.pushbutton/`
  - `Diagnose Invisibility` -> `extensions/JPC Vega.extension/Vega.tab/UI.panel/Diagnose Invisibility.pushbutton/`
- `Diagnose Invisibility` includes the upstream localized resource dictionaries required by its `_t(...)` localization lookup.
- Ran the required focused cleanup pass on just these bundles. One safe cleanup landed: removed an unused `service_key` field/constructor argument from `Wipe External Services`.
- Validation: Python 3.10 `py_compile` passed for all three new scripts and `git diff --check` reported no whitespace issues. Revit-host behavior is still unverified here; owner-side smoke testing in Revit is required after manual copy to `Vega-test`.

### Task block 2.3j — port Family Test (upstream FamSlide)

- Added the upstream FamSlide bundle as the stand-alone `extensions/JPC Admin.extension/Vega Admin.tab/Family Fixes.panel/Family Test.pushbutton`. Ribbon and window branding use Family Test; internal module/resource filenames remain compatible with upstream.
- Preserved the Family Editor-only context, Revit 2022 minimum, persistent engine, localized dictionaries, and upstream placeholder icons. Added required locale lookup and window-position helpers rather than copying entire shared library modules.
- Added `tests/test_family_test_port.py` covering parameter classification/actions, bundle/resources/branding, locale fallback, and window-position helpers. Revit-host testing remains required for live parameter edits, event cleanup, presets, and destructive actions on a disposable family.
- Focused cleanup routed both display-toggle refreshes through the Revit-context bridge and guarded families without a current type. Final Python 3.10 validation: 9 Family Test tests and 4 event-helper tests passed; scoped syntax checks passed and tracked-file `git diff --check` was clean apart from the existing CRLF conversion warning.
- Appended the final upstream tool-gap review to the ship checklist in `new-tools-ribbon-layout.md`. Additional tools require owner approval; previously excluded tools remain excluded.
- All edits remain in Project Vega. No changes were copied to `Vega-test`; no commit or deployment was performed.

### Task block 5.1a — port Relink Textures

- Added `extensions/JPC Admin.extension/Vega Admin.tab/Admin.panel/Links.pulldown/Relink Textures.pushbutton` from the pinned upstream v7 workflow, adapted for Vega with a separate testable `relink_core.py` and upstream placeholder icons.
- Preview lists affected materials, current texture paths, proposed replacements, unresolved references, and ambiguous matches before explicit confirmation. Builds a case-insensitive filename index once; duplicate matches are skipped rather than chosen arbitrarily. Preserves existing valid paths and conservatively preserves unresolved relative/library references.
- Added cancellable discovery/indexing, shared-asset deduplication, a single undoable transaction with per-asset edit scopes, rollback on asset failures, and changed/skipped/failed reporting. Focused cleanup added cancellation checkpoints during nested asset traversal.
- Added `tests/test_relink_textures.py`. Final focused suite: 27 tests passed. Both bundle Python files compiled with the shipped IronPython 2.7 during implementation. Live Revit appearance-asset changes, Undo, and UI behavior still require owner-side testing on a disposable model.
- No runtime/build migration, deployment, or changes to `Vega-test`. Existing approved ribbon placement and excluded tools are unchanged.

### Task block 7.1a — port Section Box Navigator

- Added `extensions/JPC Vega.extension/Vega.tab/UI.panel/Section Box Navigator.pushbutton` from the pinned upstream v7 command, including XAML UI, localized resource dictionaries, and placeholder icons.
- Ported the required dependency package to `extensions/JPC Vega.extension/lib/sbox/sbox_actions.py` and adapted the bundle imports to stay self-contained in the Vega extension layout.
- Added lifecycle guards (`sectionbox_lifecycle.py`) to reject stale/dead deferred callbacks (closed window, disposed view/doc, view-document mismatch) before model actions run through the existing event bridge.
- Added `tests/test_section_box_navigator_port.py` for bundle metadata/resources, local import wiring, known helper mismatches, grid/level navigation logic, and lifecycle guard behavior.
- Focused cleanup removed an unused navigation variable and simplified equivalent exception handling. Final validation: 8 Section Box tests and 4 event-helper tests passed; Python 3.10 `py_compile` passed for the bundle modules and `sbox_actions.py`; scoped `git diff --check` stayed clean.
- Revit-host behavior remains unverified (modeless lifecycle, ExternalEvent timing, preview graphics cleanup, transactions/undo). Manual smoke testing in `Vega-test` is required after owner-side file copy.

### Task block 5.1b — port Automatic Dimensions

- Added the upstream Automatic Dimensions bundle as a stand-alone command at `extensions/JPC Vega.extension/Vega.tab/Drawing Set.panel/Automatic Dimensions.pushbutton/` with geometry, Revit I/O, standards, WPF, metadata, and placeholder icons. No shared API/runtime or excluded tool was changed.
- Preserved the upstream default dry-run, exterior selected-wall and interior room workflows, settings, and reporting. Standards reference values remain disclosed as unverified against a licensed primary NCS source.
- Added `tests/test_automatic_dimensions_port.py` covering bundle resources/import resolution, dry-run non-mutation, offset/scale settings, and pure geometry behavior.
- Focused cleanup hardened standards offset parsing to reject negative/non-finite input while preserving mixed fractions. Final focused validation: 5 tests passed; Python compilation, XAML XML parsing, and scoped `git diff --check` passed. IronPython executable was unavailable for this block.
- Dimension placement/reference behavior remains **not host-validated**. Test in Revit on a disposable model after the runtime and test-clone prerequisites are ready; verify dry-run, undo, openings, angled walls, room boundaries, and cancellation.

### Task block 7.1b — port 3D Measure (source integration only)

- Added the pinned upstream Measure command as a stand-alone button at `extensions/JPC Vega.extension/Vega.tab/Drawing Set.panel/3D Measure.pushbutton/`, including WPF UI, STL preview asset, locale dictionaries, metadata, and placeholder icons. No shared API or runtime files were changed in this block.
- Preserved Revit 2022+, active 3D view/document context, persistent IronPython execution, and the upstream measurement workflow. Added `measure_math.py` to isolate coordinate-only distance/slope calculations for offline tests.
- Added a closed-window guard so queued callbacks do not restart picking after the window closes, and idempotent cleanup for temporary DirectContext3D graphics/server removal.
- Added `tests/test_3d_measure_math.py`; final focused validation: 5 tests passed. Python compilation and scoped `git diff --check` passed. Copied static assets matched the pinned upstream source.
- **Not Revit-host validated or release-ready.** ExternalEvent dispatch and DirectContext3D registration/render/cleanup remain unverified in Revit; test on a disposable model, including close during pending callbacks, cancellation, document/view changes, graphics cleanup, undo, and repeated open/close cycles. Runtime migration remains a separate release gate.

### Final deployment checklist item

- [ ] Compare the completed Project Vega release against the approved pyRevit Labs v7 source for additional useful deployment tools. Record overlap, dependencies, Revit compatibility, ribbon/icon/help requirements, and host-test evidence; obtain owner approval for additions and repeat affected help/release checks before shipping. See the final item in `new-tools-ribbon-layout.md`, section D.

### Task block 2.2a — map runtime contracts and correct engine search path

- Confirmed that `pyrevit.engine.EnginePath` is the directory of the loaded `ScriptExecutor` assembly, while `EngineVersion` is a separate identifier. `pyrevitlib/pyrevit/__init__.py` previously constructed `ENGINES_DIR` from `BIN_DIR/engines/<EngineVersion>`, which does not match the checked-in `bin/netfx/engines/IPY2712PR` and `bin/netcore/engines/IPY2712PR` layouts. Changed it to use `eng.EnginePath`, matching pinned upstream; non-engine contexts still leave `ENGINES_DIR` unset.
- Added `tests/test_engine_path_resolution.py`; both focused tests passed for a loaded engine directory and a non-engine context. This is an offline contract test, not Revit-host validation.
- The runtime remains a coordinated blocker, not solved by this path fix. The local loader projects and embedded standard-library archives still target IronPython 2.7.11/3.4.0 (`IPY2711PR`/`IPY340PR`), while `pyRevitfile` and the pinned v7 runtime assets declare 2.7.12/3.4.0 (`IPY2712PR`/`IPY342`). Local EngineVersion derivation also differs from upstream. `dev/Directory.Build.props` and runtime project references still assume the legacy net48/`bin/engines` layout instead of upstream's netfx/netcore split.
- Compared the verified upstream release archive's engine DLLs to local files by basename and SHA-256. In `netfx`, IPY2712PR had 1 exact match, 13 differing files, and 4 missing files; IPY342 had 7 matches, 6 differing files, and 4 missing files. In `netcore`, IPY2712PR had 13 matches, 11 differing files, and 5 missing files; IPY342 had 8 matches, 4 differing files, and 5 missing files. No binaries were copied or renamed.
- **Remaining gate:** reconcile loader/runtime source, project identities, embedded standard-library resources, target frameworks, references, and runtime-specific asset allowlists as one reviewed block. Build and Revit-host validation remain outstanding; this focused Python path fix does not make the runtime or tool ports release-ready.

### Task block 2.2b — stage pinned IronPython standard-library inputs

- Added the pinned v7 `python_2712pr_lib.zip` and `python_342_lib.zip` from the verified source snapshot to `dev/libs/IronPython/`. SHA-256 hashes match their pinned source counterparts, and both archives contain `os.py`, `ntpath.py`, and `warnings.py`.
- Preserved the existing 2.7.11 and 3.4.0 archives. No engine DLLs, project declarations, or build targets were changed; the newly staged archives are not active until the loader project/runtime migration is wired.
- Next: integrate the matching upstream loader projects and version/resource contract together with framework-aware build paths, then validate using an isolated build output. This archive intake alone does not resolve the Revit startup error or establish .NET 10 compatibility.

### Task block 2.2c — import pinned v7 development source baseline

- Imported all 554 source/build/dependency files under pinned v7 `dev/` into the active checkout, preserving upstream-only additions and updating overlapping files to the pinned source. Generated `obj`, `bin`, `.vs`, and `packages` directories were excluded; Vega-only local files were retained rather than deleted. The import includes the .NET 10 Revit 2027 runtime project, modern `netfx`/`netcore` build path rules, 2.7.12/3.4.2 loader projects, and required development libraries.
- Verified every one of those 554 files is byte-identical to the pinned upstream snapshot. MSBuild property evaluation (no build/restore) confirms the loader resolves to `bin/netfx/engines` for `net48` and `bin/netcore/engines` for `net8.0-windows`; the Revit 2027 runtime project resolves `net10.0-windows` and `bin/netcore/engines`.
- The focused Python modernization suite still passes (69 tests). `git diff --check` reports only Git's expected LF-to-CRLF notices for copied upstream text files; no whitespace errors were reported.
- **Not yet build- or Revit-host validated.** The copied build/runtime source is an upstream baseline, not yet a proven Vega integration. Core Python runtime/library parity, engine payload alignment, dependency restore/build, and Vega overlay review remain required. No changes to `extensions/`, `Vega-test`, or generated outputs were made.

### Task block 2.2d — align upstream runtime, library, and vendor payloads

- Imported the 370-file payload from the checksum-verified pinned v7 release archive into `bin/`; all imported files matched the archive hashes. Upstream-only payloads were added and Vega-only files were retained.
- Imported 255 pinned upstream `pyrevitlib/` files while retaining local-only files. Preserved the Vega-specific safer, version-aware parameter-type helper and corrected the CPython guard to raise `PyRevitCPythonNotSupported`; the focused tests cover these behaviors.
- Imported all 1,101 pinned upstream `site-packages/` files; SHA-256 verification found no missing or mismatched imported files. Local-only vendor files were retained. This uses upstream package versions as the runtime baseline rather than deleting Vega-only packages.
- Confirmed that local `pyRevitfile` engine declarations already match pinned upstream (IronPython 2.7.12, IronPython 3.4.2, and CPython 3.12.3). Kept Vega's deployment profiles and extension paths; no deployment-configuration edit was needed.
- Re-ran the focused offline suite after the imports: 69 tests passed. Python syntax compilation passed for the integrated shared-library modules and relevant tests.
- Repeated builds serially in the isolated `VegaRuntimeValidation-24053a6a67ff43429fa07091df93991c` snapshot: the loader succeeded for `net48` (6 nullable warnings, 0 errors) and `net8.0-windows` (5 nullable warnings, 0 errors); the Revit 2025 `net8.0-windows` runtime succeeded with 0 warnings and 0 errors. These builds did not run in the active checkout.
- A focused cleanup pass removed only the 31 reported whitespace issues in imported upstream text files (trailing spaces or extra blank lines at EOF), with no semantic changes. The final `git diff --check` passed; Git emitted only expected LF-to-CRLF conversion notices.
- **Readiness boundary:** this closes the source/build readiness check for the Revit 2025/.NET 8 lane only. Revit-host startup, engine initialization, ribbon loading, and existing-command regression tests remain required before promotion. The machine has .NET SDKs 8 and 9 but no .NET 10 SDK, so Revit 2027/.NET 10 remains unbuilt and unvalidated. `Vega-test` was not changed or used.

### Task block 2.2e — reconcile Vega startup and ribbon discovery

- Resumed on `Vega-1.3.2` after the restart. The .NET SDK inventory still contains only 8 and 9; the .NET 10 build gate remains open.
- Traced v7 startup through the C# session manager, `session_preload.py` / `session_postload.py`, and `sessionmgr.perform_preload()` / `perform_postload()`. The retained Vega Config startup script and Reload command use APIs still present in the imported Python library. The Settings command's `user_config` attributes also remain defined; this source inspection does not prove live WPF or Revit behavior.
- Preserve decisions: keep `pyRevitfile` engine declarations and Vega deployment profiles; keep each JPC extension's manifest, startup script, ribbon containers, scripts, and icons. Keep `extensions/extensions.json` as Vega's existing optional-package registry: v7 discovers installed JPC extensions from their directories/manifests, not from entries in that registry. No upstream ribbon or optional packages were imported.
- The shipped v7 parser initially produced 57 warnings because 29 retained Vega/Admin bundle files used unsupported `en` localization keys. Changed only those keys to canonical `en_us`, retaining their existing title/tooltip values and all placement/context metadata. This restores localized metadata that v7 otherwise discards.
- Added [Test-VegaStartup.ps1](../../tests/Test-VegaStartup.ps1), a repeatable, no-Revit probe using the actual shipped parser and an isolated read-only configuration factory. It does not run startup/command scripts, attach a clone, or discover/migrate the owner's settings. It checks all three JPC manifests, rocket-mode compatibility, Config startup-script discovery, English metadata retention, and 13 representative/approved command paths and script files. Bundle-local icon gaps are reported separately from parser failures.
- Run from the repository root in a fresh process:

  ```powershell
  pwsh -NoProfile -File .\tests\Test-VegaStartup.ps1
  powershell.exe -NoProfile -File .\tests\Test-VegaStartup.ps1 -Framework netfx -RevitYear 2024
  ```

- Validation: .NET core parser with Revit 2025 metadata and .NET Framework parser with Revit 2024 metadata each discovered 7 Config, 47 Admin, and 65 Vega script commands, with no warnings/errors. All 69 focused Python modernization tests passed again.
- Asset review: Wipe AVF, Wipe External Services, and Diagnose Invisibility have no bundle-local icon pair in either Vega or the pinned upstream source. Their icon work remains on the ship checklist; the two Wipe commands are under an existing icon-bearing Diagnostics container. No existing icon was replaced and no new placeholder was invented in this block.
- The scoped cleanup pass made no further edits. Both real-parser checks and `git diff --check` passed; the Python suite was run with the existing `unittest` command, not pytest.
- **Remaining gates:** these are offline discovery checks, not Revit startup/ribbon rendering or command-execution tests. Complete host validation in an owner-approved separate clone before promotion; do not modify `Vega-test`. .NET 10/Revit 2027 builds, full Vega overlay review, Help Docs regeneration, Issue Set Check's owner-defined rules, and the final upstream tool-gap review remain pending. No build, deployment, or commit was performed in this block.

### Task block 8.1 — refresh portable static Help Docs

- Continued offline only because authorization for a new Revit test attachment was unavailable. No Revit process, clone registration, deployment, or SDK installation was started.
- Regenerated `docs/directories.html` and `docs/tree-data.json` for the eight integrated tools. Issue Set Check has no bundle and remains absent from the help; its owner-defined rules are still a separate prerequisite. This is not a claim that all nine proposed tools exist.
- The first generation revealed directly coupled defects: regex-based YAML extraction leaked other locale entries into English text, sometimes returned only a block marker, and Windows PowerShell read non-ASCII source as legacy encoding. Replaced field extraction with the already-shipped YamlDotNet parser and explicit UTF-8 reads. Corrected ordered-dictionary traversal so nested icon paths become portable relative URLs instead of absolute workstation paths. Recognized additional existing bundle/container types and removed the misleading hardcoded 5.2 footer version.
- Generator input, YAML, and output failures now terminate explicitly instead of returning empty success-shaped results. A missing-extension-directory check produced a nonzero process exit.
- Added `docs` to the existing ribbon deployment profiles (`corex`, `base`, `basepublic`, `basex`) so the Help Docs target and its CSS/JavaScript/JSON ship alongside the extension. Retained the engine-only `core` profile and all existing profile entries.
- Added [test_help_docs.py](../../tests/test_help_docs.py): validates matching embedded/standalone JSON, the eight tools' approved help locations and substantive English descriptions, portable existing icon URLs, CSS/JavaScript assets, deployment-profile coverage, and no advertised Issue Set Check. Both Windows PowerShell and PowerShell Core generation passed. The combined suite passed 75 tests (69 existing plus 6 help checks).
- Scoped cleanup removed the workstation-specific path from the generated footer. Generated HTML/JSON line endings are normalized to LF on both PowerShell editions to keep the checked-in output portable and avoid false trailing-whitespace findings.
- Host-side Help Docs/Help Index clicks, three outstanding diagnostic icon pairs, full overlay review, .NET 10 builds, Issue Set Check requirements, and the final upstream useful-tool comparison remain release gates. Regenerate help again if subsequent approved bundles or metadata change.

### Task block 8.2 — initial offline upstream useful-tool comparison

- Compared the pinned upstream command inventory against existing Vega/Admin bundles and inspected candidate scripts/metadata rather than relying on changelog names. Recorded the evidence, dependencies, compatibility unknowns, proposed placements in existing containers, assets, and host-test requirements in [new-tools-ribbon-layout.md, section E](new-tools-ribbon-layout.md#e-offline-upstream-tool-gap-review-2026-10-26).
- Shortlisted List/Select TitleBlocks on Sheets and Find Used View Templates Filters for owner review only. Neither was added. The latter is distinct from the excluded Filter Legend command.
- Classified Query View Sheet Placement as reuse material for the existing Model Health/Preflight report instead of adding a duplicate button. Preserved all previous exclusions and the distinction between upstream tools and the unimplemented Vega-original Issue Set Check.
- This is an offline candidate review, not a replacement for the required final comparison after host validation and overlay review. The remaining release gates are unchanged; no deployment, Revit attachment, runtime installation, or commit was performed.

### Task block 2.2f — embedded-engine imports and IronPython 3 build coverage

- Continued the retained Vega overlay audit without rewriting tools speculatively. The inspected forms facade, parameter helpers, and dynamically exported event types remain available. No direct `requests` imports were found in the extension scripts; guarded browser fallbacks and pre-existing missing `script.get_bundle()` calls were not treated as new v7 regressions. This is not a completed behavioral audit of all Vega commands.
- Added [Test-VegaEngineImports.ps1](../../tests/Test-VegaEngineImports.ps1), a repeatable host-free probe using the active checkout's shipped engine DLLs and the selected loader's embedded standard-library zip through `ResourceMetaPathImporter`, matching `ScriptExecutor.AddEmbeddedLib`. It checks the exact IronPython version (2.7.12 or 3.4.2), the original `os` / `ntpath` / `warnings` import chain, warning capture, JSON serialization, and imports of the vendored `xlsxwriter` and `xlrd` packages. Search paths are isolated to Vega's `site-packages`; package origins are asserted. The engine is shut down in `finally`.
- All four fresh-process checks passed:

  ```powershell
  pwsh -NoProfile -File .\tests\Test-VegaEngineImports.ps1
  pwsh -NoProfile -File .\tests\Test-VegaEngineImports.ps1 -Engine IPY342
  powershell.exe -NoProfile -File .\tests\Test-VegaEngineImports.ps1 -Framework netfx
  powershell.exe -NoProfile -File .\tests\Test-VegaEngineImports.ps1 -Framework netfx -Engine IPY342
  ```

- The netcore probe host was PowerShell 7.5.4 / CLR 9.0.10; the netfx host was Windows PowerShell 5.1.26100.9711 / CLR 4.0.30319.42000. These results do not substitute for Revit 2025's .NET 8 host or Revit 2027's .NET 10 host. XLS imports alone do not verify workbook round-tripping or Revit schedule edits.
- In the existing disposable `VegaRuntimeValidation-24053a6a67ff43429fa07091df93991c` snapshot, built the imported IronPython 3 lane serially using `dotnet build --no-restore --nologo -v:minimal -m:1 -c "Debug IPY342"`:
  - `dev\pyRevitLoader\pyRevitLoader.342\pyRevitLoader.342.csproj -f net8.0-windows`: passed, 5 nullable warnings, 0 errors.
  - The same loader with `-f net48`: passed, 6 nullable warnings, 0 errors.
  - `dev\pyRevitLabs.PyRevit.Runtime\2025\pyRevitLabs.PyRevit.Runtime.2025.csproj`: passed, 0 warnings, 0 errors.
  - The first loader attempt failed because its assets file was absent. Restored that project's existing dependencies within the disposable snapshot, then reran successfully. No dependency manifest or active-checkout binary was changed by these builds.
- The VS Code test runner did not discover the focused Python tests, so used the established fallback: `.\.venv-1\Scripts\python.exe -m unittest tests.test_engine_path_resolution` passed both tests. The previous 75-test result remains the last combined-suite result; it was not rerun or increased by these PowerShell probes.
- No Revit launch, deployment, attachment change, SDK installation, or commit occurred. `Vega-test` remains untouched. Live startup/ribbon/engine/reload tests, .NET 10 build validation, the remaining overlay behavioral audit, three diagnostic icon pairs, Issue Set Check rules or explicit deferral, and the final upstream useful-tool comparison remain release gates.

### Task block 2.2g — retained-script compilation and XLS round-trip

- Extended [Test-VegaEngineImports.ps1](../../tests/Test-VegaEngineImports.ps1) beyond imports: it now writes an XLSX workbook entirely in memory with the vendored `xlsxwriter` and reads it back through the vendored `xlrd`. Assertions cover the single `Export` sheet, exact headers/dimensions, numeric value/type, Yes/No strings, Unicode text, and preservation of the text ElementId `9007199254740993` (above the exact integer range of an Excel floating-point cell). No workbook files are created.
- Initial failures were in the probe's in-memory assumptions, not verified production regressions: Python 2 xlrd uses `cStringIO`, requiring conversion of IronPython's `io.BytesIO` bytes to `str`; `row_types` returns an array rather than a list. Corrected the probe to use the reader's Python 2 input representation and compare the actual type sequence. Added formatted IronPython tracebacks so future failures retain Python source locations.
- The same probe now enumerates Python files in all three retained JPC extensions and compiles each using the selected shipped IronPython compiler with UTF-8/file semantics. It never executes the compiled scripts or resolves their imports. All three extension inventories must be nonempty; compilation failures are collected and cause a nonzero result. The inventory is discovered rather than hardcoded so future approved tools do not require changing a magic count.
- Reran all four commands from task block 2.2f, each in a fresh process. **All passed**: in-memory workbook assertions and **151 compiled files per lane** (netcore/IPY2712PR, netcore/IPY342, netfx/IPY2712PR, netfx/IPY342). Hosts remained PowerShell 7.5.4 / CLR 9.0.10 and Windows PowerShell 5.1.26100.9711 / CLR 4.0.30319.42000. No `#!` engine directives were found in the current extension Python inventory. Compile success does not establish CPython runtime compatibility or optional IronPython 3 command behavior.
- Confirmed installed SDKs remain 8.0.100, 8.0.403, 9.0.200, and 9.0.203; .NET 10 is still unavailable. The owner was unavailable to approve SDK installation or separate Revit testing, so continued source-only validation. No scope decision for Issue Set Check was inferred from that unavailable response.
- This closes the actual-engine syntax check and vendored XLS serialization check, not the remaining Revit API/behavioral audit. Revit-host startup, UI rendering, transactions, command lifecycle, .NET 10 builds, diagnostic icons, Issue Set Check scope, and final release-candidate upstream comparison remain open. No active clone, deployed binaries, user configuration, or Revit process was changed.

### Task block 2.2h — reconcile retained Settings attachment controls

- Compared the retained Vega Settings implementation with the pinned v7 Settings source and confirmed two integration gaps: its supported-version list stopped at 2026, and its attachment write path still used the default cached lookup. The integrated v7 `userconfig.get_current_attachment(cached=True)` facade explicitly requires `cached=False` to observe out-of-process attachment changes before rewriting a manifest.
- Added Revit 2027 to the existing version list, preserving 2017–2026 and the existing installed-product/permission checks. Updated only `SettingsWindow.update_addinfiles` to request a fresh attachment before choosing the clone and checking all-users ownership. Preserved read-only engine-discovery caching, Vega's direct reload implementation, Settings layout, icons, and all other controls. No new Agent UI or other Settings features were added in this bounded block.
- Added [test_settings_compat.py](../../tests/test_settings_compat.py), executing the actual extracted Settings methods with faked configuration, products, UI controls, and attachment APIs. Nine tests cover the version list; installed/current/all-users/unattached/uninstalled states; fresh clone selection; enabled attach/detach versus disabled controls; missing attachment logging; no selected engine; restart notification; and propagation of attachment-write errors. No real attachment API is invoked.
- Before the fix, the new suite produced six failures and one error across nine tests, exposing the missing 2027 control and stale-clone writes. After the fix, `.\.venv-1\Scripts\python.exe -m unittest tests.test_settings_compat tests.test_engine_path_resolution` passed all 11 tests. These are focused results, not a rerun of the previous combined suite.
- Reran `pwsh -NoProfile -File .\tests\Test-VegaEngineImports.ps1`: default IPY2712PR/netcore import and in-memory XLS checks passed, and all 151 retained extension Python files compiled, including the edited Settings script. This remains a PowerShell 7.5.4 / CLR 9.0.10 check, not live Revit validation.
- The scoped cleanup pass required no edits; the final focused unittest rerun passed all 11 tests. Task-scoped `git diff --check` passed. A whole-worktree check reported unrelated trailing whitespace in `deploy/rvtconfig/Revit-25.ini` at line 101; that file was not changed by this task and was left untouched.
- This block changes future Settings behavior only when the owner deploys the edited script and uses the dialog; the verification did not modify any Revit attachment or configuration, deploy binaries, launch Revit, install an SDK, or touch `Vega-test`. The remaining release gates from task block 2.2g are unchanged.

### Task block 2.2i — authorized local .NET 10 / Revit 2027 build validation

- On 2026-10-28, the owner authorized local SDK installation and isolated builds. Microsoft's official installer (`https://dot.net/v1/dotnet-install.ps1`, `-Channel 10.0 -Quality ga -NoPath`) installed stable SDK 10.0.403 (MSBuild 18.9.15, runtime 10.0.14).
- The SDK is outside the repository at `C:\Users\antonion\.copilot\session-state\ef625dfb-8887-466f-bf7e-8401f813597b\files\dotnet-10`; builds invoked its `dotnet.exe` by absolute path. No repository SDK configuration, persisted PATH, or system SDK installation changed. Normal `dotnet --version` remains 9.0.203; system SDKs remain 8.0.100, 8.0.403, 9.0.200, and 9.0.203.
- The installer’s remote/local package-size comparison was unmeasurable; extraction and SDK startup succeeded, but no independent archive-checksum verification is claimed. The first CLI run provisioned an ASP.NET Core HTTPS development certificate in the user profile. No trust command was run; later invocations set `DOTNET_GENERATE_ASPNET_CERTIFICATE=false`. No workloads were requested or installed.
- Reused disposable snapshot `VegaRuntimeValidation-24053a6a67ff43429fa07091df93991c`. Refreshed 12 stale build-input copies from the active checkout. SHA-256 comparison of 470 development source/build inputs, excluding generated directories, found zero mismatches. Builds ran only in the snapshot; source parity does not mean every referenced prebuilt dependency was rebuilt.
- The first `--no-restore` attempt failed with `NETSDK1004` because the Revit 2027 project lacked an assets file. Restored its existing dependencies with the local SDK and `-p:Configuration="Debug IPY2712PR"`, without changing manifests. Replayed the initial binary log for diagnosis only; replay was not a build.
- Both subsequent builds of `dev\pyRevitLabs.PyRevit.Runtime\2027\pyRevitLabs.PyRevit.Runtime.2027.csproj` passed in the snapshot:

  ```powershell
  # From the disposable snapshot; $sdk is the absolute task-local dotnet.exe path.
  & $sdk build dev\pyRevitLabs.PyRevit.Runtime\2027\pyRevitLabs.PyRevit.Runtime.2027.csproj --no-restore --nologo -v:minimal -m:1 -c "Debug IPY2712PR"
  & $sdk build dev\pyRevitLabs.PyRevit.Runtime\2027\pyRevitLabs.PyRevit.Runtime.2027.csproj --no-restore --nologo -v:minimal -m:1 -c "Debug IPY342"
  ```

  | Configuration | Target | Result |
  | --- | --- | --- |
  | Debug IPY2712PR | net10.0-windows | 0 warnings, 0 errors |
  | Debug IPY342 | net10.0-windows | 0 warnings, 0 errors |

- Confirmed both runtime DLLs exist; normal deployment targets copied outputs only into the snapshot’s engine directories. Binary logs are in session storage: `net10-2027-ipy2-initial.binlog`, `net10-2027-ipy2-restored.binlog`, and `net10-2027-ipy3.binlog`. SDK and logs remain outside commits.
- **Gate cleared:** local .NET 10 availability and Revit 2027 runtime compilation for both IronPython configurations. This does not establish release-mode/full-product builds or execution inside Revit 2027. Live Revit startup/ribbon/engine/reload tests, remaining overlay behavioral testing, diagnostic icon decisions, Issue Set Check rules or explicit deferral, and the final release-candidate upstream comparison remain open. No active-checkout binaries, deployed clone, Revit process, or attachment changed.

### Task block 2.2j — English-only Vega resources and authorized test-clone copy

- The owner authorized copying the coordinated candidate into `C:\pyRevit\Vega\Vega-test` and then requested removal of non-English localization files/references, especially YAML. Copying was initially blocked while Revit was running; the owner subsequently closed it. The English-only scope is the three JPC extensions; shared upstream pyRevit and third-party localization remain intact. Global language preferences and generic locale helpers are not removed: they are shared functionality and provide the English fallback used by the retained windows.
- Removed non-English title/tooltip mappings from seven multilingual bundle YAML files while preserving every effective English value and all unrelated metadata. A structural PyYAML node-span transformation verified parsed equality against the intended English-only tree before writing each file, retaining comments/formatting outside the removed entries. An initial EOF-span error was detected by that equality check before the affected YAML was written, then corrected.
- Removed 35 non-English XAML resource dictionaries across the extensions, retaining nine English dictionaries. Each removed file had a verified English counterpart. Preimages and a removal manifest are saved in session storage. Existing locale-aware WPF/string helpers fall back to those English resources; no dangling explicit language-file references were introduced.
- Added `tests/test_english_only_extensions.py` to check YAML language entries, the retained English resource inventory/XML, and real English string lookup under a simulated French host for all resource keys. Updated Family Test's resource-inventory assertions to the new English-only requirement; its generic shared-core locale-helper tests remain intact.
- Both shipped parser lanes still discover 119 commands and all 13 required placements with zero warnings/errors after cleanup. The same three previously recorded diagnostic icon gaps remain. These are offline checks, not live Revit validation.
- The test-clone copy uses a full verified pre-copy backup, a non-destructive overlay of `bin`, `pyrevitlib`, `site-packages`, `extensions`, `docs`, and `pyRevitfile`, plus targeted removal of obsolete non-English JPC dictionaries backed up first. Destination-only files otherwise remain intact. Source/destination payload hashes and preserved-file hashes must match before the copy is reported successful. It copies active-checkout payload, not newly compiled DLLs from the disposable build workspace. No Revit launch or attachment registration is part of the copy.
- Copy completed 2026-10-28 at 15:03:41: verified all 4,687 pre-copy files in `C:\pyRevit\Vega\Vega-test.backup-20261028-150108-237880bb8ffe49b0bf4073b4ff1667fc`, all 2,459 candidate files at the destination, and 2,370 preserved destination-only files. Removed seven obsolete destination language dictionaries after verifying their backup hashes. Logs and manifests are in session storage under `vega-test-copy-20261028-150108-237880bb8ffe49b0bf4073b4ff1667fc`. The English-only regression/help/Settings suite passed 27 tests; no Revit launch or attachment change occurred.

### Task block 8.3 — release icons, refreshed help, and repository hygiene

- The owner requested icon generation, regenerated Help Docs, and private-file exclusions, with a final `Vega-2.0` push and release package as the last preparation step before deployment. The exact branch/clone/repository meaning of `Vega-2.0` remains unconfirmed; no destination was assumed and no commit, push, or package was created.
- Drew eight original 96x96 RGBA light/dark icon pairs locally for the eight implemented tools. No external generation service, API key, or source upload was used. Replaced the five placeholder pairs and supplied the three missing diagnostic pairs. After the owner clarified the separate tab themes, sampled existing icons and revised all pairs to use rounded-square tiles: charcoal `#333333` for Admin and purple `#504277` for Vega, with mint/pink glyphs. Issue Set Check remains unimplemented and received no icon. These assets still require owner visual acceptance in Revit. The owner reports that Revit loads and the tools are visible; this is not full functional validation or icon-theme acceptance.
- Ran `powershell.exe -NoProfile -File .\docs\Generate-DirectoryDocs-Optimized.ps1 -SkipBrowser` after the English-only cleanup and again after icon generation. Both passed; generated HTML and JSON now include the eight tools' icons. Both shipped parser lanes still discover 119 commands and all 13 required placements with zero warnings/errors and no missing-icon notices.
- Updated `.gitignore` after the broad allowlist rules to exclude local IDE state, SDKs/environments, build logs, `.env` files, private configuration, signing material, and local backup directories. Preserved explicit `.env` example/sample/template exceptions and release inputs. Eleven `git check-ignore --no-index` include/exclude assertions passed.
- Removed 14 already-tracked `.vs` cache files from Git's index only; local copies remain on disk. These deletions are staged, not committed. Ignores do not redact history or protect already-tracked files; the final release requires a tracked/staged-file review and local secret scan. No claim of a completed secret audit is made. Existing tracked generated `obj` files remain outside this narrow hygiene pass.
- These source changes occurred after the verified test copy. The attached test clone was not updated again while live testing could be in progress. Refresh the final accepted assets/help in a controlled copy with Revit closed before final release validation.

### Task block 8.4 — user-facing descriptions and Autodesk Troubleshooting

- Following the owner's report that tools are functioning so far, scanned the generated tools data and source YAML for testing-status boilerplate. Removed the `UNVALIDATED: test in Revit before production use.` prefix from 3D Measure's source tooltip, retaining its actual distance/visual-aid/history/clipboard description. This is a user-facing wording change, not a declaration that all release gates have passed. Internal verification records and legitimate tool safety guidance remain intact.
- Confirmed the two help targets before renaming: `Help Docs.pushbutton` opens the tools explainer (`directories.html`), while `Help Index.pushbutton` opens the Autodesk troubleshooting article index (`documented-issues.html`). Retitled the latter **Autodesk Troubleshooting** in its YAML and script metadata, with a matching descriptive tooltip and README. Kept its bundle directory, layout identity, article URLs, and path/fallback behavior unchanged; Help Docs remains the tools explainer.
- Regenerated `docs/directories.html` and `docs/tree-data.json` using the existing generator. All nine focused help tests passed, including new checks for absent testing boilerplate and distinct help titles/primary targets.
- These edits are in the source checkout only, after the last verified test refresh. Do not copy into the attached clone while Revit is running.

### Task block 8.5 — Vega 2.0 release closure

- The final wording refresh copied seven files to the attached test clone on
  2026-10-28 at 15:41:17 and verified all 2,465 coordinated payload files.
- The owner explicitly selected `Vega-2.0` as a new branch on the existing
  repository. With no further specification available, the release boundary is
  the eight integrated tools as a 2.0.0 release candidate. Issue Set Check and
  unapproved upstream additions are deferred, not silently counted as complete.
- Aligned root/release core metadata with the pinned 7.0.0.26278 baseline and
  the separate Vega deployment version with 2.0.0. The runtime library retains
  its full upstream build identifier.
- The final upstream comparison retains the same two future-button candidates
  and Preflight reuse opportunity recorded in section E of the ribbon plan.
  No additional buttons are approved or added.
- Replaced the stale Section Box resource-count check with an exact assertion
  for the sole English dictionary; the initial host-free suite passed all 90
  tests.
- Added exact-commit full-clone packaging and inventory/hash-verifier tests;
  final complete host-free Python discovery passed all 92 tests. Release
  evidence, local redacted secrets audit results, and package hashes
  are retained outside the checkout. Pre-existing generated changes and
  workstation configuration are excluded from the release commit.
- Host acceptance remains bounded by the owner's Revit 2025.5 reports.
  Broader Revit/version/tool acceptance is explicitly not claimed.
