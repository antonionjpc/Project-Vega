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
    
    # 7. More aggressive check for any tooltip: value pattern anywhere in the file
    if ($FieldName -eq "tooltip" -and $YamlContent -match "tooltip:\s*['`"]?([^'`"\r\n]+)['`"]?") {
        $anyTooltip = $matches[1].Trim()
        Write-Host "  Found tooltip with general match: '$anyTooltip'" -ForegroundColor Yellow
        return $anyTooltip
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
                Write-Warning "Error reading YAML file ${yamlFile}: ${_}"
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
        Write-Warning "Error processing $Path`: ${_}"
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

# Modify the function that processes directories recursively to include deeper level tooltip extraction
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
            
            # Get YAML metadata from current directory
            $yamlInfo = Get-YamlDescription -FolderPath $subDir.FullName
            if ($yamlInfo.Title) {
                $subDirData.title = $yamlInfo.Title
                Write-Host "  Using YAML title: $($yamlInfo.Title)" -ForegroundColor Cyan
            }
            
            if ($yamlInfo.Description) {
                $subDirData.description = $yamlInfo.Description
                Write-Host "  Using YAML description: $($yamlInfo.Description.Substring(0, [Math]::Min(30, $yamlInfo.Description.Length)))..." -ForegroundColor Green
            }
            
            # Check for icon at current level
            $iconPath = Join-Path $subDir.FullName "icon.png"
            if (Test-Path $iconPath) {
                $subDirData.icon = $iconPath
                Write-Host "  Found icon: $iconPath" -ForegroundColor Cyan
            }
            
            # Process buttons, pulldowns, stacks or other elements at any level
            if ($subDirType -imatch '(pushbutton|smartbutton|pulldown|stack|splitbutton|splitpushbutton|togglebutton)$') {
                Write-Host "  Processing element: $subDirTitle ($subDirType)" -ForegroundColor Cyan
                
                # Enhanced processing for element-specific metadata
                if ($subDirType -imatch '(pulldown|stack)$') {
                    # For container elements, process their child items too
                    Write-Host "    Looking for child items in $subDirType" -ForegroundColor Magenta
                    
                    # Get sub-item descriptions from bundle.yaml or config.yaml if present
                    $subItemTooltips = Extract-SubItemTooltips -FolderPath $subDir.FullName
                    if ($subItemTooltips.Count -gt 0) {
                        Write-Host "    Found $($subItemTooltips.Count) sub-item descriptions" -ForegroundColor Green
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

# Add a function to extract tooltips from all YAML files in a folder
function Extract-SubItemTooltips {
    param (
        [string]$FolderPath
    )
    
    $tooltips = @{
    }
    
    # Define paths to check for YAML files
    $yamlFiles = @(
        (Join-Path $FolderPath "bundle.yaml"),
        (Join-Path $FolderPath "config.yaml"),
        (Join-Path $FolderPath "__init__.py")
    )
    
    foreach ($yamlFile in $yamlFiles) {
        if (Test-Path $yamlFile) {
            try {
                $content = Get-Content -Path $yamlFile -Raw
                
                # Check for Python scripts with docstrings
                if ($yamlFile -match '__init__\.py$') {
                    if ($content -match '"""(.+?)"""' -or $content -match "'''(.+?)'''") {
                        $docstring = $matches[1].Trim()
                        if ($docstring) {
                            $tooltips["__default__"] = $docstring
                            Write-Host "    Extracted docstring from $yamlFile" -ForegroundColor Green
                        }
                    }
                    continue
                }
                
                # Process YAML structure for sub-items
                # Look for tooltips in various formats
                
                # 1. Check for items array with tooltip entries
                if ($content -match "items:\s*") {
                    $itemMatches = [regex]::Matches($content, "- name:\s*['`"]?([^'`"\r\n]+)['`"]?\s*(?:\r?\n|\s*)+tooltip:\s*['`"]?([^'`"\r\n]+)['`"]?")
                    foreach ($match in $itemMatches) {
                        $itemName = $match.Groups[1].Value.Trim()
                        $itemTooltip = $match.Groups[2].Value.Trim()
                        $tooltips[$itemName] = $itemTooltip
                        Write-Host "    Found tooltip for $itemName in items section" -ForegroundColor Green
                    }
                }
                
                # 2. Check for bundle format tooltips
                $bundleMatches = [regex]::Matches($content, "bundle:\s*(?:\r?\n|\s*)+name:\s*['`"]?([^'`"\r\n]+)['`"]?\s*(?:\r?\n|\s*)+tooltip:\s*['`"]?([^'`"\r\n]+)['`"]?")
                foreach ($match in $bundleMatches) {
                    $bundleName = $match.Groups[1].Value.Trim()
                    $bundleTooltip = $match.Groups[2].Value.Trim()
                    $tooltips[$bundleName] = $bundleTooltip
                    Write-Host "    Found tooltip for $bundleName in bundle section" -ForegroundColor Green
                }
                
                # 3. Check for top-level tooltip
                if ($content -match "tooltip:\s*['`"]?([^'`"\r\n]+)['`"]?") {
                    $tooltips["__default__"] = $matches[1].Trim()
                    Write-Host "    Found default tooltip in $yamlFile" -ForegroundColor Green
                }
                
                # 4. Check for multi-line tooltips with language tags
                if ($content -match "tooltip:\s*(?:\r?\n\s*en(?:_us)?:\s*(?:[>|]-)?\s*\r?\n)((?:\s+[^\r\n]+\r?\n?)+)") {
                    $multilineTooltip = ($matches[1] -split '\r?\n' | ForEach-Object { $_.Trim() } | Where-Object { $_ }) -join ' '
                    $tooltips["__default_multilingual__"] = $multilineTooltip
                    Write-Host "    Found multilingual tooltip in $yamlFile" -ForegroundColor Green
                }
                
            } catch {
                Write-Warning "Error processing YAML file ${yamlFile}: ${_}"
            }
        }
    }
    
    # Also check child button directories for tooltips
    $buttonDirs = Get-ChildItem -Path $FolderPath -Directory | Where-Object { $_.Name -match '\.(pushbutton|smartbutton)$' }
    foreach ($buttonDir in $buttonDirs) {
        $buttonName = $buttonDir.Name -replace '\.[^.]+$', ''
        $buttonYamlInfo = Get-YamlDescription -FolderPath $buttonDir.FullName
        
        if ($buttonYamlInfo.Description) {
            $tooltips[$buttonName] = $buttonYamlInfo.Description
            Write-Host "    Found description for child button: $buttonName" -ForegroundColor Green
        }
    }
    
    return $tooltips
}

# Improve the path conversion to ensure web-friendly paths
function Convert-PathsToWeb {
    param($item)
    
    # Check if item is an object with properties
    if ($item -is [System.Management.Automation.PSCustomObject] -or $item -is [System.Collections.IDictionary]) {
        # Only attempt to replace icon path if it exists and is a non-empty string
        if ($item.PSObject.Properties.Name -contains 'icon' -and $item.icon -is [string] -and $item.icon) {
            # Replace backslashes with forward slashes for web
            $item.icon = $item.icon -replace '\\', '/'
            
            # Make path relative by removing the base path (only for HTML display)
            # This makes paths work better in web context
            $item.icon = $item.icon -replace '^C:/Tinker/pyRevit/Project Vega/JPCVega/', './'
            
            Write-Host "Converted icon path: $($item.icon)" -ForegroundColor Cyan
        }
        
        # Process children recursively if they exist
        if ($item.PSObject.Properties.Name -contains 'children') {
            if ($item.children -is [array]) {
                # Create a new array for children to avoid modifying while iterating
                $newChildren = @()
                foreach ($child in $item.children) {
                    $newChildren += (Convert-PathsToWeb -item $child)
                }
                $item.children = $newChildren
            } elseif ($item.children -is [System.Management.Automation.PSCustomObject] -or $item.children -is [System.Collections.IDictionary]) {
                # Handle case where children is a single object
                $item.children = Convert-PathsToWeb -item $item.children
            }
        }
    } elseif ($item -is [array]) {
        # If item is an array, process each element
        $newArray = @()
        foreach ($element in $item) {
            $newArray += (Convert-PathsToWeb -item $element)
        }
        return $newArray
    }
    
    return $item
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

# Modify the treeData generation process to fix icon paths for web
foreach ($extDir in $extensionDirs) {
    $extPath = Join-Path $extensionsPath $extDir
    $title = $extDir -replace '\.extension$', ''
    
    if (Test-Path $extPath) {
        Write-Host "Processing $title extension..."
        $children = @(Get-TreeData -Path $extPath -Type "extension")
        
        # Debug count of items with descriptions
        $itemsWithDesc = ($children | ForEach-Object { 
            if ($_.description) { 1 } 
            $_.children | ForEach-Object { 
                if ($_.description) { 1 } 
                $_.children | ForEach-Object { if ($_.description) { 1 } }
            }
        } | Measure-Object).Count
        
        Write-Host "Found $itemsWithDesc items with descriptions" -ForegroundColor Green
        
        # Convert all Windows paths to web paths
        function Convert-PathsToWeb {
            param($item)
            
            # Check if item is an object with properties
            if ($item -is [System.Management.Automation.PSCustomObject] -or $item -is [System.Collections.IDictionary]) {
                # Only attempt to replace icon path if it exists and is a non-empty string
                if ($item.PSObject.Properties.Name -contains 'icon' -and $item.icon -is [string] -and $item.icon) {
                    # Replace backslashes with forward slashes for web
                    $item.icon = $item.icon -replace '\\', '/'
                    # Make path relative by removing the base path (only for HTML display)
                    # This makes paths work better in web context
                    $item.icon = $item.icon -replace '^C:/Tinker/pyRevit/Project Vega/JPCVega/', './'
                    Write-Host "Converted icon path: $($item.icon)" -ForegroundColor Cyan
                }
                
                # Process children recursively if they exist
                if ($item.PSObject.Properties.Name -contains 'children') {
                    if ($item.children -is [array]) {
                        # Create a new array for children to avoid modifying while iterating
                        $newChildren = @()
                        foreach ($child in $item.children) {
                            $newChildren += (Convert-PathsToWeb -item $child)
                        }
                        $item.children = $newChildren
                    } elseif ($item.children -is [System.Management.Automation.PSCustomObject] -or $item.children -is [System.Collections.IDictionary]) {
                        # Handle case where children is a single object
                        $item.children = Convert-PathsToWeb -item $item.children
                    }
                }
            } elseif ($item -is [array]) {
                # If item is an array, process each element
                $newArray = @()
                foreach ($element in $item) {
                    $newArray += (Convert-PathsToWeb -item $element)
                }
                return $newArray
            }
            
            return $item
        }
        
        $treeData += [ordered]@{
            type = 'extension'
            title = $title
            children = Convert-PathsToWeb -item $children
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
    Write-Warning "Error preparing JSON data: ${_}"
    $treeJson = "[]"
}

# Generate HTML with embedded JSON data and improved stylesheet references
$html = @"
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>JPC Extensions Documentation</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="stylesheet" href="style.css">
    <style>
        /* Ensure descriptions are visible */
        .card-description {
            display: block !important;
            visibility: visible !important;
            padding: 10px;
            background-color: rgba(0,0,0,0.1);
            margin-top: 10px;
            border-left: 3px solid #80c8ec;
        }
        /* Fix icon display */
        .card-icon {
            max-width: 64px;
            max-height: 64px;
            display: block;
        }
        /* Debug information */
        #debug-info {
            position: fixed;
            bottom: 10px;
            right: 10px;
            background: rgba(0,0,0,0.7);
            color: white;
            padding: 10px;
            border-radius: 4px;
            font-family: monospace;
            font-size: 12px;
            z-index: 9999;
            max-width: 400px;
            max-height: 200px;
            overflow: auto;
        }
    </style>
</head>
<body>
    <div class="header">
        <div class="title">JPC Extensions Documentation</div>
        <div class="date-info">Generated on: $timestamp</div>
        <div class="stats">Found $(($treeData | ForEach-Object { $_.children.Count } | Measure-Object -Sum).Sum) components</div>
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

    <div id="debug-info" onclick="this.style.display='none';">Click to hide debug info</div>

    <footer>
        <p>Generated for pyRevit | Extensions Path: $extensionsPath</p>
    </footer>

    <!-- Embed tree data directly in the page -->
    <script id="tree-data" type="application/json">
$treeJson
    </script>
    
    <script src="script.js"></script>
    <script>
        // Add debugging capability
        const debugInfo = document.getElementById('debug-info');
        const originalConsoleLog = console.log;
        const originalConsoleWarn = console.warn;
        console.log = function() {
            originalConsoleLog.apply(console, arguments);
            const message = Array.from(arguments).join(' ');
            debugInfo.innerHTML += `<div>\${message}</div>`;
            debugInfo.scrollTop = debugInfo.scrollHeight;
        };
        console.warn = function() {
            originalConsoleWarn.apply(console, arguments);
            const message = Array.from(arguments).join(' ');
            debugInfo.innerHTML += `<div style="color: orange;">\${message}</div>`;
            debugInfo.scrollTop = debugInfo.scrollHeight;
        };
    </script>
</body>
</html>
"@

try {
    [System.IO.File]::WriteAllText($outputPath, $html, $utf8NoBom)
    Write-Host "HTML generated at: $outputPath"
    Start-Process $outputPath
}
catch {
    Write-Warning "Error generating HTML: ${_}"
}

# Create a basic diagnostic page that shows raw data for troubleshooting
$diagJsonPath = Join-Path $PSScriptRoot "diagnostics.html"
$diagHtml = @"
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Documentation Diagnostics</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            line-height: 1.5;
            margin: 20px;
        }
        h1 { color: #333; }
        .item {
            margin-bottom: 20px;
            padding: 10px;
            border: 1px solid #ddd;
            border-radius: 4px;
        }
        .item-title {
            font-weight: bold;
            font-size: 18px;
            margin-bottom: 5px;
        }
        .item-description {
            color: #060;
            margin: 5px 0;
            padding: 5px;
            background: #f8f8f8;
        }
        .item-icon {
            color: #606;
            font-family: monospace;
            word-break: break-all;
        }
        details { margin: 10px 0; }
        summary { cursor: pointer; }
    </style>
</head>
<body>
    <h1>Documentation Diagnostics</h1>
    <p>Time: $timestamp</p>
    
    <div id="diagnostics"></div>
    
    <script>
        const treeData = $treeJson;
        const output = document.getElementById('diagnostics');
        
        // Create a flattened list of all items with description info
        const items = [];
        function processItems(item, path = '') {
            const newPath = path ? `${path} > ${item.title}` : item.title;
            items.push({
                title: item.title,
                path: newPath,
                type: item.type,
                description: item.description || '(No description)',
                icon: item.icon || '(No icon)',
                hasDesc: !!item.description,
                hasIcon: !!item.icon
            });
            
            if (item.children && item.children.length) {
                item.children.forEach(child => processItems(child, newPath));
            }
        }
        
        treeData.forEach(ext => processItems(ext));
        
        // Show statistics
        const stats = document.createElement('div');
        const withDesc = items.filter(i => i.hasDesc).length;
        const withIcon = items.filter(i => i.hasIcon).length;
        stats.innerHTML = `
            <h2>Statistics</h2>
            <p>Total items: ${items.length}</p>
            <p>Items with descriptions: ${withDesc} (${(withDesc/items.length*100).toFixed(1)}%)</p>
            <p>Items with icons: ${withIcon} (${(withIcon/items.length*100).toFixed(1)}%)</p>
        `;
        output.appendChild(stats);
        
        // Show items with no description for troubleshooting
        const missingDescDiv = document.createElement('div');
        missingDescDiv.innerHTML = `
            <h2>Items Missing Descriptions (${items.length - withDesc})</h2>
        `;
        items.filter(i => !i.hasDesc).forEach(item => {
            const itemDiv = document.createElement('div');
            itemDiv.className = 'item';
            itemDiv.innerHTML = `
                <div class="item-title">${item.title} (${item.type})</div>
                <div class="item-path">${item.path}</div>
            `;
            missingDescDiv.appendChild(itemDiv);
        });
        output.appendChild(missingDescDiv);
        
        // Display full item details for inspection
        const allItems = document.createElement('div');
        allItems.innerHTML = '<h2>All Items</h2>';
        items.forEach(item => {
            const itemDiv = document.createElement('div');
            itemDiv.className = 'item';
            itemDiv.innerHTML = `
                <div class="item-title">${item.title} (${item.type})</div>
                <div class="item-path"><small>${item.path}</small></div>
                <div class="item-description">${item.description}</div>
                <details>
                    <summary>Show icon path</summary>
                    <div class="item-icon">${item.icon}</div>
                </details>
            `;
            allItems.appendChild(itemDiv);
        });
        output.appendChild(allItems);
    </script>
</body>
</html>
"@

try {
    [System.IO.File]::WriteAllText($diagJsonPath, $diagHtml, $utf8NoBom)
    Write-Host "Diagnostic page created at: $diagJsonPath" -ForegroundColor Cyan
}
catch {
    Write-Warning "Error creating diagnostic page: ${_}"
}

Write-Host "Enhanced documentation generation with YAML tooltip extraction completed" -ForegroundColor Green