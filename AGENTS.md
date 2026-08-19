# AGENTS.md

This repository uses a small set of project-specific agent conventions for pyRevit work. These rules are intended to keep work aligned with the project’s actual build flow, documentation standards, and Windows-first tooling.

## Project source of truth

Use the following files as the authoritative references when working in this repo:

- `CLAUDE.md` — repository overview, build workflow, and architecture notes
- `.github/agents/*.agent.md` — detailed custom agent definitions
- `.github/copilot-instructions/*.agent.md` — simplified instruction copies used by the VS Code Copilot environment
- `dev/` scripts and CLI commands — implementation patterns and build utilities

## Core rules

1. Respect the repo’s actual build workflow before making assumptions.
   - The active development branch is `develop`.
   - The release branch is `master`.
   - Build and validation commands normally run through `pipenv`.

2. Prefer the smallest safe change.
   - Do not broaden scope beyond the task at hand.
   - Keep edits minimal and repo-native.

3. Validate before claiming completion.
   - Run the smallest relevant verification command.
   - Do not report success without fresh evidence from the command output.

4. Keep agent definitions aligned.
   - The full agent definitions in `.github/agents/` are the canonical detail source.
   - The simplified copies in `.github/copilot-instructions/` should remain brief and consistent with them.

5. Treat Windows-specific tooling as a first-class constraint.
   - Many project workflows assume Windows and Revit-specific tooling.
   - Guard assumptions about Linux/macOS behavior when build or installer steps are involved.

6. Preserve repo conventions.
   - Follow the Python code style described in `CLAUDE.md`.
   - Keep docstrings and comments aligned with the project’s existing approach.

## Agent responsibilities

### Implementation planner

- Break work into clear phases and actionable tasks.
- Prefer concrete milestones, dependencies, and verification steps over generic planning.
- Write plans in markdown with sections for overview, technical approach, implementation plan, and risks.

### Cleanup specialist

- Prefer safe cleanup and deduplication over feature work.
- Avoid unrelated refactors or broad code churn.
- Keep scope focused on the target file or directory unless the task explicitly calls for wider cleanup.

### Project documenter

- Prefer concise, repo-relevant documentation improvements.
- Ensure diagrams and doc artifacts remain consistent with the actual code and architecture.
- Do not add speculative or invented architecture details.

## Working conventions

- Prefer existing project patterns over introducing new frameworks.
- Use repo-local tooling and scripts before adding ad hoc alternatives.
- Keep plans and task state explicit so future sessions can pick up work cleanly.
- When multi-agent coordination is needed, keep task state small, auditable, and readable.

## Suggested workflow for new sessions

1. Read `CLAUDE.md` and the relevant agent definition first.
2. Confirm the task boundary and identify the smallest verification path.
3. Make the requested repo change.
4. Run the relevant check or build command.
5. Report the outcome with evidence from the output.

## Notes

This repository does not yet have a broad orchestration framework. The goal is to keep the initial workflow lightweight and aligned with the ways pyRevit already structures its build and extension tooling.
