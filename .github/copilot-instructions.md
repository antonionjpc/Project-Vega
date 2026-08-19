<!-- mermaid-ai-skills:start -->
## Mermaid Diagrams

When the user asks to create, edit, or visualize a diagram, follow the
instructions in `.github/instructions/mermaid.instructions.md`.
<!-- mermaid-ai-skills:end -->

## Agent Coordination

These rules apply automatically to every session in this repository so hand-offs stay consistent and durable.

- For any task that touches multiple files, multiple domains, or a change with ambiguous scope, invoke the `implementation-planner` agent before editing.
- Treat the planner output as the working scope and milestone list for the task.
- Keep the work narrow: do not broaden scope beyond the agreed plan unless the user explicitly changes the requirement.
- Preserve the hand-off by summarizing the completed work, remaining risks, and validation evidence before the next agent continues.
- After implementation, run a focused cleanup pass with `cleanup-specialist` scoped only to the files touched by the work.
- Store durable cross-session facts in the repo or session memory when they should persist across future chats.
- Prefer the smallest relevant validation command; avoid broad build or test loops when a focused check is sufficient.
- Keep cost and efficiency in mind: avoid exploratory churn, repeated reads, and broad refactors when a narrow path will satisfy the task.
