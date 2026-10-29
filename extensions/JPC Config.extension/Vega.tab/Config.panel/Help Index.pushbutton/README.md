# Autodesk Troubleshooting

Search advanced Revit diagnostics and troubleshooting articles from Autodesk
support, forums, and other sources. The ribbon displays “Autodesk
Troubleshooting”; the internal `Help Index.pushbutton` path remains unchanged
to preserve bundle identity and layout references.

The command locates the deployed clone’s `docs` folder regardless of install
path. It opens `documented-issues.html` first, then tries these fallbacks in
order:

1. `Documented_Issues_v1.xml`
2. `v4_JPCVega Extensions Documentation.xml`
3. `diagnostics.xml`

If the docs folder or all supported files are missing, it shows an alert with
the expected location. Include `docs/` at the clone root when deploying.

To regenerate the static searchable page after updating its XML source, run:

```powershell
python docs/generate_documented_issues.py
```

Local lint warnings that `pyrevit` cannot be resolved are expected outside the
pyRevit runtime; the host supplies those imports in Revit.
