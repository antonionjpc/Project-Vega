# Deployment Script Reference

## Script Hierarchy

1. Entry Points:
   - `execpol-override.bat` (execution policy bypass)
   - `deploy-JPCtools-AI.ps1` (orchestration)

2. Core Scripts:
   - `config-JPCtools-AI.ps1` (main configuration)
   - `PathResolver.ps1` (path resolution logic)

## File Locations

All deployment scripts should be located in:

```
<deployment_root>\00_Deployment Stack\

Where <deployment_root> is the directory containing the deployment files
```

## Dependencies

Located in `.\Dependencies\`:

- `NDP481-x86-x64-AllOS-ENU.exe` (.NET Framework)
- `pyRevit_CLI_4.8.16.24121_admin_signed.exe` (pyRevit CLI)

## Extensions

Located in `.\JPC-Tools\Extensions\`:

- `JPC Vega.extension`
- `Vega Config.extension`
- `JPC Admin.extension` (optional)

## Notes

- The `deploy-JPCtools-AI.ps1` script now includes retry logic for CLI detection and enhanced logging.
- Ensure `PathResolver.ps1` is present in the deployment stack for resolving paths dynamically.
- The LCARS Picard theme has been updated for documentation styling.
