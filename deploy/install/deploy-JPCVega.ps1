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

# Import path resolver and configuration
$PathResolverScript = Join-Path $PSScriptRoot "PathResolver.ps1"
if (-not (Test-Path $PathResolverScript)) {
    # Fallback to a custom path if PathResolver.ps1 is not in the same directory
    $CustomPath = "C:\%USERNAME%\downloads\Vega\deploy\install\PathResolver.ps1"
    if (Test-Path $CustomPath) {
        $PathResolverScript = $CustomPath
    } else {
        Write-Error "PathResolver.ps1 not found at '$PathResolverScript' or '$CustomPath'. Ensure the file exists."
        exit 1
    }
}

Write-Host "Using PathResolver.ps1 from: $PathResolverScript"
. $PathResolverScript
$paths = Get-DeploymentPaths

# Import configuration script
$ConfigScriptPath = Join-Path $paths.Root "config-JPCVega.ps1"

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
