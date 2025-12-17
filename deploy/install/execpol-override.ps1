param(
    [string]$TargetScript = "config-JPCVega.ps1",
    [string[]]$TargetArgs,
    [switch]$DryRun,
    [string]$DeploymentRoot
)

# Import path resolver module
$modulePath = Join-Path $PSScriptRoot 'PathResolver'
if (Test-Path (Join-Path $PSScriptRoot 'PathResolver.psd1')) {
    $modulePath = Join-Path $PSScriptRoot 'PathResolver.psd1'
}
elseif (Test-Path (Join-Path $PSScriptRoot 'PathResolver.psm1')) {
    $modulePath = Join-Path $PSScriptRoot 'PathResolver.psm1'
}
if ($DeploymentRoot) { $env:JPC_DEPLOYMENT_ROOT = $DeploymentRoot }
Import-Module $modulePath -Force -ErrorAction Stop
$paths = Get-DeploymentPaths

# Initialize logs early (durable & persistent)
$LogPath = $paths.LogFile
$ErrPath = $paths.ErrorLog
$LogsDir = Join-Path $paths.Root 'logs'
New-Item -ItemType Directory -Path $LogsDir -Force | Out-Null
$SessionLog = Join-Path $LogsDir ("deploy_{0}.log" -f (Get-Date -Format 'yyyyMMdd_HHmmss'))

$sessionHeader = "`n==== $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') :: launcher start ===="
Add-Content -Path $LogPath -Value $sessionHeader
Add-Content -Path $LogPath -Value ("PSScriptRoot={0} Root={1}" -f $PSScriptRoot, $paths.Root)

# Start transcript for a durable per-session log
try { Start-Transcript -Path $SessionLog -Append -IncludeInvocationHeader -ErrorAction SilentlyContinue } catch {}

# Create one-liner command for easy copying (use -File with quoted path)
$scriptForCopy = $PSCommandPath.Replace('"','`"')
$oneLiner = "pwsh -NoProfile -ExecutionPolicy Bypass -File `"$scriptForCopy`""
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
# 4) If deployment root is the parent (e.g. "deploy"), probe "<Root>\\install" as well
if ([System.IO.Path]::IsPathRooted($TargetScript)) {
    $ScriptPath = $TargetScript
}
elseif (Test-Path (Join-Path $PSScriptRoot $TargetScript)) {
    $ScriptPath = Join-Path $PSScriptRoot $TargetScript
}
else {
    $candidate1 = Join-Path $paths.Root $TargetScript
    $candidate2 = Join-Path (Join-Path $paths.Root 'install') $TargetScript
    Write-Verbose "Probing for target script: $candidate1"
    Write-Verbose "Probing for target script in install/: $candidate2"

    if (Test-Path $candidate1) {
        $ScriptPath = $candidate1
    }
    elseif (Test-Path $candidate2) {
        $ScriptPath = $candidate2
    }
    else {
        $ScriptPath = $candidate1 # fall back to first candidate for error msg
    }
}

if (-not (Test-Path $ScriptPath)) {
    $alsoChecked = Join-Path (Join-Path $paths.Root 'install') $TargetScript
    $msg = "Target script not found. Checked: `n - $ScriptPath`n - $alsoChecked`nPSScriptRoot=$PSScriptRoot Root=$($paths.Root)"
    $msg | Add-Content $LogPath
    throw $msg
}
"Resolved target: $ScriptPath" | Add-Content $LogPath
"Original execution policy: $currentPolicy" | Add-Content $LogPath

try {
    # Build named argument splat for reliable parsing
    $splat = @{}
    if ($DryRun) { $splat['DryRun'] = $true }
    if ($PSBoundParameters.ContainsKey('Verbose') -or $VerbosePreference -ne 'SilentlyContinue') {
        $splat['Verbose'] = $true
    }

    Write-Verbose ("Invoking target script: {0}" -f $ScriptPath)
    if ($splat.Keys.Count -gt 0) { Write-Verbose ("With switches: {0}" -f (($splat.Keys | ForEach-Object { '-' + $_ }) -join ' ')) }

    # Invoke target in current process and redirect all streams to log
    & $ScriptPath @splat *>> $LogPath 2>> $ErrPath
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
    try { Stop-Transcript | Out-Null } catch {}
}
