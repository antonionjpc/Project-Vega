# Project Vega - Advanced Revit Tools Suite

![Project Vega](https://img.shields.io/badge/Version-2.0.0-blue.svg) ![pyRevit](https://img.shields.io/badge/pyRevit-7.0.0-green.svg) ![Revit](https://img.shields.io/badge/Revit-2022%2B-red.svg)

Project Vega is a comprehensive suite of advanced Revit tools built on the pyRevit framework, designed to enhance productivity and streamline workflows for architectural and engineering professionals. The project includes powerful automation tools, custom UI themes, and robust deployment infrastructure.

## 🚀 Quick Start

### Prerequisites

- Windows 10/11
- Autodesk Revit 2022 or later
- .NET Framework 4.8+
- Network access for deployment (if using shared deployment)

### Download Options

**For Latest Release (Recommended):**

- Download the latest release ZIP from the [Releases page](https://github.com/anorsworthy/Project-Vega/releases)
- Release archives contain project files at the root level for easier deployment

**For Development Version:**

- Use Git: `git clone https://github.com/anorsworthy/Project-Vega.git`
- Or download ZIP from the main branch (**note: will contain a subfolder that needs to be extracted**)

### Installation

1. Navigate to the deployment directory: `Deploy-Vega-\<version\>.zip/deploy/install/`
2. Run the deployment script using one of these methods:

#### Method 1: One-Line Execution (Recommended)

```powershell
PowerShell -NoProfile -ExecutionPolicy Bypass -Command "& {Set-ExecutionPolicy -ExecutionPolicy Bypass -Scope Process -Force; & '.\config-JPCtools-AI.ps1'}"
```

#### Method 2: Override Script

```powershell
.\execpol-override.ps1
```

#### Method 3: Run from install directory

```powershell
cd ".\deploy\install"
PowerShell -NoProfile -ExecutionPolicy Bypass -Command "& {Set-ExecutionPolicy -ExecutionPolicy Bypass -Scope Process -Force; & '.\config-JPCVega.ps1'}"
```

## 📁 Directory Structure

### Root Level

```text
Project-Vega/
├── JPCVega/                    # Main project directory
├── Themes/                     # UI themes and styling
├── 00_Test Deployments/        # Deployment testing infrastructure
├── .vscode/                    # VS Code configuration
└── README.md                   # This file
```

### JPCVega Directory

```text
JPCVega/
├── pyRevit/                    # pyRevit core and extensions
│   ├── extensions/             # Vega extension suite
│   │   ├── JPC Vega.extension/      # Main tools collection
│   │   ├── JPC Admin.extension/     # Administrative tools
│   │   └── JPC Config.extension/    # Configuration utilities
│   ├── pyrevitlib/            # pyRevit library modules
│   └── site-packages/         # Python dependencies
├── docs/                       # Documentation and generators
│   ├── Generate-DirectoryDocs-Optimized.ps1  # Fast doc generator
│   ├── v10/                    # Legacy documentation scripts
│   └── *.md                    # Various documentation files
└── tests/                      # Deployment and testing files
    ├── deployment_test_instructions.md
    ├── deployment_script_reference.md
    └── deployment_test_log.md
```

### Deployment Infrastructure

```text
00_Test Deployments/
└── 00_Deployment Stack/
    ├── config-JPCVega.ps1          # Main deployment script
    ├── deploy-JPCVega.ps1          # Orchestration script
    ├── PathResolver.psd1/psm1       # Path resolution module
    ├── execpol-override.ps1         # Execution policy handler
    ├── Dependencies/                # Installation dependencies
    │   ├── NDP481-x86-x64-AllOS-ENU.exe     # .NET Framework
    │   └── pyRevit_CLI_4.8.16.24121_admin_signed.exe
    └── version.txt                  # Version tracking
```

### Themes Directory

```text
Themes/
├── LCARS-24/                   # LCARS theme
├── JPCVega-UserGuide.ai        # Design assets
├── *.css                       # Theme stylesheets
├── *.html                      # Theme demos
└── *.png                       # Theme assets
```

## 🔧 Tools and Extensions

### JPC Vega Extension (Main Tools)

- **Modify Panel**: Pattern creation, element modification tools
- **Keynotes Panel**: Keynote management and automation
- **Drawing Set Panel**: Schedule creation, drawing set utilities
- **Families Panel**: Family management and loading tools
- **UI Panel**: Interface customization and utilities

### JPC Config Extension

- **Settings**: Configuration management
- **Help Docs**: Extension tools documentation access
- **About**: Version and system information
- **Search**: Tool search functionality
- **Reload**: Extension reload utilities

### JPC Admin Extension (Optional)

- **Admin Panel**: Administrative tools and utilities
- **Family Fixes Panel**: Family repair and maintenance tools
- **Links**: External link management and utilities

## 📊 Demo Samples

Explore Omada-style dashboard demos under the tests folder:

- [tests/demos/model-health/samples-index.html](tests/demos/model-health/samples-index.html)

These HTML demos use the runtime stylesheet at [extensions/JPC Admin.extension/lib/ui/vega-outputstyles.css](extensions/JPC%20Admin.extension/lib/ui/vega-outputstyles.css) and are for preview/testing only. Runtime UI is provided by the modules in `extensions/JPC Admin.extension/lib/ui/`.

## 🚢 Deployment

### Deployment Logic

see [deployment instructions](deploy/readme/DEPLOYING.md) for full details.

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
3. pyRevit core is cloned (JPCVega-<version>)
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

also see [installation instructions](deploy/readme/INSTALLING.md) and [development and build instructions](deploy/readme/dev-build-instructions.md).

### Network Deployment

- Supports shared drive deployment via `%SYSTEM%` mapping
- Handles network disconnections gracefully
- Includes retry logic for network-dependent operations

## 🧪 Testing

### Test Infrastructure

Located in `JPCVega/tests/` and `00_Test Deployments/`:

### Testing Methods

1. **VM-Based Testing**: Clean Windows VM with snapshot capability
2. **Multiple Installation Methods**: Tests all deployment approaches
3. **Error Handling Validation**: Network disconnection and retry testing
4. **Clean Installation Testing**: Fresh Revit installation validation

### Test Scenarios

- **Basic Installation**: Single extension deployment
- **Full Installation**: All extensions with admin tools
- **Error Handling**: Network failures and recovery
- **Policy Validation**: PowerShell execution policy handling

### Validation Checklist

- [ ] Dependencies installed (.NET 4.8, CLI)
- [ ] pyRevit core cloned successfully
- [ ] Extensions extracted correctly
- [ ] User prompt functions properly
- [ ] Tabs load in Revit
- [ ] Configuration settings applied
- [ ] Logging works correctly
- [ ] Error handling functions
- [ ] Network issues handled gracefully

## 📚 Documentation Generation

### Optimized Documentation System

The project includes an optimized help docs generation system for the extension tools:

**Script**: `JPCVega-\<version\>/docs/Generate-DirectoryDocs-Optimized.ps1`

**Features**:

- **Performance**: 97% faster than legacy scripts (0.79s vs 30s)
- **YAML Parsing**: Automatic bundle.yaml processing
- **HTML Output**: Generates comprehensive HTML documentation
- **Configurable**: Command-line parameters for customization

**Usage**:

```powershell
.\Generate-DirectoryDocs-Optimized.ps1 -Debug -Verbose -SkipBrowser
```

**Parameters**:

- `-Debug`: Enable detailed debugging output
- `-Verbose`: Show progress messages
- `-ExtensionsPath`: Custom extensions directory
- `-OutputPath`: Custom output file location
- `-SkipBrowser`: Don't auto-open browser

## 🔄 Version Management

### Current Version: Vega 2.0.0

- **Vega Version**: 2.0.0 (from `deploy/install/version.txt` and JPC extension metadata)
- **pyRevit Core**: 7.0.0.26278+2233 (from `pyrevitlib/pyrevit/version`)
- **pyRevit CLI installer metadata**: 7.0.0.26278
- **Target Frameworks**: .NET Framework 4.8, .NET 8, and .NET 10 by Revit version; see the release notes for validated coverage.

### Release Branch

The `Vega-2.0` branch contains the current integrated release.

### Version Tracking

- `deploy/install/version.txt`: Vega semantic version; the obsolete `1.2.2.txt` marker is removed.
- `version` and `release/version`: pyRevit installer/core version.
- `pyrevitlib/pyrevit/version` and `dev/Directory.Build.props`: full pinned pyRevit build identifier.
- JPC `extension.json` files: Vega semantic version, including the About window.
- Release ZIP extraction root: `Vega-2.0/`.

## 🛠️ Development

### Development Environment Setup

1. Clone the repository
2. Install pyRevit CLI
3. Configure development environment:

    ```powershell
   pyrevit env create vega-dev --python 2.7
   pyrevit extend ui "JPC Vega" JPCVega/pyRevit/extensions/
   ```

### Extension Development

- Follow pyRevit extension structure
- Use `bundle.yaml` for configuration
- Implement proper error handling
- Follow existing code patterns

### Contributing Guidelines

1. **Fork** the repository
2. **Create** a feature branch
3. **Test** thoroughly using the test infrastructure
4. **Document** changes appropriately
5. **Submit** a pull request

### Code Standards

- Follow pyRevit coding conventions
- Use proper YAML formatting in bundle files
- Include comprehensive error handling
- Document all public functions

## 🔍 Troubleshooting

[Install pyRevit](https://www.notion.so/Install-pyRevit-98ca4359920a42c3af5c12a7c99a196d)

[Create Custom Patterns](https://www.notion.so/Create-Custom-Patterns-6b8db11b87ed49d98144b75407685152)

[Manage Keynotes](https://www.notion.so/Manage-Keynotes-6f083d6f66fe43d68dc5d5407c8e19da)

[Configure pyRevit](https://www.notion.so/Configure-pyRevit-461d8f564ba743d0ad7e843a7b3b2afe)

[Install Extensions](https://www.notion.so/Install-Extensions-0753ab78c0ce46149f962acc50892491)

**↓** More guides are available here

[HOW TO Guides](https://www.notion.so/HOW-TO-Guides-dc20e0e227b74d9bbc775699904152cb)

## Get Started Developing for pyRevit

[Create Your First Command](https://www.notion.so/Create-Your-First-Command-2509b43e28bd498fba937f5c1be7f485)

**↓** Read the pyRevit API reference to know everything about pyRevit available modules, functions, ...

[pyRevit API Reference](https://pyrevitlabs.github.io/pyRevit/reference/pyrevit/)

**↓** Read the docs to know everything about pyRevit scripts, extensions, ...

[Developer Docs](https://www.notion.so/Developer-Docs-2c88f3ecccde422d9504e20b6b9e04f8)


**↓** pyRevit has a powerful command line utility

[pyRevit CLI](https://www.notion.so/pyRevit-CLI-c50de95259114db795db5bd3f19f8e2a)

**↓** And when you are ready to deploy your tools to your team

[pyRevit For Teams](https://www.notion.so/pyRevit-For-Teams-ddc6c312d6f6488691eed2ec7704fd97)


### Common Issues

1. **PowerShell Execution Policy**: Use provided override scripts
2. **Network Connectivity**: Check `%SYSTEM%` drive mapping
3. **Dependencies**: Ensure .NET 4.8+ is installed
4. **Revit Version**: Verify Revit 2022+ compatibility

### Diagnostic Tools

- Check `deploy.log` for detailed installation logs
- Use deployment test scripts for validation
- Review error messages in PowerShell output
- Verify extensions appear in Revit tabs

### Support Resources

- **Documentation**: `JPCVega/docs/` directory
- **Test Scripts**: `JPCVega/tests/` directory
- **Deployment Logs**: Located in deployment directory
- **Configuration Help**: `Understanding YAML Configuration.md`

## 📄 License

Copyright © 2024 JPC Tools. All rights reserved.

This project is part of the JPC Tools suite for Autodesk Revit. Unauthorized distribution or modification is prohibited.

## 🤝 Acknowledgments

- Built on the [pyRevit](https://github.com/pyrevitlabs/pyRevit) framework
- LCARS theme inspired by Star Trek design language
- Community contributions and feedback

---

Made with ❤️ for the Revit community.

For more information, visit the documentation in `JPCVega/docs/` or run the help tools from the Vega Config tab in Revit.
