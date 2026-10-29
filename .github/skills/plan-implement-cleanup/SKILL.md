---
name: plan-implement-cleanup
description: 'Plan a task, implement it, then run a narrow cleanup pass before finishing.'
disable-model-invocation: true
---
# Plan, implement, and cleanup

Use this workflow for tasks that span multiple files, domains, or ambiguous scope.

1. Start with a brief planning pass using the `implementation-planner` agent.
2. Confirm the task boundary, success criteria, and validation path.
3. Perform the smallest implementation that satisfies the plan.
4. Summarize what changed, why it changed, and what was validated.
5. Run a targeted cleanup pass with `cleanup-specialist` scoped to the modified files.
6. Finish with a concise hand-off summary for the next agent or session.

If the task is simple or single-file, keep the process lightweight but still preserve the same hand-off structure.
