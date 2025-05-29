# Script to generate documentation for pyRevit extensions

function Get-YamlDescription {
    param (
        [string]$FolderPath
    )
    
    # Look for potential description files with different names
    $descriptionFiles = @(
        (Join-Path $FolderPath "config.yaml"),
        (Join-Path $FolderPath "description.yaml"),
        (Join-Path $FolderPath "info.yaml"),
        (Join-Path $FolderPath "__doc__.yaml")
    )
    
    foreach ($file in $descriptionFiles) {
        if (Test-Path $file) {
            Write-Host "Found description file: $file"
            try {
                # Simple YAML parsing - just get the description line
                $content = Get-Content $file -Raw
                if ($content -match '(?m)^description:\s*(.+)$') {
                    return $Matches[1].Trim()
                } elseif ($content -match '(?m)^tooltip:\s*(.+)$') {
                    return $Matches[1].Trim()
                }
            } catch {
                Write-Warning "Error reading description file $file`: $_"
            }
        }
    }
    
    return $null
}

function Get-TreeData {
    param (
        [string]$Path,
        [string]$Type = "extension"
    )
    
    Write-Host "Processing: $Path as $Type"
    
    # Return empty array if path doesn't exist
    if (-not (Test-Path -LiteralPath $Path)) {
        Write-Warning "Path does not exist: $Path"
        return @()
    }
    
    try {
        # Find directories with known extensions
        $items = Get-ChildItem -LiteralPath $Path -Directory | Where-Object {
            $_.Name -match '\.(tab|panel|pulldown|stack|pushbutton|smartbutton)$'
        }
        
        Write-Host "Found $($items.Count) items in $Path"
        
        # Process each item
        $result = @()
        foreach ($item in $items) {
            # Fix: Replace ternary operators with if-else statements
            $itemType = if ($item.Name -match '\.([^.]+)$') { $matches[1] } else { "unknown" }
            $itemTitle = $item.Name -replace '\.[^.]+$', ''
            $iconPath = Join-Path $item.FullName "icon.png"
            $iconRelPath = if (Test-Path $iconPath) { $iconPath } else { "" }
            
            # Enhanced description extraction
            $description = Get-YamlDescription -FolderPath $item.FullName
            if ($description) {
                Write-Host "    - Found description for ${itemType}: $itemTitle"
            }
            
            $itemData = [ordered]@{
                type = $itemType
                title = $itemTitle
                description = $description
                icon = $iconRelPath
                children = @()
            }
            
            # Process children recursively if appropriate folder types
            if ($itemType -in @('tab', 'panel', 'pulldown', 'stack')) {
                $itemData.children = @(Get-TreeData -Path $item.FullName -Type $itemType)
            }
            
            $result += $itemData
            Write-Host "  - Added ${itemType}: $itemTitle"
        }
        
        return $result
    }
    catch {
        Write-Warning "Error processing $Path`: $_"
        return @()
    }
}

# Setup paths with better validation
$extensionsPath = Join-Path $PSScriptRoot "..\pyRevit\extensions"
$extensionsPathFull = Resolve-Path -Path $extensionsPath -ErrorAction SilentlyContinue
if ($extensionsPathFull) {
    $extensionsPath = $extensionsPathFull.Path
    Write-Host "Resolved extensions path: $extensionsPath" -ForegroundColor Green
} else {
    Write-Warning "Could not resolve extensions path. Using relative path: $extensionsPath"
}

# Validate the extensions directory exists
if (-not (Test-Path -Path $extensionsPath)) {
    Write-Warning "Extensions directory not found at: $extensionsPath"
    # Create a visual directory tree for debugging
    Write-Host "Checking parent directories structure:" -ForegroundColor Yellow
    $parentDir = Split-Path -Parent $extensionsPath
    $level = 0
    while ($parentDir -and (Test-Path $parentDir) -and $level -lt 5) {
        Write-Host "$('  ' * $level)$parentDir" -ForegroundColor Cyan
        $items = Get-ChildItem -Path $parentDir -Directory | Select-Object -First 5
        foreach ($item in $items) {
            Write-Host "$('  ' * ($level + 1))|- $($item.Name)" -ForegroundColor Gray
        }
        $parentDir = Split-Path -Parent $parentDir
        $level++
    }
}

$outputPath = Join-Path $PSScriptRoot "directories.html"
$jsonPath = Join-Path $PSScriptRoot "tree-data.json"
$timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
$utf8NoBom = New-Object System.Text.UTF8Encoding $False

# Log script execution environment
Write-Host "Script running in directory: $PSScriptRoot" -ForegroundColor Green
Write-Host "Targeting extensions directory: $extensionsPath" -ForegroundColor Green
Write-Host "Output HTML file: $outputPath" -ForegroundColor Green
Write-Host "Output JSON file: $jsonPath" -ForegroundColor Green

# Process extension directories
$treeData = @()
$extensionDirs = @(
    "JPC Admin.extension",
    "JPC Vega.extension", 
    "JPC Config.extension"
)

foreach ($extDir in $extensionDirs) {
    $extPath = Join-Path $extensionsPath $extDir
    $title = $extDir -replace '\.extension$', ''
    
    if (Test-Path $extPath) {
        Write-Host "Processing $title extension..."
        $children = @(Get-TreeData -Path $extPath -Type "extension")
        $treeData += [ordered]@{
            type = 'extension'
            title = $title
            children = $children
        }
    } else {
        Write-Warning "$extDir not found, adding empty placeholder"
        $treeData += [ordered]@{
            type = 'extension'
            title = $title
            children = @()
        }
    }
}

# Instead of saving JSON to separate file, we'll embed it directly in the HTML
try {
    $treeJson = $treeData | ConvertTo-Json -Depth 20 -Compress:$false
    
    # Still write JSON file for reference/debugging, but it won't be used directly by the web UI
    [System.IO.File]::WriteAllText($jsonPath, $treeJson, $utf8NoBom)
    Write-Host "JSON data written to: $jsonPath (for reference only)"
}
catch {
    Write-Warning "Error preparing JSON data: $_"
    $treeJson = "[]"
}

# Generate HTML with embedded JSON data
$html = @"
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>JPC Extensions Documentation</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="stylesheet" href="style.css">
</head>
<body>
    <div class="header">
        <div class="title">JPC Extensions Documentation</div>
        <div class="date-info">Generated on: $timestamp</div>
    </div>

    <div class="main-container">
        <nav class="package-nav" id="package-nav">
            <div class="empty-message">Loading packages...</div>
        </nav>
        
        <div class="content-area">
            <div class="tab-flyout" id="tab-flyout">
                <div class="empty-message">Select a package to view tabs</div>
            </div>
            
            <div class="panel-flyout" id="panel-flyout">
                <div class="empty-message">Select a tab to view panels</div>
            </div>
            
            <div class="cards-display" id="cards-display">
                <div class="empty-message">Select a panel to view items</div>
            </div>
        </div>
    </div>

    <footer>
        <p>Generated for pyRevit | Extensions Path: $extensionsPath</p>
    </footer>

    <!-- Embed tree data directly in the page -->
    <script id="tree-data" type="application/json">
$treeJson
    </script>
    
    <script src="script.js"></script>
</body>
</html>
"@

try {
    [System.IO.File]::WriteAllText($outputPath, $html, $utf8NoBom)
    Write-Host "HTML generated at: $outputPath"
    Start-Process $outputPath
}
catch {
    Write-Warning "Error generating HTML: $_"
}