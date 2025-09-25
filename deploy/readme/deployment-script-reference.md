# Deployment Script Reference

## Script Hierarchy

1. Entry Points:
   - `Powershell.bat` (one line execution)
   - `execpol-override.ps1` (execution policy bypass)
   - ~~- `execpol-override.bat` (execution policy bypass)~~
   - `deploy-JPCVega.ps1` (orchestration)
   - `Powershell.bat` ???

3. Core Scripts:
   - `config-JPCVega.ps1` (main configuration)
   - `PathResolver.ps1` (path resolution logic)

## File Locations

All deployment scripts should be located in:

```
<deployment_root>\install\

Where <deployment_root> is the directory containing the deployment files
```

## Dependencies

Located in `.\dependencies\`:

- `NDP481-x86-x64-AllOS-ENU.exe` (.NET Framework)
- `pyRevit_CLI_5.2.0.25181_admin_signed.exe` (pyRevit CLI)

## Extensions

Located in `.\JPCVega\Extensions\`:

- `JPC Vega.extension`
- `JPC Config.extension`
- `JPC Admin.extension` (optional)

## Notes

- The `deploy-JPCVega.ps1` script now includes retry logic for CLI detection and enhanced logging.
- Ensure `PathResolver.ps1` is present in the deployment stack for resolving paths dynamically.
