## 🚢 Deployment

### Deployment Logic

also see [Installation Instructions](deploy/readme/INSTALLING.md) for full details.

The deployment system uses a modular PowerShell architecture:

1. **PathResolver Module**: Dynamically resolves deployment paths
2. **Version Management**: Tracks versions using `1.2.2.txt` and `version.txt`
3. **Dependency Installation**: Automated .NET and pyRevit CLI setup
4. **Extension Management**: Handles extension extraction and configuration
5. **Error Handling**: Comprehensive error handling and retry logic

### Deployment Flow

```text
1. PathResolver validates and sets paths
2. Dependencies are checked and installed
3. pyRevit core is cloned (beta{version}JPCVega)
4. Extensions are extracted and configured
5. User prompt for admin extension installation
6. Revit configuration is applied
7. Installation is validated and logged
```

### Preferred Distribution: Single File

- Build inner package `JPCVega-<version>.zip` (contains Extensions/, docs/, site-packages/).
- Stage it under `deploy/` (CI may build to `deploy/artifacts/`; installer falls back there if needed).
- Zip the entire `deploy/` folder as `Deploy-Vega-<version>.zip` for one-file handoff.

```mermaid
flowchart LR
    Repo --> Build[Build JPCVega-<ver>.zip]
    Build --> Stage[Stage in deploy/]
    Stage --> OuterZip[Zip entire deploy/ -> Deploy-Vega-<ver>.zip]
    OuterZip --> Release[Publish Release / Share]
```

For install details, also see [development and build instructions](deploy/readme/dev-build-instructions.md).

### Network Deployment

- Supports shared drive deployment via `%SYSTEM%` mapping
- Handles network disconnections gracefully
- Includes retry logic for network-dependent operations
