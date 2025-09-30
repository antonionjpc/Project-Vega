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

# Resolve target script path
# Priority:
# 1) If -TargetScript is an absolute path, use it as-is
# 2) If a file with that name exists next to this launcher (PSScriptRoot), use that
# 3) Otherwise, look under the deployment root resolved by PathResolver (for custom layouts)
if ([System.IO.Path]::IsPathRooted($TargetScript)) {
    $ScriptPath = $TargetScript
}
elseif (Test-Path (Join-Path $PSScriptRoot $TargetScript)) {
    $ScriptPath = Join-Path $PSScriptRoot $TargetScript
}
else {
    $ScriptPath = Join-Path $paths.Root $TargetScript
}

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
