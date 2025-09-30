# Deployment Script Test Instructions

## Prerequisites

1. Clean Windows VM (Windows 10 or 11)
2. Revit 2022 or later installed but never launched
3. Network access to shared drive with deployment files
4. No previous pyRevit installations
5. PowerShell execution options (choose one):

   ```powershell
   # Option 1: Configure policy permanently (requires admin)
   Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

   # Option 2: One-line execution (no admin required)
   PowerShell -NoProfile -ExecutionPolicy Bypass -Command "& {Set-ExecutionPolicy -ExecutionPolicy Bypass -Scope Process -Force; & '.\config-JPCVega.ps1'}"

   # Option 3: Override script (recommended)
   .\execpol-override.ps1

   # Option 4: From install directory
   cd .\install
   PowerShell -NoProfile -ExecutionPolicy Bypass -Command "& {Set-ExecutionPolicy -ExecutionPolicy Bypass -Scope Process -Force; & '.\config-JPCVega.ps1'}"
   ```

## Test Setup

1. Map network drive containing deployment files to `%SYSTEM%`.
2. Create a system restore point.
3. Verify PowerShell execution policy:

   ```powershell
   Get-ExecutionPolicy -List
   ```

4. Take a VM snapshot before beginning.

## Test Scenarios

### Basic Installation (Multiple Methods)

#### Method 1: One-Line Execution (Recommended for first-time setup)

1. Open PowerShell as a regular user.
2. Navigate to the deployment location and run:

   ```powershell
   PowerShell -NoProfile -ExecutionPolicy Bypass -Command "& {Set-ExecutionPolicy -ExecutionPolicy Bypass -Scope Process -Force; & '.\config-JPCVega.ps1'}"
   ```

#### Method 2: Using Override Script

1. Open PowerShell as a regular user.
2. Run:

   ```powershell
   .\execpol-override.ps1 -TargetScript "config-JPCVega.ps1"
   ```

#### Method 3: Direct Execution (Requires policy configuration)

1. Open PowerShell as a regular user (not admin).
2. Navigate to the deployment location:

   ```powershell
   cd "<DeploymentStack>\install"
   .\config-JPCVega.ps1
   ```

### Full Installation

1. Revert to the VM snapshot.
2. Run the script again.
3. Select "Yes" to install the Admin extension.
4. Launch Revit and verify:
   - All three tabs appear (`JPC Vega`, `JPC Config`, `JPC Admin`).
   - Tools in each tab are functional.

### Error Handling

1. Revert to the VM snapshot.
2. Disconnect the network drive.
3. Run the script and verify proper error messages.
4. Reconnect the drive and retry.

## Validation Checklist

Core Features:

- [x] Dependencies installed (.NET 4.8, CLI)
- [x] pyRevit core cloned successfully
- [x] Extensions extracted correctly
- [x] User prompt appears as expected
- [x] Tabs load properly in Revit
- [x] Configuration settings applied
- [x] Script execution succeeds with all three methods
- [x] Logging works correctly in `deploy.log`

Error Handling:

- [x] Network disconnection handled gracefully
- [x] Invalid paths generate proper errors
- [x] Retries work after fixing issues
- [x] Execution policy restrictions handled properly
- [x] Policy restored after execution

## Cleanup

1. Document any failures or unexpected behavior.
2. If tests are successful, commit the VM state as a "clean install" image.
3. If failed, revert to the initial snapshot and document issues.
