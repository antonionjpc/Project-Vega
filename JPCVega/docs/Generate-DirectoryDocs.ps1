# Script to generate documentation for pyRevit extensions

# Enhance the YAML description extraction function with better regex patterns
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
            Write-Host "Found description file: $file" -ForegroundColor Cyan
            try {
                # Read the entire file content
                $content = Get-Content $file -Raw
                
                # Try to match tooltip field first (preferred)
                if ($content -match '(?ms)^\s*tooltip\s*:\s*["'']?(.*?)["'']?(\s*$|\s*#|\s*\n)') {
                    $tooltip = $Matches[1].Trim()
                    Write-Host "  Extracted tooltip: '$tooltip'" -ForegroundColor Green
                    return $tooltip
                }
                # Fall back to description field if tooltip not found
                elseif ($content -match '(?ms)^\s*description\s*:\s*["'']?(.*?)["'']?(\s*$|\s*#|\s*\n)') {
                    $description = $Matches[1].Trim()
                    Write-Host "  Extracted description: '$description'" -ForegroundColor Green
                    return $description
                }
                else {
                    Write-Host "  No tooltip or description found in $file" -ForegroundColor Yellow
                    
                    # Debug: Show the first few lines of the file to help diagnose format issues
                    $firstLines = ($content -split '\r?\n')[0..5] -join "`n"
                    Write-Host "  First few lines of ${file}:`n$firstLines" -ForegroundColor DarkGray
                }
            } 
            catch {
                Write-Warning "Error reading description file ${file}: $_"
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

# Add or enhance the function that processes button directories
function Get-ButtonMetadata {
    param (
        [string]$buttonPath,
        [string]$buttonType
    )
    
    $metadata = [ordered]@{
        type = $buttonType
        title = (Split-Path -Leaf $buttonPath) -replace '\.[^.]+$', ''
        description = $null
        icon = $null
        children = @()
    }
    
    # Look for icon.png file
    $iconPath = Join-Path $buttonPath "icon.png"
    if (Test-Path $iconPath) {
        $metadata.icon = $iconPath
    }
    
    # Extract description using the enhanced function
    $metadata.description = Get-YamlDescription -FolderPath $buttonPath
    
    # If no description found, try looking directly for config.yaml with additional patterns
    if (-not $metadata.description) {
        $yamlPath = Join-Path -Path $buttonPath -ChildPath "config.yaml"
        if (Test-Path -Path $yamlPath) {
            try {
                Write-Host "Trying alternative YAML parsing for $yamlPath" -ForegroundColor Magenta
                $yamlContent = Get-Content -Path $yamlPath -Raw -ErrorAction SilentlyContinue
                
                if ($yamlContent) {
                    # First pattern: single or double quotes
                    if ($yamlContent -match '[\r\n]tooltip\s*:\s*[''"]([^''"]+)[''"]') {
                        $tooltip = $matches[1].Trim()
                        $metadata.description = $tooltip
                        Write-Host "  Found tooltip with quotes: '$tooltip'" -ForegroundColor Green
                    }
                    # Second pattern: no quotes
                    elseif ($yamlContent -match '[\r\n]tooltip\s*:\s*([^\r\n#]+)') {
                        $tooltip = $matches[1].Trim()
                        $metadata.description = $tooltip
                        Write-Host "  Found tooltip without quotes: '$tooltip'" -ForegroundColor Green
                    }
                    # Debug: If still not found, print the YAML content
                    else {
                        Write-Host "  No tooltip pattern matched in $yamlPath" -ForegroundColor Yellow
                        # Limit output to first 200 chars to avoid console flooding
                        $yamlPreview = if ($yamlContent.Length -gt 200) { $yamlContent.Substring(0, 200) + "..." } else { $yamlContent }
                        Write-Host "  YAML content preview: $yamlPreview" -ForegroundColor DarkGray
                    }
                }
            }
            catch {
                Write-Warning "Error with alternative YAML parsing: $_"
            }
        }
    }
    
    return $metadata
}

# Modify the function that processes directories recursively to include tooltip extraction
function Process-Directory {
    param (
        [string]$dirPath,
        [string]$dirType
    )
    
    Write-Host "Processing directory: $dirPath of type $dirType"
    
    $result = @()
    
    try {
        # Get subdirectories
        $subDirs = Get-ChildItem -Path $dirPath -Directory -ErrorAction Stop
        
        foreach ($subDir in $subDirs) {
            $subDirType = if ($subDir.Name -match '\.([^.]+)$') { $matches[1] } else { "unknown" }
            $subDirTitle = $subDir.Name -replace '\.[^.]+$', ''
            
            $subDirData = [ordered]@{
                type = $subDirType
                title = $subDirTitle
                description = $null
                icon = $null
                children = @()
            }
            
            # Enhanced button processing with more debug info
            if ($subDirType -match '(pushbutton|smartbutton)$') {
                Write-Host "  Processing button: $subDirTitle ($subDirType)" -ForegroundColor Cyan
                $buttonMetadata = Get-ButtonMetadata -buttonPath $subDir.FullName -buttonType $subDirType
                
                $subDirData.description = $buttonMetadata.description
                $subDirData.icon = $buttonMetadata.icon
                
                # Display debug info about description extraction
                if ($buttonMetadata.description) {
                    Write-Host "    ✅ Found description: '$($buttonMetadata.description)'" -ForegroundColor Green
                } else {
                    Write-Host "    ❌ No description found" -ForegroundColor Red
                    # Check if config.yaml exists and suggest action
                    $configPath = Join-Path $subDir.FullName "config.yaml"
                    if (Test-Path $configPath) {
                        Write-Host "    💡 config.yaml exists but no tooltip found. Add 'tooltip: Description here' to the file" -ForegroundColor Yellow
                    } else {
                        Write-Host "    💡 Consider creating config.yaml with tooltip field" -ForegroundColor Yellow
                    }
                }
            }
            
            # Recursively process children
            $subDirData.children = @(Process-Directory -dirPath $subDir.FullName -dirType $subDirType)
            
            $result += $subDirData
            Write-Host "  - Added ${subDirType}: ${subDirTitle}"
        }
    }
    catch {
        Write-Warning "Error processing directory ${dirPath}: $_"
    }
    
    return $result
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

Write-Host "Enhanced documentation generation with YAML tooltip extraction completed" -ForegroundColor Green