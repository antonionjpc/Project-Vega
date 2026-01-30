[See Contributing to pyRevit Source on pyRevit Wiki](https://pyrevitlabs.notion.site/Contributing-to-pyRevit-Source-6d25a5ac62c44bd9a0e9aefb8debefa2?pvs=4)

## Link Hygiene Directive

When restructuring directories or moving demo/sample assets:

- Always review and update all link references across the repository.
- Ensure any README or Index files use proper hyperlink formatting to aid navigation.
- Prefer tests-local locations for demos (e.g., `tests/demos/...`) to avoid runtime conflicts.
- Point demos to the runtime stylesheet at `extensions/JPC Admin.extension/lib/ui/vega-outputstyles.css`.
- Remove or consolidate duplicate demo pages in `docs/` unless explicitly archiving/versioning.
