# Script to create a local copy of icons for better web display

param(
    [string]$ExtensionsPath = $(Join-Path $PSScriptRoot "..\pyRevit\extensions"),
    [string]$IconsOutputPath = $(Join-Path $PSScriptRoot "icons")
)

# Create icons directory if it doesn't exist
if (-not (Test-Path $IconsOutputPath)) {
    New-Item -Path $IconsOutputPath -ItemType Directory -Force
    Write-Host "Created icons directory: $IconsOutputPath"
}

# Function to copy an icon and return the new path
function Copy-IconToWeb {
    param(
        [string]$SourcePath,
        [string]$ComponentType,
        [string]$ComponentName
    )
    
    if (-not (Test-Path $SourcePath)) {
        return $null
    }
    
    # Create a consistent naming pattern for the icon
    $safeComponentName = $ComponentName -replace '[^\w\-.]', '_'
    $safeComponentType = $ComponentType -replace '[^\w\-.]', '_'
    $newFileName = "${safeComponentType}_${safeComponentName}.png"
    $destinationPath = Join-Path $IconsOutputPath $newFileName
    
    # Copy the icon
    try {
        Copy-Item -Path $SourcePath -Destination $destinationPath -Force
        # Return web-friendly relative path
        return "icons/$newFileName"
    }
    catch {
        Write-Warning "Failed to copy icon from $SourcePath to $destinationPath`: $_"
        return $null
    }
}

# Function to process tree data and copy icons
function Process-TreeData {
    param(
        [object[]]$TreeData
    )
    
    foreach ($item in $TreeData) {
        if ($item.icon -and (Test-Path $item.icon)) {
            $webPath = Copy-IconToWeb -SourcePath $item.icon -ComponentType $item.type -ComponentName $item.title
            if ($webPath) {
                $item.icon = $webPath
                Write-Host "Copied icon for $($item.type) '$($item.title)'"
            }
        }
        
        if ($item.children -and $item.children.Count -gt 0) {
            Process-TreeData -TreeData $item.children
        }
    }
}

Write-Host "Reading tree data from JSON..."
$jsonPath = Join-Path $PSScriptRoot "tree-data.json"

if (Test-Path $jsonPath) {
    $treeData = Get-Content $jsonPath -Raw | ConvertFrom-Json
    
    # Process and update icon paths
    Process-TreeData -TreeData $treeData
    
    # Save the updated JSON with web-friendly paths
    $updatedJsonPath = Join-Path $PSScriptRoot "tree-data-web.json"
    $treeData | ConvertTo-Json -Depth 20 > $updatedJsonPath
    
    Write-Host "Updated JSON saved to: $updatedJsonPath"
    Write-Host "Total icons copied: $(Get-ChildItem $IconsOutputPath | Measure-Object).Count"
    
    Write-Host "`nTo use the web-friendly icons, update the script.js to load 'tree-data-web.json' instead of 'tree-data.json'"
} else {
    Write-Warning "JSON file not found: $jsonPath"
}
