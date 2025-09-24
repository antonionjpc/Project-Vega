function Find-DeploymentStack {
    $scriptDir = $PSScriptRoot
    if (Test-Path (Join-Path $scriptDir "Dependencies")) {
        Write-Verbose "Found deployment stack in script directory: $scriptDir"
        return $scriptDir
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

    $paths = @{
        Root = $DeploymentStack
        Dependencies = Join-Path $DeploymentStack "Dependencies"
        NetFxInstaller = Join-Path $DeploymentStack "Dependencies\NDP481-x86-x64-AllOS-ENU.exe"
        PyRevitCLI = Join-Path $DeploymentStack "Dependencies\pyRevit_CLI_4.8.16.24121_admin_signed.exe"
        JPCVega = Join-Path $DeploymentStack "JPCVega.zip" # Ensure correct path to JPCVega.zip
        LogFile = Join-Path $DeploymentStack "deploy.log"
        ErrorLog = Join-Path $DeploymentStack "error.log"
    }

    # Debugging: Log all paths
    foreach ($key in $paths.Keys) {
        Write-Verbose "$($key): $($paths[$key])" # Fixed syntax error
    }

    # Validate paths
    foreach ($key in $paths.Keys) {
        if (-not $paths[$key]) {
            throw "Path for '$key' is null. Ensure all paths are correctly set in Get-DeploymentPaths."
        }
    }

    return $paths
}

Export-ModuleMember -Function Find-DeploymentStack, Get-DeploymentPaths
