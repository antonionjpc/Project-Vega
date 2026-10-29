# Optimized Script to generate documentation for pyRevit extensions
# Performance and maintainability improvements applied

param(
    [switch]$Debug = $false,        # Enable verbose debugging output
    [switch]$Verbose = $false,      # Enable detailed progress messages
    [string]$ExtensionsPath = "",   # Custom extensions path (auto-detected if empty)
    [string]$OutputPath = "",       # Custom output path (default: .\directories.html)
    [switch]$SkipBrowser = $false   # Don't auto-open browser after generation
)

$ErrorActionPreference = 'Stop'
$framework = if ($PSVersionTable.PSEdition -eq 'Core') { 'netcore' } else { 'netfx' }
$yamlAssembly = Join-Path $PSScriptRoot "..\bin\$framework\YamlDotNet.dll"
[System.Reflection.Assembly]::LoadFrom((Resolve-Path -LiteralPath $yamlAssembly).Path) | Out-Null

# ==============================================================================
# CONFIGURATION AND SETUP
# ==============================================================================

# Script configuration
$script:Config = @{
    DebugMode = $Debug.IsPresent
    VerboseMode = $Verbose.IsPresent
    ExtensionDirectories = @("JPC Admin.extension", "JPC Vega.extension", "JPC Config.extension")
    OutputEncoding = [System.Text.UTF8Encoding]::new($false)
    YamlFilePatterns = @("bundle.yaml", "config.yaml", "description.yaml", "info.yaml", "__doc__.yaml")
}

# Path setup with auto-detection
if (-not $ExtensionsPath) {
    $ExtensionsPath = Join-Path $PSScriptRoot "..\\extensions"
}
if (-not $OutputPath) {
    $OutputPath = Join-Path $PSScriptRoot "directories.html"
}

$script:Paths = @{
    Extensions = if (Test-Path $ExtensionsPath) { (Resolve-Path -Path $ExtensionsPath).Path } else { $ExtensionsPath }
    Output = $OutputPath
    Json = Join-Path $PSScriptRoot "tree-data.json"
    Diagnostics = Join-Path $PSScriptRoot "diagnostics.html"
}

# ==============================================================================
# UTILITY FUNCTIONS
# ==============================================================================

function Write-Log {
    param([string]$Message, [string]$Level = "Info", [switch]$Force)
    
    if ($Force -or $script:Config.VerboseMode -or ($Level -eq "Error")) {
        $color = switch ($Level) {
            "Error" { "Red" }
            "Warning" { "Yellow" }
            "Success" { "Green" }
            "Debug" { "Cyan" }
            default { "White" }
        }
        Write-Host $Message -ForegroundColor $color
    }
}

function Write-Debug-Log {
    param([string]$Message)
    if ($script:Config.DebugMode) {
        Write-Host "  DEBUG: $Message" -ForegroundColor DarkGray
    }
}

# YAML field extraction cache to avoid re-reading files
$script:YamlCache = @{}

function Get-YamlFromCache {
    param([string]$FilePath)
    
    if (-not $script:YamlCache.ContainsKey($FilePath)) {
        if (Test-Path $FilePath) {
            try {
                $script:YamlCache[$FilePath] = Get-Content -LiteralPath $FilePath -Raw -Encoding UTF8
            } catch {
                Write-Log "Failed to read YAML file: $FilePath" -Level "Error"
                throw
            }
        } else {
            $script:YamlCache[$FilePath] = ""
        }
    }
    return $script:YamlCache[$FilePath]
}

# ==============================================================================
# OPTIMIZED YAML PROCESSING
# ==============================================================================

function Extract-YamlField {
    param([string]$YamlContent, [string]$FieldName)
    
    if (-not $YamlContent) { return "" }
    
    $yaml = [YamlDotNet.RepresentationModel.YamlStream]::new()
    $reader = [System.IO.StringReader]::new($YamlContent)
    try {
        $yaml.Load($reader)
    } finally {
        $reader.Dispose()
    }
    if ($yaml.Documents.Count -eq 0) { return "" }
    $root = $yaml.Documents[0].RootNode
    $key = [YamlDotNet.RepresentationModel.YamlScalarNode]::new($FieldName)
    if ($root -isnot [YamlDotNet.RepresentationModel.YamlMappingNode] -or
        -not $root.Children.ContainsKey($key)) { return "" }

    $value = $root.Children[$key]
    if ($value -is [YamlDotNet.RepresentationModel.YamlMappingNode]) {
        $localized = $null
        foreach ($locale in @('en_us', 'english', 'en')) {
            $localeKey = [YamlDotNet.RepresentationModel.YamlScalarNode]::new($locale)
            if ($value.Children.ContainsKey($localeKey)) {
                $localized = $value.Children[$localeKey]
                break
            }
        }
        $value = $localized
    }
    if ($value -is [YamlDotNet.RepresentationModel.YamlScalarNode] -and $value.Value) {
        return ($value.Value -replace '\s+', ' ').Trim()
    }
    
    return ""
}

function Get-YamlMetadata {
    param([string]$FolderPath, [string]$ItemName = "")
    
    $result = @{ Title = ""; Description = "" }
    
    # Check YAML files in priority order
    foreach ($yamlFile in $script:Config.YamlFilePatterns) {
        $yamlPath = Join-Path $FolderPath $yamlFile
        $yamlContent = Get-YamlFromCache -FilePath $yamlPath
        
        if ($yamlContent) {
            $title = Extract-YamlField -YamlContent $yamlContent -FieldName "title"
            $tooltip = Extract-YamlField -YamlContent $yamlContent -FieldName "tooltip"
            $description = Extract-YamlField -YamlContent $yamlContent -FieldName "description"
            
            if ($title) { $result.Title = $title }
            
            # Use tooltip as description unless it matches title
            if ($tooltip -and $tooltip.ToLower() -ne $title.ToLower()) {
                $result.Description = $tooltip
            } elseif ($description -and $description.ToLower() -ne $title.ToLower()) {
                $result.Description = $description
            }
            
            if ($result.Title -or $result.Description) {
                Write-Debug-Log "YAML metadata found in: $yamlFile"
                break
            }
        }
    }
    
    return $result
}

# ==============================================================================
# DIRECTORY PROCESSING
# ==============================================================================

function Get-ItemType {
    param([string]$ItemName)
    if ($ItemName -match '\.([^.]+)$') {
        return $matches[1]
    } else {
        return "unknown"
    }
}

function Get-ItemTitle {
    param([string]$ItemName)
    return $ItemName -replace '\.[^.]+$', ''
}

function Get-IconPath {
    param([string]$ItemPath)
    $iconPath = Join-Path $ItemPath "icon.png"
    if (Test-Path $iconPath) {
        return $iconPath
    } else {
        return ""
    }
}

function New-ItemData {
    param([string]$Type, [string]$Title, [string]$Description = "", [string]$IconPath = "")
    
    return [ordered]@{
        type = $Type
        title = $Title
        description = $Description
        icon = $IconPath
        children = @()
    }
}

function Get-TreeData {
    param([string]$Path, [string]$Type = "extension")
    
    if (-not (Test-Path -LiteralPath $Path)) {
        Write-Log "Path not found: $Path" -Level "Warning"
        return @()
    }
    
    try {
        # Get child directories with known extensions
        $items = Get-ChildItem -LiteralPath $Path -Directory | Where-Object {
            $_.Name -match '\.(tab|panel|pulldown|stack|pushbutton|smartbutton|splitpushbutton|splitbutton|linkbutton|panelbutton|urlbutton|combobox)$'
        }
        
        Write-Log "Processing $($items.Count) items in: $(Split-Path -Leaf $Path)"
        
        $result = @()
        foreach ($item in $items) {
            $itemType = Get-ItemType -ItemName $item.Name
            $itemTitle = Get-ItemTitle -ItemName $item.Name
            $iconPath = Get-IconPath -ItemPath $item.FullName
            
            # Get YAML metadata
            $yamlData = Get-YamlMetadata -FolderPath $item.FullName
            if ($yamlData.Title) { $itemTitle = $yamlData.Title }
            
            $itemData = New-ItemData -Type $itemType -Title $itemTitle -Description $yamlData.Description -IconPath $iconPath
            
            # Process children recursively for container types
            if ($itemType -in @('tab', 'panel', 'pulldown', 'stack', 'splitpushbutton', 'splitbutton')) {
                $childResults = Get-TreeData -Path $item.FullName -Type $itemType
                $itemData.children = @($childResults)
            }
            
            $result += $itemData
            Write-Debug-Log "Added $itemType`: $itemTitle ($(($itemData.children).Count) children)"
        }
        
        return $result
    }
    catch {
        Write-Log "Error processing $Path`: $_" -Level "Error"
        throw
    }
}

# ==============================================================================
# DATA NORMALIZATION AND PATH CONVERSION
# ==============================================================================

function ConvertTo-WebPath {
    param([string]$WindowsPath)
    
    if (-not $WindowsPath) { return "" }
    
    try {
        $docsRoot = (Resolve-Path -Path $PSScriptRoot).Path
        $extRoot = Join-Path $docsRoot '..' | Resolve-Path
        $full = (Resolve-Path -Path $WindowsPath).Path
    } catch {
        Write-Log "Could not resolve documentation icon: $WindowsPath" -Level "Error"
        throw
    }

    # If icon is inside the extensions directory, build a relative path
    $extDir = Join-Path $extRoot 'extensions'
    if ($full.StartsWith($extDir, [System.StringComparison]::OrdinalIgnoreCase)) {
        $rel = $full.Substring($extDir.Length).TrimStart('\\')
        return (Join-Path '..\extensions' $rel) -replace '\\','/'
    }

    # Otherwise fall back to just the file name for portability
    return (Split-Path -Leaf $full)
}

function Optimize-TreeData {
    param($Data)

    # If the root is an array (list of extensions), process each element
    if ($Data -is [System.Array]) {
        for ($i = 0; $i -lt $Data.Length; $i++) {
            $Data[$i] = Optimize-TreeData $Data[$i]
        }
        return $Data
    }

    if ($Data -is [System.Collections.IDictionary] -or $Data -is [PSCustomObject]) {
        $propertyNames = if ($Data -is [System.Collections.IDictionary]) {
            @($Data.Keys)
        } else {
            @($Data.PSObject.Properties.Name)
        }
        # Normalize children arrays
        if ($propertyNames -contains 'children') {
            if ($null -eq $Data.children) {
                $Data.children = @()
            } elseif ($Data.children -isnot [System.Array]) {
                $Data.children = @($Data.children)
            }

            # Recursively optimize children
            for ($i = 0; $i -lt $Data.children.Count; $i++) {
                $Data.children[$i] = Optimize-TreeData $Data.children[$i]
            }
        }

        # Convert icon paths (only once)
        if ($propertyNames -contains 'icon' -and $Data.icon) {
            $Data.icon = ConvertTo-WebPath -WindowsPath $Data.icon
        }
    }

    return $Data
}

# ==============================================================================
# HTML GENERATION
# ==============================================================================

function New-DiagnosticsPage {
    param([string]$TreeJson, [string]$Timestamp)
    
    return @"
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Documentation Diagnostics</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; margin: 20px; line-height: 1.5; }
        .stats { background: #f0f0f0; padding: 15px; border-radius: 5px; margin-bottom: 20px; }
        .missing { background: #ffe6e6; padding: 10px; border-left: 4px solid #ff0000; margin: 5px 0; }
        .item { margin: 10px 0; padding: 10px; border: 1px solid #ddd; border-radius: 4px; }
        .title { font-weight: bold; color: #333; }
        .path { color: #666; font-size: 0.9em; }
        .desc { color: #060; background: #f8f8f8; padding: 5px; margin-top: 5px; }
    </style>
</head>
<body>
    <h1>Documentation Diagnostics</h1>
    <p>Generated: $Timestamp</p>
    <div id="content"></div>
    <script>
        const data = $TreeJson;
        const items = [];
        function flattenItems(item, path = '') {
            const newPath = path ? `${path} > ${item.title}` : item.title;
            items.push({
                title: item.title, path: newPath, type: item.type,
                description: item.description || '(No description)',
                hasDesc: !!item.description
            });
            if (item.children?.length) {
                item.children.forEach(child => flattenItems(child, newPath));
            }
        }
        data.forEach(ext => flattenItems(ext));
        
        const withDesc = items.filter(i => i.hasDesc).length;
        const content = document.getElementById('content');
        content.innerHTML = `
            <div class="stats">
                <h2>Statistics</h2>
                <p>Total items: `${items.length}</p>
                <p>Items with descriptions: `${withDesc} (`${(withDesc/items.length*100).toFixed(1)}%)</p>
            </div>
            <h2>Items Missing Descriptions</h2>
            `${items.filter(i => !i.hasDesc).map(item => `
                <div class="missing">
                    <div class="title">`${item.title} (`${item.type})</div>
                    <div class="path">`${item.path}</div>
                </div>
            `).join('')}
        `;
    </script>
</body>
</html>
"@
}

function New-DocumentationPage {
    param([string]$TreeJson, [string]$Timestamp)
    
    $componentCount = if ($TreeJson -ne "[]") {
        # Simple count estimation without full parsing
        ([regex]::Matches($TreeJson, '"type":')).Count
    } else { 0 }
    
    return @"
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Vega Help Docs</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="stylesheet" href="style.css">
</head>
<body>
    <div class="header">
        <div class="title">Vega Help Docs</div>
        <div class="date-info">Generated: $Timestamp</div>
        <div class="stats">Components: $componentCount</div>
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
        <p>Generated for Vega | pyRevit Extensions</p>
        <p>Built on pyRevit         | github.com/pyrevitlabs/pyrevit</p>
        <div class="version">Generated from this clone's extension bundles</div>

    </footer>

    <script id="tree-data" type="application/json">$TreeJson</script>
    <script src="script.js"></script>
</body>
</html>
"@
}

# ==============================================================================
# MAIN EXECUTION
# ==============================================================================

function Main {
    $startTime = Get-Date
    Write-Log "Starting optimized documentation generation..." -Force
    
    # Validate extensions directory
    if (-not (Test-Path $script:Paths.Extensions)) {
        Write-Log "Extensions directory not found: $($script:Paths.Extensions)" -Level "Error" -Force
        throw "Extensions directory not found: $($script:Paths.Extensions)"
    }
    
    Write-Log "Extensions path: $($script:Paths.Extensions)" -Level "Success"
    Write-Log "Output path: $($script:Paths.Output)" -Level "Success"
    
    # Process extensions
    $treeData = @()
    foreach ($extDir in $script:Config.ExtensionDirectories) {
        $extPath = Join-Path $script:Paths.Extensions $extDir
        $title = $extDir -replace '\.extension$', ''
        
        if (Test-Path $extPath) {
            Write-Log "Processing $title extension..."
            $children = @(Get-TreeData -Path $extPath -Type "extension")
            $treeData += [ordered]@{
                type = 'extension'
                title = $title
                children = $children
            }
        } else {
            throw "Required extension directory not found: $extPath"
        }
    }
    
    # Optimize data
    Write-Log "Optimizing data structure..."
    $treeData = Optimize-TreeData $treeData
    
    # Generate output files
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    
    try {
        $treeJson = ($treeData | ConvertTo-Json -Depth 20 -Compress:$false) -replace "`r`n", "`n"
        
        # Write JSON file for reference
        [System.IO.File]::WriteAllText($script:Paths.Json, $treeJson, $script:Config.OutputEncoding)
        Write-Log "JSON reference: $($script:Paths.Json)"
        
        # Generate main HTML page
        $htmlContent = New-DocumentationPage -TreeJson $treeJson -Timestamp $timestamp
        $htmlContent = $htmlContent -replace "`r`n", "`n"
        [System.IO.File]::WriteAllText($script:Paths.Output, $htmlContent, $script:Config.OutputEncoding)
        Write-Log "HTML documentation: $($script:Paths.Output)" -Level "Success"
        
        # Generate diagnostics page if debug mode
        if ($script:Config.DebugMode) {
            $diagContent = New-DiagnosticsPage -TreeJson $treeJson -Timestamp $timestamp
            $diagContent = $diagContent -replace "`r`n", "`n"
            [System.IO.File]::WriteAllText($script:Paths.Diagnostics, $diagContent, $script:Config.OutputEncoding)
            Write-Log "Diagnostics page: $($script:Paths.Diagnostics)" -Level "Debug"
        }
        
        # Performance summary
        $duration = (Get-Date) - $startTime
        Write-Log "Documentation generated successfully in $($duration.TotalSeconds.ToString('F2')) seconds" -Level "Success" -Force
        
        # Auto-open browser unless disabled
        if (-not $SkipBrowser.IsPresent) {
            Start-Process $script:Paths.Output
        }
        
    } catch {
        Write-Log "Error generating output files: $_" -Level "Error" -Force
        throw
    }
}

# ==============================================================================
# SCRIPT ENTRY POINT
# ==============================================================================

# Clear YAML cache on script start
$script:YamlCache = @{}

# Run main function
Main
