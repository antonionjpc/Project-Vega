# JPC Admin UI Helpers (Runtime)

This folder contains the canonical UI helpers and stylesheet used by the Admin model checker and related tools.

Runtime dependencies referenced by `checks/model_health_check.py`:

- `output_style.py` — applies the Vega dark theme (`apply_vega_output_theme`) to pyRevit output.
- `vega-outputstyles.css` — stylesheet used by the output theme.
- `chart_theme.py` — inline chart HTML builders, palettes (`get_palette`), and color helpers (`segment_colors_for`).
- `omada_dashboard.py` — Omada-styled cards/KPI rows and action helpers.

Notes:

- Demo and preview files live under `docs/` and `tests/` and are not imported at runtime.
- Older iterations live under `todo/` for reference.
- Prefer palette/color helpers (`get_palette`, `segment_colors_for`) over hardcoded color arrays.
