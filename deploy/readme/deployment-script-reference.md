# Deployment Script Reference

## Script Hierarchy

1. Entry Points:
   - `execpol-override.ps1` (execution policy bypass wrapper; **recommended launcher during development**, or manual install)
   - `deploy-JPCVega.ps1` (deployment orchestration)
   - `Powershell.bat` (includes executoion policy bypass for systems with restricted execution policies; **preferred convenience wrapper for automated install**)
   See also: [Installation Instructions](./INSTALLING.md)

2. Core Scripts:
   - `config-JPCVega.ps1` (main configuration and operations)
   - PathResolver module: `PathResolver.psd1`/`PathResolver.psm1` (path resolution)

## File Locations

All deployment scripts reside in:

```text
<deployment_root>\install\
```

Where `<deployment_root>` is the Deployment Stack root (the folder you copy to target machines). See also: [Installation Instructions](./INSTALLING.md).

## Dependencies

Located in `<deployment_root>\\dependencies\\`:

- `NDP481-x86-x64-AllOS-ENU.exe` (.NET Framework)
- `pyRevit_CLI_5.2.0.25181_admin_signed.exe` (pyRevit CLI)

## Extensions

Packaged inside `JPCVega-<version>.zip` under `Extensions/` (at the package root). The installer extracts the zip to the pyRevit clone directory (e.g., `<pyrevit_root>\Vega-<version>\`), resulting in:

- `<pyrevit_ro</pyrevit_root>ot>\Vega-<version>\Extensions\JPC Vega.extension`
- `<pyrevit_root>\Vega-<version>\Extensions\JPC Config.extension`
- `<pyrevit_root>\Vega-<version>\Extensions\JPC Admin.extension` (optional)

Where `<pyrevit_root>` is resolved dynamically by pyRevit (not hardcoded).

## Notes

- `deploy-JPCVega.ps1` includes retry logic for CLI detection and enhanced logging.
- Ensure the PathResolver module (`PathResolver.psd1/.psm1`) is present in the Deployment Stack for resolving paths dynamically.
- See also: [dev-build-instructions.md](./dev-build-instructions.md) for how to stage and ship the Deployment Stack.
