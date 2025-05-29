# Script to generate documentation for pyRevit extensions

# Extract a field from YAML content with support for all formats
function Extract-YamlField {
    param (
        [string]$YamlContent,
        [string]$FieldName
    )
    
    $fieldValue = ""
    
    # Try these patterns in order:
    # 1. Multi-line block scalar with language key: field: en_us: >-
    if ($YamlContent -match "(?ms)^$FieldName\s*:\s*(?:\r?\n\s*(?:en_us|en):\s*(?:[>|]-)?\s*\r?\n((?:\s+[^\r\n]+\r?\n?)+))") {
        $fieldValue = ($matches[1] -split '\r?\n' | ForEach-Object { $_.Trim() } | Where-Object { $_ }) -join ' '
        Write-Host "  Found multi-line ${FieldName} with language key: '$fieldValue'" -ForegroundColor Cyan
        return $fieldValue
    }
    
    # 2. Single line with language key: field: en_us: value
    if ($YamlContent -match "(?m)^$FieldName\s*:\s*(?:en_us|en):\s*([^\r\n]+)") {
        $fieldValue = $matches[1].Trim()
        Write-Host "  Found single-line ${FieldName} with language key: '$fieldValue'" -ForegroundColor Cyan
        return $fieldValue
    }
    
    # 3. Direct multi-line block scalar: field: >-
    if ($YamlContent -match "(?ms)^$FieldName\s*:\s*[>|]-?\s*\r?\n((?:\s+[^\r\n]+\r?\n?)+)") {
        $fieldValue = ($matches[1] -split '\r?\n' | ForEach-Object { $_.Trim() } | Where-Object { $_ }) -join ' '
        Write-Host "  Found multi-line block scalar ${FieldName}: '$fieldValue'" -ForegroundColor Cyan
        return $fieldValue
    }
    
    # 4. Simple single-line: field: value - FIX: Properly escape quotes in regex
    if ($YamlContent -match "(?m)^$FieldName\s*:\s*[`'`"]?(.*?)[`'`"]?(?:\s*$|\s*#|\s*\r?\n)") {
        $fieldValue = $matches[1].Trim()
        Write-Host "  Found simple ${FieldName}: '$fieldValue'" -ForegroundColor Cyan
        return $fieldValue
    }
    
    # 5. Handle sub-item tooltip definitions in items section
    # This matches patterns like:
    # items:
    #   - name: ItemName
    #     tooltip: ItemTooltip
    if ($FieldName -eq "tooltip" -and $YamlContent -match "(?ms)items:\s*(?:\r?\n|\s*)+-\s+name:\s*([^\r\n]+)\s*(?:\r?\n|\s*)+tooltip:\s*([^\r\n]+)") {
        $itemName = $matches[1].Trim()
        $itemTooltip = $matches[2].Trim()
        Write-Host "  Found sub-item tooltip for '${itemName}': '$itemTooltip'" -ForegroundColor Magenta
        # We'll store all found sub-item tooltips in a hashtable for later use
        return $itemTooltip
    }
    
    # 6. Handle button-specific tooltip definitions in bundle format:
    # bundle:
    #   name: ButtonName
    #   tooltip: ButtonTooltip
    if ($FieldName -eq "tooltip" -and $YamlContent -match "(?ms)bundle:\s*(?:\r?\n|\s*)+name:\s*([^\r\n]+)\s*(?:\r?\n|\s*)+tooltip:\s*([^\r\n]+)") {
        $bundleName = $matches[1].Trim()
        $bundleTooltip = $matches[2].Trim()
        Write-Host "  Found bundle tooltip for '${bundleName}': '$bundleTooltip'" -ForegroundColor Magenta
        return $bundleTooltip
    }
    
    return $fieldValue
}

# Add a new function to extract tooltips for all sub-items in a pulldown/stack
function Extract-SubItemTooltips {
    param (
        [string]$YamlContent
    )
    
    $tooltips = @{}
    
    # Match pattern for sub-item definitions with tooltips
    $pattern = "(?ms)-\s+name:\s*['`"]?([^'\r\n`"]+)['`"]?\s*(?:\r?\n|\s*)+tooltip:\s*['`"]?([^'\r\n`"]+)['`"]?"
    $matches = [regex]::Matches($YamlContent, $pattern)
    
    foreach ($match in $matches) {
        $itemName = $match.Groups[1].Value.Trim()
        $itemTooltip = $match.Groups[2].Value.Trim()
        $tooltips[$itemName] = $itemTooltip
        Write-Host "  Extracted tooltip for sub-item '${itemName}': '$itemTooltip'" -ForegroundColor Magenta
    }
    
    # Also look for bundle-style tooltips
    $bundlePattern = "(?ms)bundle:\s*(?:\r?\n|\s*)+name:\s*['`"]?([^'\r\n`"]+)['`"]?\s*(?:\r?\n|\s*)+tooltip:\s*['`"]?([^'\r\n`"]+)['`"]?"
    $matches = [regex]::Matches($YamlContent, $bundlePattern)
    
    foreach ($match in $matches) {
        $itemName = $match.Groups[1].Value.Trim()
        $itemTooltip = $match.Groups[2].Value.Trim()
        $tooltips[$itemName] = $itemTooltip
        Write-Host "  Extracted bundle tooltip for '${itemName}': '$itemTooltip'" -ForegroundColor Magenta
    }
    
    # Return the hashtable of sub-item tooltips
    return $tooltips
}

# Enhance Get-YamlDescription to check for sub-items
function Get-YamlDescription {
    param (
        [string]$FolderPath,
        [string]$ItemName = ""  # Optional: specific item name to look for
    )
    
    # Define an ordered list of possible YAML files to check
    $yamlFiles = @(
        (Join-Path $FolderPath "bundle.yaml"),
        (Join-Path $FolderPath "config.yaml"),
        (Join-Path $FolderPath "description.yaml"),
        (Join-Path $FolderPath "info.yaml"),
        (Join-Path $FolderPath "__doc__.yaml")
    )
    
    # Process each potential YAML file in order of preference
    foreach ($yamlFile in $yamlFiles) {
        if (Test-Path $yamlFile) {
            Write-Host "Checking YAML file: $yamlFile" -ForegroundColor Cyan
            
            try {
                $yamlContent = Get-Content $yamlFile -Raw
                
                # If looking for a specific sub-item
                if ($ItemName) {
                    # Extract all sub-item tooltips
                    $subItemTooltips = Extract-SubItemTooltips -YamlContent $yamlContent
                    
                    # If we found a tooltip for the requested item
                    if ($subItemTooltips.ContainsKey($ItemName)) {
                        return @{
                            Title = $ItemName
                            Description = $subItemTooltips[$ItemName]
                        }
                    }
                }
                
                # Normal processing for main item
                $title = Extract-YamlField -YamlContent $yamlContent -FieldName "title"
                $tooltipText = Extract-YamlField -YamlContent $yamlContent -FieldName "tooltip"
                
                # Initialize description as empty
                $description = ""
                
                # Normalize text for comparison
                $normTitle = ($title -replace '\s+', ' ').Trim().ToLower()
                $normTooltip = ($tooltipText -replace '\s+', ' ').Trim().ToLower()
                
                # Use tooltip as description unless it matches the title
                if ($normTooltip -and $normTooltip -ne $normTitle) {
                    $description = $tooltipText
                    Write-Host "  Using tooltip as description" -ForegroundColor Green
                } elseif ($normTooltip -and $normTooltip -eq $normTitle) {
                    Write-Host "  Tooltip matches title, not using as description" -ForegroundColor Yellow
                }
                
                # Fall back to description field if tooltip is unavailable or matches title
                if (-not $description) {
                    $descText = Extract-YamlField -YamlContent $yamlContent -FieldName "description"
                    $normDesc = ($descText -replace '\s+', ' ').Trim().ToLower()
                    
                    if ($normDesc -and $normDesc -ne $normTitle) {
                        $description = $descText
                        Write-Host "  Using description field as fallback" -ForegroundColor Green
                    }
                }
                
                # Return results if anything was found
                if ($title -or $description) {
                    Write-Host "  YAML extraction successful from $yamlFile" -ForegroundColor Green
                    return @{
                        Title = $title
                        Description = $description
                    }
                }
            } catch {
                Write-Warning "Error reading YAML file ${yamlFile}: $_"
            }
        }
    }
    
    # Return empty result if no YAML files had usable metadata
    return @{
        Title = ""
        Description = ""
    }
}

# Update the Get-TreeData function to better handle object return values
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
            
            # Enhanced description extraction with improved logging
            $yamlInfo = Get-YamlDescription -FolderPath $item.FullName
            
            # Use YAML title if available, otherwise use folder name
            if ($yamlInfo.Title) {
                $itemTitle = $yamlInfo.Title
                Write-Host "    - Using title from YAML: '$itemTitle'" -ForegroundColor Cyan
            }
            
            $description = $yamlInfo.Description
            if ($description) {
                Write-Host "    - Found description for ${itemType}: $itemTitle" -ForegroundColor Green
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

# Update Get-ButtonMetadata to use our unified YAML parser only, removing alternative methods
function Get-ButtonMetadata {
    param (
        [string]$buttonPath,
        [string]$buttonType,
        [string]$buttonName = ""  # Optional: specific button name within pulldown/stack
    )
    
    $metadata = [ordered]@{
        type = $buttonType
        title = $buttonName ? $buttonName : ((Split-Path -Leaf $buttonPath) -replace '\.[^.]+$', '')
        description = $null
        icon = $null
        children = @()
    }
    
    # Look for icon.png file
    $iconPath = Join-Path $buttonPath "icon.png"
    if (Test-Path $iconPath) {
        $metadata.icon = $iconPath
    }
    
    # Extract YAML data, passing the specific button name if provided
    $yamlInfo = if ($buttonName) {
        Get-YamlDescription -FolderPath $buttonPath -ItemName $buttonName
    } else {
        Get-YamlDescription -FolderPath $buttonPath
    }
    
    # Log the results with better visibility
    Write-Host "  Processing YAML data for: $(Split-Path -Leaf $buttonPath)" -ForegroundColor Cyan
    
    # Use YAML title if available
    if ($yamlInfo.Title) {
        $metadata.title = $yamlInfo.Title
        Write-Host "    ✓ Using title from YAML: '$($yamlInfo.Title)'" -ForegroundColor Cyan
    }
    
    # Use YAML description with enhanced logging
    $metadata.description = $yamlInfo.Description
    
    if ($metadata.description) {
        Write-Host "    ✓ Using description from YAML: '$($metadata.description)'" -ForegroundColor Green
    } else {
        # More informative message when no description is found
        Write-Host "    ✗ No description found in YAML files" -ForegroundColor Yellow
        
        # Check for missing files to provide helpful guidance
        $configPath = Join-Path $buttonPath "config.yaml"
        $bundlePath = Join-Path $buttonPath "bundle.yaml"
        
        if (-not (Test-Path $configPath) -and -not (Test-Path $bundlePath)) {
            Write-Host "      → Create either config.yaml or bundle.yaml with tooltip field" -ForegroundColor Yellow
        } else {
            Write-Host "      → Add a tooltip or description field to your existing YAML file" -ForegroundColor Yellow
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