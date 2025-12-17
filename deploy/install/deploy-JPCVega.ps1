[CmdletBinding()]
param()

# Ensure $PSScriptRoot is set correctly
if (-not $PSScriptRoot) {
    $PSScriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Definition
}

# Check if the script is running in a restarted session
if (-not $env:RESTARTED) {
    # Restart PowerShell with the current script
    Write-Host "Restarting PowerShell to apply PATH changes..."
    $env:RESTARTED = "true"
    Start-Process -FilePath "powershell.exe" -ArgumentList "-NoProfile -ExecutionPolicy Bypass -Command `"$env:RESTARTED='true'; & '$($MyInvocation.MyCommand.Definition)'`"" -Wait
    exit
}

# Import PathResolver module (preferred over dot-sourcing .ps1)
$modulePath = Join-Path $PSScriptRoot 'PathResolver'
if (Test-Path (Join-Path $PSScriptRoot 'PathResolver.psd1')) {
    $modulePath = Join-Path $PSScriptRoot 'PathResolver.psd1'
}
elseif (Test-Path (Join-Path $PSScriptRoot 'PathResolver.psm1')) {
    $modulePath = Join-Path $PSScriptRoot 'PathResolver.psm1'
}
Import-Module $modulePath -Force -ErrorAction Stop
$paths = Get-DeploymentPaths

# Resolve configuration script path
# Priority order:
# 1) Next to this deploy script (recommended layout)
# 2) Under the deployment stack root (legacy/custom layout)
if (Test-Path (Join-Path $PSScriptRoot 'config-JPCVega.ps1')) {
    $ConfigScriptPath = Join-Path $PSScriptRoot 'config-JPCVega.ps1'
}
else {
    $ConfigScriptPath = Join-Path $paths.Root 'config-JPCVega.ps1'
}

# Add logging function
function Write-Log {
    param([string]$Message)
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    if ($paths.LogFile) {
        "$timestamp - $Message" | Tee-Object -FilePath $paths.LogFile -Append
    } else {
        Write-Host "$timestamp - $Message"
    }
}

try {
    if (-not (Test-Path $ConfigScriptPath)) {
        throw "Configuration script not found at '$ConfigScriptPath'"
    }
    
    Write-Log "Loading configuration from: $ConfigScriptPath"
    . $ConfigScriptPath
    
    Write-Log "Starting pyRevit CLI and JPCVega package deployment..."
    
    # Verify dependencies
    $requiredFiles = @(
        @{ Path = $paths.NetFxInstaller; Name = ".NET Framework Installer" }
        @{ Path = $paths.PyRevitCLI; Name = "pyRevit CLI Installer" }
        @{ Path = $paths.JPCVega; Name = "JPC Vega Package" } # Ensure correct path to JPCVega.zip
    # From 'config-JPCVega.ps1': "JPC Vega Package"; Path = $JPCVegaPackage
    )
    
    foreach ($file in $requiredFiles) {
        if (-not $file.Path) {
            throw "Path for $($file.Name) is null. Ensure all required paths are correctly set."
        }
        if (-not (Test-Path $file.Path)) {
            throw "$($file.Name) not found at: $($file.Path)"
        }
    }
    
    Install-Dependencies
    
    # Add retry logic for CLI check
    $maxRetries = 3
    $retryCount = 0
    $cliFound = $false
    
    while ($retryCount -lt $maxRetries -and -not $cliFound) {
        if (Test-CommandExists "pyrevit") {
            $cliFound = $true
            Write-Log "pyRevit CLI found, proceeding with deployment"
            break
        }
        $retryCount++
        Write-Log "Attempt $retryCount of $maxRetries - Waiting for pyRevit CLI..."
        Start-Sleep -Seconds 5
    }
    
    if (-not $cliFound) {
        throw "pyRevit CLI not found after $maxRetries attempts"
    }
    
    Clone-PyRevit
    Install-Extensions
    Configure-PyRevit
    Attach-PyRevit
    Write-Log "Deployment completed successfully"
}
catch {
    Write-Log "ERROR: $($_.Exception.Message)"
    throw
}
