# Revised 9/29/2025
[CmdletBinding(SupportsShouldProcess=$true)]
param(
    [switch]$DryRun
)

# Import PathResolver module from sibling files
$modulePath = Join-Path $PSScriptRoot 'PathResolver'
if (Test-Path (Join-Path $PSScriptRoot 'PathResolver.psd1')) {
    $modulePath = Join-Path $PSScriptRoot 'PathResolver.psd1'
}
elseif (Test-Path (Join-Path $PSScriptRoot 'PathResolver.psm1')) {
    $modulePath = Join-Path $PSScriptRoot 'PathResolver.psm1'
}
Import-Module $modulePath -Force -ErrorAction Stop

# Resolve deployment paths
$paths = Get-DeploymentPaths

# Version management
$ScriptPath = $paths.Root
# Prefer version.txt in install root; fallback to any *.txt containing a version-like string
$VersionFile = @(
    (Join-Path $ScriptPath 'version.txt'),
    (Join-Path $PSScriptRoot 'version.txt')
) | Where-Object { Test-Path $_ } | Select-Object -First 1

if (-not $VersionFile) {
    $candidate = Get-ChildItem -Path $ScriptPath -Filter '*.txt' -File -ErrorAction SilentlyContinue | Where-Object { (Get-Content $_ -TotalCount 1) -match '^[0-9]+\.[0-9]+\.[0-9]+' } | Select-Object -First 1
    if ($candidate) { $VersionFile = $candidate.FullName }
}

if (-not $VersionFile) {
    throw "Version file not found in '$ScriptPath'"
}

$PackageVersion = (Get-Content -Path $VersionFile -ErrorAction Stop | Select-Object -First 1).Trim()

# Deployment paths
$PyRevitRoot = Join-Path $env:SYSTEMDRIVE "pyRevit"
$CloneName = "Vega-${PackageVersion}"
$PyRevitCoreDest = Join-Path $PyRevitRoot $CloneName
$VersionRoot = Join-Path (Split-Path $paths.Root -Parent) "JPCVega\$CloneName"

# Extension paths
$ExtensionsRoot = Join-Path $PyRevitCoreDest "extensions"
$JPCVegaExtensionPath = Join-Path $ExtensionsRoot "JPC Vega"
$JPCAdminExtensionPath = Join-Path $ExtensionsRoot "JPC Admin"
$JPCConfigExtensionPath = Join-Path $ExtensionsRoot "JPC Config"

# Installation files
$NetFxInstallerPath = $paths.NetFxInstaller
$PyRevitCLIInstallerPath = $paths.PyRevitCLI
$JPCVegaPackage = $paths.JPCVega
$ConfigScriptPath = Join-Path $paths.Root 'config-JPCVega.ps1'

# Remove redundant Find-DeploymentStack function since it's now in PathResolver.ps1
# Update deployment variables with resolved paths
$DeploymentStack = $paths.Root
$DependenciesPath = $paths.Dependencies
$NetFxInstallerPath = $paths.NetFxInstaller
$PyRevitCLIInstallerPath = $paths.PyRevitCLI
$PyRevitCLIInstallPath = "C:\Program Files\pyRevit CLI"

# Set version-specific paths
$VersionFile = Join-Path $VersionRoot "version.txt"

# Create per-version state only when not DryRun
if (-not $DryRun) {
    # Create version directory if it doesn't exist
    if (-not (Test-Path $VersionRoot)) {
        New-Item -ItemType Directory -Path $VersionRoot -Force | Out-Null
    }
    # Initialize version file if it doesn't exist
    if (-not (Test-Path $VersionFile)) {
        $PackageVersion | Set-Content $VersionFile
    }
}
else {
    Write-Verbose "DryRun: would ensure folder '$VersionRoot' and write version to '$VersionFile'"
}

# Simplify path assignments using paths from PathResolver
$JPCVegaExtensionName = "JPC Vega"
$JPCAdminExtensionName = "JPC Admin"
$JPCConfigExtensionName = "JPC Config"

#endregion

#region Helper Functions

# Confirms target path exists and is empty. removes existing if found
function Confirm-Path ([string] $targetpath) {
    Write-Output "Confirming $($targetpath)"
    try {
        if (Test-Path $targetpath) {
            Remove-Item -Path $targetpath -Recurse -Force -ErrorAction Stop
        }
        New-Item -ItemType Directory -Force -Path $targetpath -ErrorAction Stop | Out-Null
    }
    catch {
        Write-Error "Failed to confirm path '$targetpath': $($_.Exception.Message)"
        throw
    }
}

# Test whether a command exists in the environment
function Test-CommandExists {
    param ($command)
    $oldPreference = $ErrorActionPreference
    $ErrorActionPreference = 'stop'
    try {
        if(Get-Command $command){
            return $true
        }
    }
    catch {
        return $false
    }
    finally {
        $ErrorActionPreference=$oldPreference
    }
}

function Get-UserConfirmation {
    param (
        [string]$message,
        [string]$title = "Confirmation Required"
    )
    Add-Type -AssemblyName System.Windows.Forms
    $result = [System.Windows.Forms.MessageBox]::Show(
        $message,
        $title,
        [System.Windows.Forms.MessageBoxButtons]::YesNo,
        [System.Windows.Forms.MessageBoxIcon]::Question
    )
    return $result -eq [System.Windows.Forms.DialogResult]::Yes
}

# Add system path resolution (back-compat for any legacy %SYSTEM% tokens)
$SystemPath = if ($env:SYSTEMDRIVE) { $env:SYSTEMDRIVE } else { 'C:' }
if ($NetFxInstallerPath) { $NetFxInstallerPath = $NetFxInstallerPath -replace '%SYSTEM%', [regex]::Escape($SystemPath) }
if ($PyRevitCLIInstallerPath) { $PyRevitCLIInstallerPath = $PyRevitCLIInstallerPath -replace '%SYSTEM%', [regex]::Escape($SystemPath) }
if (-not $JPCVegaPackage) {
    throw "JPCVegaPackage is null. Ensure the zip exists in the deployment stack (e.g., '$($paths.Root)\JPCVega*.zip')"
}
if ($JPCVegaPackage -match '%SYSTEM%') { $JPCVegaPackage = $JPCVegaPackage -replace '%SYSTEM%', [regex]::Escape($SystemPath) }

# Add new validation function
function Test-RequiredPaths {
    Write-Output "Validating required file paths..."
    Write-Output "Using deployment stack at: $($paths.Root)"
    
    $requiredPaths = @(
        @{ Name = ".NET Framework"; Path = $paths.NetFxInstaller; Required = $true }
        @{ Name = "pyRevit CLI"; Path = $paths.PyRevitCLI; Required = $true }
        @{ Name = "JPC Vega Package"; Path = $JPCVegaPackage; Required = $true } # Updated name and variable
    )
    
    $allValid = $true
    foreach ($item in $requiredPaths) {
        if (-not (Test-Path $item.Path)) {
            $message = @"
Required file not found: $($item.Name)
Path: '$($item.Path)'
Deployment Stack: $($paths.Root)
Please ensure file exists in the Dependencies folder.
"@
            Write-Error $message
            $allValid = $false
        }
    }
    
    return $allValid
}

# Define the Get-PackageVersion function
function Get-PackageVersion {
    param([string]$PackagePath)
    # Example logic to extract version from a file or metadata
    if (-not (Test-Path $PackagePath)) {
        throw "Package not found at path: $PackagePath"
    }
    # Return a dummy version for now (replace with actual logic if needed)
    return "version xxx... traceback: config-JPCVega.ps1"
}

#endregion

#region Setup Functions

# Install dependencies (.NET and CLI)
function Install-Dependencies {
    Write-Output "Installing Dependencies..."
    try {
        Write-Verbose "Validating required paths for dependencies..."
        if (-not (Test-RequiredPaths)) {
            throw "Required installation files are missing. Please verify network path %SYSTEM% is accessible."
        }
        if ($DryRun -or $PSCmdlet.ShouldProcess("Dependencies", "Install .NET and pyRevit CLI")) {
        
        # Install .NET 4.8
        Write-Verbose "Starting .NET Framework 4.8 installation..."
        $netfxProcess = Start-Process -FilePath $NetFxInstallerPath -ArgumentList "/q /norestart" -Wait -PassThru -Verb RunAs
        if ($netfxProcess.ExitCode -ne 0) {
            throw ".NET Framework installation failed with exit code: $($netfxProcess.ExitCode)"
        }
        Write-Verbose ".NET Framework 4.8 installed successfully."

        # Install pyRevit CLI
        Write-Verbose "Starting pyRevit CLI installation..."
        $cliProcess = Start-Process -FilePath $PyRevitCLIInstallerPath -ArgumentList "/exenoui /qn" -Wait -PassThru -Verb RunAs
        if ($cliProcess.ExitCode -ne 0) {
            throw "pyRevit CLI installation failed with exit code: $($cliProcess.ExitCode)"
        }
        Write-Verbose "pyRevit CLI installed successfully."

        # Verify CLI installation path
        Write-Verbose "Verifying pyRevit CLI installation path..."
        if (-not (Test-Path $PyRevitCLIInstallPath)) {
            throw "pyRevit CLI installation path not found at: $PyRevitCLIInstallPath"
        }
        Write-Verbose "pyRevit CLI installation path verified."

        # Add to PATH
        Write-Verbose "Updating system PATH with pyRevit CLI installation path..."
        $currentPath = [Environment]::GetEnvironmentVariable("Path", "Machine")
        if (-not $currentPath.Contains($PyRevitCLIInstallPath)) {
            $newPath = "$PyRevitCLIInstallPath;$currentPath"
            [Environment]::SetEnvironmentVariable("Path", $newPath, "Machine")
            Write-Verbose "System PATH updated. New PATH: $newPath"
        } else {
            Write-Verbose "pyRevit CLI installation path already exists in PATH."
        }

        # Verify CLI is accessible
        Write-Verbose "Verifying pyRevit CLI accessibility..."
        if (-not (Get-Command "pyrevit.exe" -ErrorAction SilentlyContinue)) {
            throw "pyRevit CLI installation completed but command is not accessible. Try restarting PowerShell."
        }
        Write-Verbose "pyRevit CLI is accessible."
        } else {
            Write-Verbose "DryRun or ShouldProcess prevented Install-Dependencies from making changes."
        }
    }
    catch {
        Write-Error "Failed to install dependencies: $($_.Exception.Message)"
        Write-Error "Stack Trace: $($_.ScriptStackTrace)"
        throw
    }
}

# Clone pyRevit core
function Clone-PyRevit {
    Write-Output "Cloning pyRevit Core..."
    try {
        Write-Verbose "Confirming destination path for pyRevit core clone..."
        if ($DryRun -or $PSCmdlet.ShouldProcess($PyRevitCoreDest, "Clone pyRevit core")) {
            Confirm-Path $PyRevitCoreDest
            Write-Verbose "Closing all running Revit instances..."
            if (Test-CommandExists "pyrevit") {
                pyrevit revits killall
                Write-Verbose "Forgetting existing pyRevit clone named $CloneName..."
                pyrevit clones forget $CloneName > $null
                Write-Verbose "Cloning pyRevit core to destination: $PyRevitCoreDest..."
                pyrevit clone $CloneName --dest=$PyRevitCoreDest --debug
            }
            else {
                Write-Warning "pyRevit CLI not found. Skipping clone."
            }
        } else {
            Write-Verbose "DryRun or ShouldProcess prevented Clone-PyRevit from making changes."
        }
    }
    catch {
        Write-Error "Failed to clone pyRevit core: $($_.Exception.Message)"
        throw
    }
}

# Install extensions
function Install-Extensions {
    Write-Output "Installing Extensions..."
    try {
        if ($DryRun -or $PSCmdlet.ShouldProcess($PyRevitRoot, "Install and attach extensions")) {
            Write-Verbose "Extracting extensions from package: $JPCVegaPackage..."
            Expand-Archive -Path $JPCVegaPackage -DestinationPath $PyRevitRoot -Force
            Write-Verbose "Extensions extracted successfully."

            # Attach extensions to pyRevit
            Write-Verbose "Attaching extensions to pyRevit..."
            if (Test-CommandExists "pyrevit") {
                Write-Verbose "Attaching JPC Vega and Vega Config extensions..."
                pyrevit extend ui "JPC Vega" (Join-Path $PyRevitRoot "Extensions\JPC Vega.extension")
                pyrevit extend ui "JPC Config" (Join-Path $PyRevitRoot "Extensions\JPC Config.extension")
                
                # Prompt for Admin extension installation
                if (Get-UserConfirmation "Do you want to install the JPC Admin extension? This includes additional administrative tools - confirm training standards are fulfilled") {
                    Write-Verbose "Attaching JPC Admin extension..."
                    pyrevit extend ui "JPC Admin" (Join-Path $PyRevitRoot "Extensions\JPC Admin.extension")
                } else {
                    Write-Verbose "Skipping JPC Admin extension installation."
                }
            }
            else {
                Write-Warning "pyRevit CLI not found. Skipping extension attachment."
            }
        } else {
            Write-Verbose "DryRun or ShouldProcess prevented Install-Extensions from making changes."
        }
    }
    catch {
        Write-Error "Failed to install extensions: $($_.Exception.Message)"
        throw
    }
}

# Configure pyRevit
function Configure-PyRevit {
    Write-Output "Configuring pyRevit..."
    try {
        if (Test-CommandExists "pyrevit") {
            if (-not ($DryRun -or $PSCmdlet.ShouldProcess("pyRevit", "Apply configuration"))) {
                Write-Verbose "DryRun or ShouldProcess prevented Configure-PyRevit from making changes."
                return
            }
            Write-Verbose "Applying pyRevit configurations..."
            pyrevit configs logs verbose
            pyrevit configs checkupdates disable
            pyrevit configs autoupdate disable
            pyrevit configs rocketmode enable
            pyrevit configs filelogging disable
            pyrevit configs loadbeta disable
            pyrevit configs usagelogging disable
            pyrevit configs seed
            Write-Verbose "pyRevit configurations applied successfully."
        }
        else {
            Write-Warning "pyRevit CLI not found. Skipping configuration."
        }
    }
    catch {
        Write-Error "Failed to configure pyRevit: $($_.Exception.Message)"
        throw
    }
}

# Attach pyRevit to Revit
function Attach-PyRevit {
    Write-Output "Attaching pyRevit to Installed Revits..."
    try {
        if (Test-CommandExists "pyrevit") {
            if (-not ($DryRun -or $PSCmdlet.ShouldProcess($CloneName, "Attach to installed Revit versions"))) {
                Write-Verbose "DryRun or ShouldProcess prevented Attach-PyRevit from making changes."
                return
            }
            Write-Verbose "Attaching pyRevit clone $CloneName to all installed Revit versions..."
            pyrevit attach $CloneName default --installed --allusers --debug
            Write-Verbose "pyRevit attached successfully."
        }
        else {
            Write-Warning "pyRevit CLI not found. Skipping attach."
        }
    }
    catch {
        Write-Error "Failed to attach pyRevit: $($_.Exception.Message)"
        throw
    }
}

#endregion
