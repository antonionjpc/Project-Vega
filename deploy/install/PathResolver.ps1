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

    throw "Deployment stack not found. Set JPC_DEPLOYMENT_ROOT or run from within the deployment stack (folder containing 'Dependencies')."
}

function Get-DeploymentPaths {
    $DeploymentStack = Find-DeploymentStack

    $depsRoot = Join-Path $DeploymentStack "Dependencies"

    # Resolve dependency binaries dynamically
    $netfx = Get-ChildItem -Path $depsRoot -Filter 'NDP481-*.exe' -Recurse -File -ErrorAction SilentlyContinue | Select-Object -First 1
    $pyrevitCli5 = Get-ChildItem -Path (Join-Path $depsRoot '5.x') -Filter 'pyRevit_CLI_*.exe' -File -ErrorAction SilentlyContinue | Select-Object -First 1
    $pyrevitCli4 = Get-ChildItem -Path (Join-Path $depsRoot '4.x') -Filter 'pyRevit_CLI_*.exe' -File -ErrorAction SilentlyContinue | Select-Object -First 1
    $pyrevitCli = $pyrevitCli5?.FullName
    if (-not $pyrevitCli) { $pyrevitCli = $pyrevitCli4?.FullName }

    # Resolve package zip (scan root and artifacts)
    $pkg = Get-ChildItem -LiteralPath $DeploymentStack -Filter 'JPCVega*.zip' -File -ErrorAction SilentlyContinue | Sort-Object Name -Descending | Select-Object -First 1
    if (-not $pkg) {
        $artifacts = Join-Path $DeploymentStack 'artifacts'
        if (Test-Path $artifacts) {
            $pkg = Get-ChildItem -LiteralPath $artifacts -Filter 'JPCVega*.zip' -File -ErrorAction SilentlyContinue | Sort-Object Name -Descending | Select-Object -First 1
        }
    }

    return @{
        Root = $DeploymentStack
        Dependencies = $depsRoot
        NetFxInstaller = $netfx?.FullName
        PyRevitCLI = $pyrevitCli
        JPCVega = $pkg?.FullName
        LogFile = Join-Path $DeploymentStack 'deploy.log'
        ErrorLog = Join-Path $DeploymentStack 'error.log'
    }
}
