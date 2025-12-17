Making the install self-contained is mostly about treating deploy/ as the “deployment stack” that can ship and run on any machine without the rest of the repo. Here’s a clean, durable layout that coordinates paths, scripts, and the zip package.

## Goals

- One folder to copy to target machines (self-contained).
- No assumptions about the repo root existing on the target.
- Clear separation: source vs. distributable artifacts.

## In-repo layout (authoring/staging)

- Project-Vega/
  - deploy/  ← treat this as the Deployment Stack
    - dependencies/
      - 5.x/
        - pyRevit_CLI_5.x.exe
        - NDP481-x86-x64-AllOS-ENU.exe (optional duplicate)
      - 4.x/
        - pyRevit_CLI_4.x.exe
        - NDP481-x86-x64-AllOS-ENU.exe
    - install/
      - PathResolver.psd1 / PathResolver.psm1
      - deploy-JPCVega.ps1
      - config-JPCVega.ps1
      - execpol-override.ps1
        - Powershell.bat (optional)
      - version.txt            ← 1.2.2
    - artifacts/               ← build output, usually gitignored
      - JPCVega-1.2.2.zip      ← built from repo content
    - readme/
      - INSTALLING.md
    - rvtconfig/               ← optional .ini, settings, etc.
  - extensions/                ← source
  - site-packages/             ← source data if needed
  - docs/, dev/, etc.

Notes

- Keep the built zip in deploy/artifacts during dev and CI. The installer now falls back to deploy/artifacts/ if the zip isn’t at the stack root. For a final drop, you can still copy the zip up one level (deploy/) so it’s next to Dependencies and install/.

## Distribution (what you ship/copy to targets)

- Deploy-Vega-1.2.2/
  - Dependencies/
    - 5.x/ … (preferred CLI)
    - 4.x/ … (fallback CLI)
  - JPCVega-1.2.2.zip          ← required at the stack root
  - install/
    - PathResolver.psd1 / PathResolver.psm1
    - deploy-JPCVega.ps1
    - config-JPCVega.ps1
    - execpol-override.ps1
    - Powershell.bat
      (optional)
    - version.txt              ← same version (1.2.2)
  - deploy.log, error.log      ← created at runtime

This is exactly what your PathResolver is designed for now (see [Installation Instructions](./INSTALLING.md)):

- It resolves the stack root as the parent of install/ (self-contained).
- Prefers Dependencies/5.x/pyRevit_CLI_*.exe, falls back to 4.x.
- Accepts JPCVega.zip or JPCVega-*.zip at the stack root, and will also search deploy/artifacts/ as a fallback.
- Reads version.txt from the install/ parent.

## What should be inside JPCVega-1.2.2.zip

- Extensions/JPC Vega.extension/…
- Extensions/JPC Config.extension/…
- Extensions/JPC Admin.extension/… (optional, your scripts already prompt)
- site-packages/ (if your tools need bundled libs)
- Nothing from deploy/ goes into the zip.
- No editor/OS clutter, no source-only folders.

This matches your install script behavior:

- Expand-Archive extracts into C:\pyRevit (or your chosen root).
- pyrevit extend ui points to Extensions/\<name\>.extension in that extracted tree.

## Why this works well

- Self-contained: Only the 'deploy' folder is needed on the target machine.
- Stable paths: The installer finds everything relative to install/ parent.
- Versioning: version.txt governs the clone name; the zip version can match.
- CLI version agility: Dependencies/5.x preferred, 4.x fallback, no hardcoding.

## Practical workflow

- Dev/CI builds:
  - Build JPCVega-1.2.2.zip into deploy/artifacts/.
  - Copy the zip to deploy/ for the distribution bundle.
  - Release archive .zip the whole deploy/ folder as Deploy-Vega-1.2.2.zip for one-file distribution.
- On target:
  - Unzip/copy Deploy-Vega-1.2.2/ anywhere.
  - Run execpol-override.ps1 (or Powershell.bat), which invokes config-JPCVega.ps1.
  - Logs write into the stack *.root/logs/ for easy troubleshooting.

PathResolver includes a fallback search under deploy/artifacts/ for the package during dev/CI, while still supporting a root-level zip for final distribution.

## Single file distribution (**preferred**)

- Zip the entire deploy/ folder (e.g., Deploy-Vega-1.2.2.zip). That outer archive should contain JPCVega-\<version\>.zip as a file at deploy/ root, not nested contents of deploy/ inside JPCVega-\<version\>.zip.
- This makes it easy to copy/deploy a single zip file.
  - Deploy-Vega-\<version\>.zip
      ->Vega-1.2.2[release]/
        |-->*./root directories and files
        |-->deploy/
          |-->artifacts/
            |-->**JPCVega-1.2.2.zip** (duplicate for dev/CI)
          |-->dependencies/
          |-->install/
          |-->logs/
          |-->readme/
          |-->rvtconfig/
          |-->**JPCVega-1.2.2.zip** (required at stack root)

```mermaid
flowchart LR
  A[Repo source] --> B[Build JPCVega-<ver>.zip]
  B --> C[Place in deploy/artifacts/]
  C --> D[Copy to deploy/ for distribution]
  D --> E[Zip entire deploy/ -> Deploy-Vega-<ver>.zip]
```

### On-target installation flow

```mermaid
flowchart TD
  Z[Deploy-Vega-<ver>.zip] -->|Unzip| S[Deploy Stack Folder]
  S --> I[install/]
  S --> DEPS[Dependencies/]
  S --> PKG[JPCVega-<ver>.zip]
  I --> R{Run Powershell.bat or execpol-override.ps1}
  R --> PR[PathResolver locates stack]
  PR --> C{Check CLI & .NET}
  C -->|Install if missing| CLI[pyRevit CLI]
  C -->|Install if missing| FX[.NET 4.8]
  PR --> X[Extract JPCVega to clone]
  X --> U[Extend UI to extensions]
  U --> L[Log to deploy.log]
```
