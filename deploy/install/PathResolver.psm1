function Find-DeploymentStack {
    # Allow explicit override via environment variable
    $override = $env:JPC_DEPLOYMENT_ROOT
    if ($override -and (Test-Path $override)) {
        Write-Verbose "Using deployment stack override from env: $override"
        return (Resolve-Path -Path $override).Path
    }

    $scriptDir = $PSScriptRoot
    if (Test-Path (Join-Path $scriptDir "Dependencies")) {
        Write-Verbose "Found deployment stack in script directory: $scriptDir"
        return $scriptDir
    }

    # If running from an 'install' subfolder, check parent for Dependencies
    $parentDir = Split-Path -Parent $scriptDir
    if ($parentDir -and (Test-Path (Join-Path $parentDir 'Dependencies'))) {
        Write-Verbose "Found deployment stack in parent directory: $parentDir"
        return $parentDir
    }

    $commonPaths = @(
        "$env:SYSTEMDRIVE\Tinker\pyRevit\00_Test Deployments\00_Deployment Stack",
        "$env:USERPROFILE\Documents\pyRevit\00_Test Deployments\00_Deployment Stack"
    )

    foreach ($path in $commonPaths) {
        if (Test-Path (Join-Path $path "Dependencies")) {
            Write-Verbose "Found deployment stack in common location: $path"
            return $path
        }
    }

    throw "Deployment stack not found in script directory or common locations"
}

function Get-DeploymentPaths {
    $DeploymentStack = Find-DeploymentStack
    $depsRoot = Join-Path $DeploymentStack "Dependencies"

    # Helper: find first matching file under Dependencies (optionally in subfolders like 5.x/4.x)
    function Find-DepFile([string] $pattern, [switch] $Prefer5x) {
        if ($Prefer5x -and (Test-Path (Join-Path $depsRoot '5.x'))) {
            $f = Get-ChildItem -Path (Join-Path $depsRoot '5.x') -Filter $pattern -File -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($f) { return $f.FullName }
        }
        if (Test-Path (Join-Path $depsRoot '4.x')) {
            $f = Get-ChildItem -Path (Join-Path $depsRoot '4.x') -Filter $pattern -File -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($f) { return $f.FullName }
        }
        $f2 = Get-ChildItem -Path $depsRoot -Filter $pattern -File -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
        return $f2?.FullName
    }

    # Resolve dependency binaries
    $netfx = Find-DepFile -pattern 'NDP481-*.exe'
    $pyrevitCli = Find-DepFile -pattern 'pyRevit_CLI_*.exe' -Prefer5x

    # Resolve package zip (robust: scan root and artifacts, prefer versioned names)
    function Find-JpcVegaPackage([string] $root) {
        $candidates = @()
        try {
            $candidates += Get-ChildItem -LiteralPath $root -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -like 'JPCVega*.zip' }
        } catch {}
        $artifactsDir = Join-Path $root 'artifacts'
        if (Test-Path $artifactsDir) {
            try {
                $candidates += Get-ChildItem -LiteralPath $artifactsDir -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -like 'JPCVega*.zip' }
            } catch {}
        }
        if (-not $candidates -or $candidates.Count -eq 0) {
            $fallbacks = @()
            $fb1 = Get-Item -LiteralPath (Join-Path $root 'JPCVega.zip') -ErrorAction SilentlyContinue
            if ($fb1) { $fallbacks += $fb1 }
            if (Test-Path $artifactsDir) {
                $fb2 = Get-Item -LiteralPath (Join-Path $artifactsDir 'JPCVega.zip') -ErrorAction SilentlyContinue
                if ($fb2) { $fallbacks += $fb2 }
            }
            $candidates = $fallbacks
        }
        if ($candidates -and $candidates.Count -gt 0) {
            $sorted = $candidates | Sort-Object @{ Expression = {
                $bn = $_.BaseName
                if ($bn -match 'JPCVega-([0-9]+\.[0-9]+\.[0-9]+)') { [version]$matches[1] }
                else { [version]'0.0.0' }
            }; Descending = $true }
            return $sorted[0].FullName
        }
        return $null
    }

    $pkgFull = Find-JpcVegaPackage -root $DeploymentStack

    $paths = @{
        Root         = $DeploymentStack
        Dependencies = $depsRoot
        NetFxInstaller = $netfx
        PyRevitCLI     = $pyrevitCli
    JPCVega        = $pkgFull
        LogFile        = Join-Path $DeploymentStack 'deploy.log'
        ErrorLog       = Join-Path $DeploymentStack 'error.log'
    }

    # Debugging: Log resolved paths
    foreach ($key in $paths.Keys) { Write-Verbose ("{0}: {1}" -f $key, $paths[$key]) }

    # Validate required keys
    foreach ($key in @('Root','Dependencies')) {
        if (-not $paths[$key]) { throw "Path for '$key' is null. Ensure deployment stack is structured correctly." }
    }

    return $paths
}

Export-ModuleMember -Function Find-DeploymentStack, Get-DeploymentPaths
