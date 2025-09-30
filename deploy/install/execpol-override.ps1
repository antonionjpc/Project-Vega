param(
    [string]$TargetScript = "config-JPCVega.ps1"
)

# Import path resolver module
$modulePath = Join-Path $PSScriptRoot 'PathResolver'
if (Test-Path (Join-Path $PSScriptRoot 'PathResolver.psd1')) {
    $modulePath = Join-Path $PSScriptRoot 'PathResolver.psd1'
}
elseif (Test-Path (Join-Path $PSScriptRoot 'PathResolver.psm1')) {
    $modulePath = Join-Path $PSScriptRoot 'PathResolver.psm1'
}
Import-Module $modulePath -Force -ErrorAction Stop
$paths = Get-DeploymentPaths

# Create one-liner command for easy copying
$oneLiner = "PowerShell -NoProfile -ExecutionPolicy Bypass -Command `"& {Set-ExecutionPolicy -ExecutionPolicy Bypass -Scope Process -Force; & '$PSCommandPath'}`""
Write-Host "`nTo temporarily bypass the execution policy for this session, use the following command with caution:`n$oneLiner`n"

# Check and update execution policy
$currentPolicy = Get-ExecutionPolicy
if ($currentPolicy -eq "Restricted") {
    Write-Warning "Current execution policy is Restricted. Use the command above to bypass."
    exit 1
}

Set-ExecutionPolicy -ExecutionPolicy Bypass -Scope Process -Force

# Use resolved paths
$ScriptPath = Join-Path $paths.Root $TargetScript
if (-not (Test-Path $ScriptPath)) {
    throw "Target script not found: $ScriptPath"
}

$LogPath = $paths.LogFile

"Starting deployment at $(Get-Date) with execution policy override" | Out-File $LogPath
"Original execution policy: $currentPolicy" | Add-Content $LogPath

try {
    & $ScriptPath 2>> $LogPath
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Deployment failed with error $LASTEXITCODE. See $LogPath for details."
        pause
        exit $LASTEXITCODE
    }
    Write-Host "Deployment completed successfully."
    Start-Sleep -Seconds 3
}
catch {
    Write-Error "Deployment failed: $_"
    Add-Content $LogPath $_.Exception.Message
    pause
    exit 1
}
finally {
    Set-ExecutionPolicy -ExecutionPolicy $currentPolicy -Scope Process -Force
    "Restored execution policy to: $currentPolicy" | Add-Content $LogPath
}
