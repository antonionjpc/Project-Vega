---
name: "Project Vega default workflow"
description: "Apply the project handoff workflow by default for ambiguous, multi-file, or multi-step work in this repo. Use this before editing code, then finish with cleanup and a concise handoff summary."
applyTo: "**"
---

# Default project workflow

Use this workflow automatically for any task in this repo that is ambiguous, spans multiple files, or requires a multi-step implementation.

- Start with the `implementation-planner` agent before editing code.
- Keep the change narrow and aligned to the agreed plan.
- Validate with the smallest relevant command that checks the behavior.
- Before finishing, run a targeted cleanup pass with `cleanup-specialist` on the files changed for the task.
- Summarize the work completed, the validation evidence, and the remaining risk or follow-up items.
- Use the repo prompt at `.github/prompts/plan-implement-cleanup.prompt.md` as the shorthand callout when you want the same sequence explicitly named.

When the task is simple or single-file, keep the sequence lightweight, but still preserve the planning and cleanup handoff structure.
