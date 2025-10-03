# JPCVega Install Scripts: Expected Layout and Resolution Rules

These scripts look for a "deployment stack" folder that contains:

- `Dependencies/` with either `5.x/` or `4.x/` subfolders (or both)
  - .NET 4.8 installer: `NDP481-x86-x64-AllOS-ENU.exe`
  - pyRevit CLI installer: `pyRevit_CLI_*.exe` (prefers 5.x)
- `JPCVega.zip` (or `JPCVega-*.zip`) at the root
- `version.txt` at the root containing a semantic version (e.g., `1.2.2`)

## Resolution rules

- The scripts first check their own directory. If they are inside an `install/` folder, they also check the parent directory for `Dependencies/`.
- If not found, they rely on the environment variable `JPC_DEPLOYMENT_ROOT` (when set) to locate the Deployment Stack. Set this to the folder that contains `Dependencies/` and the `JPCVega*.zip` package.
- If neither location is found, the scripts will error with guidance to set `JPC_DEPLOYMENT_ROOT` or run from within the Deployment Stack.
- For CLI installers, the scripts prefer `Dependencies/5.x/pyRevit_CLI_*.exe`, then fall back to `4.x/`.
- The package zip can be named `JPCVega.zip` or `JPCVega-*.zip`.
- During development/CI, the installer will also look under `<deployment_root>\\artifacts\\` for `JPCVega*.zip` as a fallback.

## Notes

- All path resolution is centralized in the `PathResolver` module; avoid hardcoding paths in other scripts.
- To change resolution behavior, update `deploy/install/PathResolver.psm1` only.
- See also: [deployment-script-reference.md](./deployment-script-reference.md) and [dev-build-instructions.md](./dev-build-instructions.md).
