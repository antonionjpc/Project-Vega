function Get-DirectoryStructure {
    param (
        [string]$Path,
        [int]$Level = 0,
        [string]$CurrentExtension = "",
        [string]$CurrentPanel = "",
        [string]$CurrentTab = "",
        [switch]$HorizontalTopLevel
    )
    $items = Get-ChildItem -Path $Path | Sort-Object {
        $priority = switch -Regex ($_.Name) {
            '\.extension$' { 1; break }
            '\.tab$' { 2; break }
            '\.panel$' { 3; break }
            '\.stack$' { 4; break }
            '\.pulldown$' { 5; break }
            '\.pushbutton$|\.smartbutton$' { 6; break }
            default { 99 }
        }
        "$priority$($_.Name)"
    }
    $html = ""
    foreach ($item in $items) {
        $indent = "    " * $Level
        if ($item.PSIsContainer -and ($item.Name -match '\.(extension|tab|panel|pushbutton|smartbutton|pulldown|stack)$')) {
            $iconPath = Join-Path $item.FullName "icon.png"
            $hasIcon = Test-Path $iconPath
            $hasChildren = (Get-ChildItem -Path $item.FullName -Directory).Count -gt 0
            $bundlePath = Join-Path $item.FullName "bundle.yaml"
            $yamlInfo = if (Test-Path $bundlePath) {
                Get-YamlDescription -FolderPath $item.FullName
            } else {
                @{ Title = ""; Description = "" }
            }
            $itemClass = switch -Regex ($item.Name) {
                '\.extension$' { 'item-extension'; break }
                '\.tab$' { 'item-tab'; break }
                '\.panel$' { 'item-panel'; break }
                '\.pushbutton$' { 'item-pushbutton'; break }
                '\.smartbutton$' { 'item-smartbutton'; break }
                '\.pulldown$' { 'item-pulldown'; break }
                '\.stack$' { 'item-stack'; break }
                default { 'item-default' }
            }
            # Only output .tab as top-level for horizontal nav
            if ($HorizontalTopLevel -and $Level -eq 0 -and $item.Name -match '\.tab$') {
                $html += '<li class="' + $itemClass + ($(if ($hasChildren) { ' has-children' } else { '' })) + '">' 
                $html += '<div class="item-content">'
                if ($hasIcon) {
                    $relativeIconPath = $iconPath.Replace($PSScriptRoot, "..").Replace("\", "/")
                    $html += '<img src="' + $relativeIconPath + '" class="icon" alt="icon" style="width:64px;height:64px;" />'
                }
                $displayName = $item.Name -replace '\.(extension|tab|panel|pushbutton|smartbutton|pulldown|stack)$', ''
                if ($yamlInfo.Title) {
                    $html += '<span class="title">' + $yamlInfo.Title + '</span>'
                    if ($yamlInfo.Description) {
                        $html += '<span class="description">' + $yamlInfo.Description + '</span>'
                    }
                } else {
                    $html += '<span>' + $displayName + '</span>'
                }
                $html += '</div>'
                if ($hasChildren) {
                    $html += '<ul>'
                    $html += Get-DirectoryStructure -Path $item.FullName -Level ($Level + 1)
                    $html += '</ul>'
                }
                $html += '</li>'
            } elseif (-not $HorizontalTopLevel -or $Level -gt 0) {
                $html += $indent + '<li class="' + $itemClass + ($(if ($hasChildren) { ' has-children' } else { '' })) + '">' 
                $html += '<div class="item-content">'
                if ($hasIcon) {
                    $relativeIconPath = $iconPath.Replace($PSScriptRoot, "..").Replace("\", "/")
                    $html += '<img src="' + $relativeIconPath + '" class="icon" alt="icon" style="width:64px;height:64px;" />'
                }
                $displayName = $item.Name -replace '\.(extension|tab|panel|pushbutton|smartbutton|pulldown|stack)$', ''
                if ($yamlInfo.Title) {
                    $html += '<span class="title">' + $yamlInfo.Title + '</span>'
                    if ($yamlInfo.Description) {
                        $html += '<span class="description">' + $yamlInfo.Description + '</span>'
                    }
                } else {
                    $html += '<span>' + $displayName + '</span>'
                }
                $html += '</div>'
                if ($hasChildren) {
                    $html += "`n" + $indent + '<ul>' + "`n"
                    $html += Get-DirectoryStructure -Path $item.FullName -Level ($Level + 1)
                    $html += $indent + '</ul>'
                }
                $html += '</li>`n'
            }
        }
    }
    return $html
}

function Get-YamlDescription {
    param (
        [string]$FolderPath
    )

    $bundleYaml = Join-Path $FolderPath "bundle.yaml"
    if (Test-Path $bundleYaml) {
        try {
            $yamlContent = Get-Content $bundleYaml -Raw
            $title = ""
            $description = ""

            # Match block or single-line title (en_us or en)
            if ($yamlContent -match '(?ms)^title:\s*(?:\r?\n\s*(?:en_us|en):\s*(?:[>|]-)?\s*\r?\n((?:\s+[^\r\n]+\r?\n?)+))|^title:\s*(?:en_us|en):\s*([^\r\n]+)') {
                if ($matches[1]) {
                    $title = ($matches[1] -split '\r?\n' | ForEach-Object { $_.Trim() } | Where-Object { $_ }) -join ' '
                } elseif ($matches[2]) {
                    $title = $matches[2].Trim()
                }
            }

            # Match block or single-line tooltip (en_us or en)
            $tooltipText = ""
            if ($yamlContent -match '(?ms)^tooltip:\s*(?:\r?\n\s*(?:en_us|en):\s*(?:[>|]-)?\s*\r?\n((?:\s+[^\r\n]+\r?\n?)+))|^tooltip:\s*(?:en_us|en):\s*([^\r\n]+)') {
                if ($matches[1]) {
                    $tooltipText = ($matches[1] -split '\r?\n' | ForEach-Object { $_.Trim() } | Where-Object { $_ }) -join ' '
                } elseif ($matches[2]) {
                    $tooltipText = $matches[2].Trim()
                }
            }

            # Only use tooltip as description if different from title
            $normTitle = ($title -replace '\s+', ' ').Trim().ToLower()
            $normTooltip = ($tooltipText -replace '\s+', ' ').Trim().ToLower()
            if ($normTooltip -and $normTooltip -ne $normTitle) {
                $description = $tooltipText
            }

            # Fallback: description field
            if (-not $description -and $yamlContent -match '(?ms)^description:\s*(?:\r?\n\s*(?:en_us|en):\s*(?:[>|]-)?\s*\r?\n((?:\s+[^\r\n]+\r?\n?)+))|^description:\s*(?:en_us|en):\s*([^\r\n]+)') {
                if ($matches[1]) {
                    $descText = ($matches[1] -split '\r?\n' | ForEach-Object { $_.Trim() } | Where-Object { $_ }) -join ' '
                } elseif ($matches[2]) {
                    $descText = $matches[2].Trim()
                }
                $normDesc = ($descText -replace '\s+', ' ').Trim().ToLower()
                if ($normDesc -ne $normTitle) {
                    $description = $descText
                }
            }

            if ($title -or $description) {
                return @{
                    Title = $title
                    Description = $description
                }
            }
        } catch {
            Write-Warning "Could not read bundle.yaml in $FolderPath"
        }
    }
    return @{
        Title = ""
        Description = ""
    }
}

function Get-TreeData {
    param (
        [string]$Path,
        [string]$Type = "extension",
        [string]$PSScriptRootPath # Added parameter
    )
    $items = Get-ChildItem -Path $Path | Sort-Object {
        $priority = switch -Regex ($_.Name) {
            '\.tab$' { 1; break }
            '\.panel$' { 2; break }
            '\.pulldown$' { 3; break }
            '\.stack$' { 4; break }
            '\.pushbutton$|\.smartbutton$' { 5; break }
            default { 99 }
        }
        "$priority$($_.Name)"
    }
    $children = @()
    foreach ($item in $items) {
        if ($item.PSIsContainer -and ($item.Name -match '\.(tab|panel|pulldown|stack|pushbutton|smartbutton)$')) {
            $itemType = switch -Regex ($item.Name) {
                '\.tab$' { 'tab'; break }
                '\.panel$' { 'panel'; break }
                '\.pulldown$' { 'pulldown'; break }
                '\.stack$' { 'stack'; break }
                '\.pushbutton$' { 'pushbutton'; break }
                '\.smartbutton$' { 'smartbutton'; break }
                default { 'unknown' }
            }
            
            $defaultTitle = $item.Name -replace '\.(tab|panel|pulldown|stack|pushbutton|smartbutton)$', ''
            $itemTitle = $defaultTitle
            $itemDescription = ""
            $itemIconSrc = ""

            $bundlePath = Join-Path $item.FullName "bundle.yaml"
            if (Test-Path $bundlePath) {
                $yamlInfo = Get-YamlDescription -FolderPath $item.FullName
                if ($yamlInfo.Title) {
                    $itemTitle = $yamlInfo.Title
                }
                if ($yamlInfo.Description) {
                    $itemDescription = $yamlInfo.Description
                }
            }

            $iconPath = Join-Path $item.FullName "icon.png"
            if (Test-Path $iconPath) {
                # Ensure $PSScriptRootPath is available. If called initially, it should be $PSScriptRoot
                if ($PSScriptRootPath) {
                    $itemIconSrc = $iconPath.Replace($PSScriptRootPath, "..").Replace("\", "/")
                } else {
                    # Fallback or warning if PSScriptRootPath is not passed, though it should be.
                    # This relative path might be incorrect if PSScriptRootPath is not contextually correct.
                    $itemIconSrc = "icon.png" # This would be relative to the item's own folder if not processed.
                }
            }

            $child = [ordered]@{
                type = $itemType
                title = $itemTitle
                description = $itemDescription
                icon = $itemIconSrc
                children = @(Get-TreeData -Path $item.FullName -Type $itemType -PSScriptRootPath $PSScriptRootPath) # Pass PSScriptRootPath recursively
            }
            $children += $child
        }
    }
    return $children
}

# Get current date in MM-DDYYYY format
$currentDate = Get-Date -Format "MM-dd-yyyy"

# Create an improved HTML output that avoids string parsing issues
$html = @"
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>JPC Extensions Documentation</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="stylesheet" type="text/css" href="style.css">
    <style>
        /* Basic styles */
        body { 
            font-family: Arial, sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background: #222;
            color: #eee;
        }
        .header { 
            background: #444;
            padding: 20px;
            margin-bottom: 20px;
            border-radius: 5px;
        }
        .title { 
            font-size: 24px;
            font-weight: bold;
            margin-bottom: 10px;
        }
        .date-info { 
            font-size: 14px;
            color: #aaa;
        }
        .tab-container { 
            display: flex;
            margin-bottom: 20px;
        }
        .tab-buttons { 
            display: flex;
            gap: 5px;
        }
        .tab-button {
            padding: 10px 15px;
            background: #444;
            border: none;
            color: #eee;
            cursor: pointer;
        }
        .tab-button.active {
            background: #f37052;
            color: #000;
        }
        .tab-content {
            display: none;
            padding: 20px;
            background: #333;
        }
        .tab-content.active {
            display: block;
        }
        .tree-container {
            padding: 10px;
        }
        .extension-title {
            font-size: 20px;
            margin-bottom: 15px;
            color: #f37052;
        }
        .tree-list {
            list-style-type: none;
            padding-left: 15px;
        }
        .tree-item {
            margin: 5px 0;
            padding: 5px;
            background: #444;
        }
        .tree-item-header {
            display: flex;
            align-items: center;
            cursor: pointer;
        }
        .tree-title {
            margin-left: 10px;
        }
        .tree-description {
            font-size: 14px;
            color: #aaa;
            margin-left: 20px;
        }
        .children {
            display: none;
            padding-left: 20px;
        }
        .tree-item.expanded > .children {
            display: block;
        }
        footer {
            margin-top: 30px;
            padding-top: 10px;
            border-top: 1px solid #444;
            font-size: 12px;
            color: #888;
        }
    </style>
</head>
<body>
    <div class="header">
        <div class="title">JPC Extensions Documentation</div>
        <div class="date-info">Generated on: $(Get-Date -Format "yyyy-MM-dd HH:mm:ss")</div>
    </div>

    <div class="tab-container">
        <div class="tab-buttons">
            <button class="tab-button active" data-tab="jpc-admin">JPC Admin</button>
            <button class="tab-button" data-tab="jpc-vega">JPC Vega</button>
            <button class="tab-button" data-tab="jpc-config">JPC Config</button>
        </div>
    </div>

    <div id="jpc-admin" class="tab-content active">
        <div class="extension-title">JPC Admin Extension</div>
        <div id="jpc-admin-tree" class="tree-container"></div>
    </div>

    <div id="jpc-vega" class="tab-content">
        <div class="extension-title">JPC Vega Extension</div>
        <div id="jpc-vega-tree" class="tree-container"></div>
    </div>

    <div id="jpc-config" class="tab-content">
        <div class="extension-title">JPC Config Extension</div>
        <div id="jpc-config-tree" class="tree-container"></div>
    </div>

    <footer>
        <p>Generated for pyRevit version: $versionDisplay</p>
        <p>Installation Path: $extensionPathDisplay</p>
    </footer>

    <script id="tree-data" type="application/json">
$treeJson
    </script>

    <script>
    document.addEventListener('DOMContentLoaded', function() {
        // Set up tab switching
        const tabButtons = document.querySelectorAll('.tab-button');
        const tabContents = document.querySelectorAll('.tab-content');

        tabButtons.forEach(button => {
            button.addEventListener('click', function() {
                const tabId = this.getAttribute('data-tab');
                
                // Deactivate all tabs
                tabButtons.forEach(btn => btn.classList.remove('active'));
                tabContents.forEach(content => content.classList.remove('active'));
                
                // Activate selected tab
                this.classList.add('active');
                document.getElementById(tabId).classList.add('active');
            });
        });

        // Load and process tree data
        let treeData;
        try {
            const jsonElement = document.getElementById('tree-data');
            if (!jsonElement) {
                console.error('JSON container not found');
                return;
            }
            
            const jsonText = jsonElement.textContent.trim();
            console.log('JSON data length:', jsonText.length);
            
            if (!jsonText) {
                console.error('JSON data is empty');
                treeData = [
                    { type: 'extension', title: 'JPC Admin', children: [] },
                    { type: 'extension', title: 'JPC Vega', children: [] },
                    { type: 'extension', title: 'JPC Config', children: [] }
                ];
            } else {
                treeData = JSON.parse(jsonText);
                console.log('Tree data loaded successfully');
            }
        } catch (error) {
            console.error('Error loading tree data:', error);
            treeData = [
                { type: 'extension', title: 'JPC Admin', children: [] },
                { type: 'extension', title: 'JPC Vega', children: [] },
                { type: 'extension', title: 'JPC Config', children: [] }
            ];
        }

        // Render tree data for each extension
        const extensionIds = ['jpc-admin', 'jpc-vega', 'jpc-config'];
        
        extensionIds.forEach((id, index) => {
            const treeContainer = document.getElementById(id + '-tree');
            if (!treeContainer) {
                console.error('Container not found for', id);
                return;
            }
            
            const extension = treeData[index];
            if (!extension) {
                console.error('No data for extension', id);
                treeContainer.innerHTML = '<div>No data available</div>';
                return;
            }
            
            if (!extension.children || extension.children.length === 0) {
                treeContainer.innerHTML = '<div>No items found in this extension</div>';
                return;
            }
            
            const treeList = document.createElement('ul');
            treeList.className = 'tree-list';
            extension.children.forEach(child => {
                treeList.appendChild(renderTreeItem(child));
            });
            treeContainer.appendChild(treeList);
        });

        // Function to render a tree item with its children
        function renderTreeItem(item) {
            const li = document.createElement('li');
            li.className = 'tree-item';
            
            const header = document.createElement('div');
            header.className = 'tree-item-header';
            
            if (item.icon) {
                const img = document.createElement('img');
                img.src = item.icon;
                img.className = 'tree-icon';
                img.width = 20;
                img.height = 20;
                header.appendChild(img);
            }
            
            const title = document.createElement('div');
            title.className = 'tree-title';
            title.textContent = item.title || 'Untitled';
            header.appendChild(title);
            
            li.appendChild(header);
            
            if (item.description) {
                const desc = document.createElement('div');
                desc.className = 'tree-description';
                desc.textContent = item.description;
                li.appendChild(desc);
            }
            
            // Add children if any
            if (item.children && item.children.length > 0) {
                const childrenContainer = document.createElement('div');
                childrenContainer.className = 'children';
                
                const childList = document.createElement('ul');
                childList.className = 'tree-list';
                
                item.children.forEach(child => {
                    childList.appendChild(renderTreeItem(child));
                });
                
                childrenContainer.appendChild(childList);
                li.appendChild(childrenContainer);
                
                // Toggle expansion on click
                header.addEventListener('click', function() {
                    li.classList.toggle('expanded');
                });
            }
            
            return li;
        }
    });
    </script>
</body>
</html>
"@

# Modified path to look in JPCVega\pyRevit\extensions
$extensionsPath = Join-Path $PSScriptRoot "..\pyRevit\extensions"

# Add better error handling with default values
$extensionPathDisplay = "Not Found"
$versionDisplay = "Unknown"

# Get pyRevit version from version.txt if it exists
$versionFile = Join-Path $PSScriptRoot "..\version.txt"
if (Test-Path $versionFile) { 
    $versionDisplay = Get-Content $versionFile 
}

# Ensure the extensions path exists or provide a fallback
if (Test-Path $extensionsPath) {
    try {
        $extensionPathDisplay = (Resolve-Path -LiteralPath $extensionsPath).ProviderPath
        Write-Host "Extensions path resolved to: $extensionPathDisplay"
    } catch {
        Write-Warning "Could not resolve extensions path: $_"
        $extensionPathDisplay = $extensionsPath
    }
    
    # Get paths for each main extension
    $adminPath = Join-Path $extensionsPath "JPC Admin.extension"
    $vegaPath = Join-Path $extensionsPath "JPC Vega.extension"
    $configPath = Join-Path $extensionsPath "JPC Config.extension"

    Write-Host "Looking for extensions at:"
    Write-Host "Admin: $adminPath - Exists: $(Test-Path $adminPath)"
    Write-Host "Vega: $vegaPath - Exists: $(Test-Path $vegaPath)"
    Write-Host "Config: $configPath - Exists: $(Test-Path $configPath)"

    $missingExtensions = @()
    if (-not (Test-Path $adminPath)) { $missingExtensions += "JPC Admin.extension" }
    if (-not (Test-Path $vegaPath)) { $missingExtensions += "JPC Vega.extension" }
    if (-not (Test-Path $configPath)) { $missingExtensions += "JPC Config.extension" }

    if ($missingExtensions.Count -gt 0) {
        Write-Warning "Missing extensions: $($missingExtensions -join ', ')"
        # Use empty data if extensions are missing
        $treeData = @()
        for ($i = 0; $i -lt 3; $i++) {
            $treeData += [ordered]@{
                type = 'extension'
                title = @('JPC Admin', 'JPC Vega', 'JPC Config')[$i]
                children = @()
            }
        }
        Write-Host "Created empty tree data for missing extensions"
    } else {
        # Build tree data for each extension
        $treeData = @()
        
        # JPC Admin extension
        try {
            Write-Host "Processing JPC Admin extension..."
            $adminChildren = @(Get-TreeData -Path $adminPath -Type "extension" -PSScriptRootPath $PSScriptRoot)
            $adminData = [ordered]@{
                type = 'extension'
                title = 'JPC Admin'
                children = $adminChildren
            }
            $treeData += $adminData
            Write-Host "JPC Admin processed with $($adminChildren.Count) children"
        } catch {
            Write-Warning "Error processing Admin extension: $_"
            $treeData += [ordered]@{type = 'extension'; title = 'JPC Admin'; children = @()}
        }
        
        # JPC Vega extension  
        try {
            Write-Host "Processing JPC Vega extension..."
            $vegaChildren = @(Get-TreeData -Path $vegaPath -Type "extension" -PSScriptRootPath $PSScriptRoot)
            $vegaData = [ordered]@{
                type = 'extension'
                title = 'JPC Vega'
                children = $vegaChildren
            }
            $treeData += $vegaData
            Write-Host "JPC Vega processed with $($vegaChildren.Count) children"
        } catch {
            Write-Warning "Error processing Vega extension: $_"
            $treeData += [ordered]@{type = 'extension'; title = 'JPC Vega'; children = @()}
        }
        
        # JPC Config extension
        try {
            Write-Host "Processing JPC Config extension..."
            $configChildren = @(Get-TreeData -Path $configPath -Type "extension" -PSScriptRootPath $PSScriptRoot)
            $configData = [ordered]@{
                type = 'extension'
                title = 'JPC Config'
                children = $configChildren
            }
            $treeData += $configData
            Write-Host "JPC Config processed with $($configChildren.Count) children"
        } catch {
            Write-Warning "Error processing Config extension: $_"
            $treeData += [ordered]@{type = 'extension'; title = 'JPC Config'; children = @()}
        }
    }
} else {
    Write-Warning "Extensions directory not found at: $extensionsPath"
    # Create empty tree data for the UI to still function
    $treeData = @()
    for ($i = 0; $i -lt 3; $i++) {
        $treeData += [ordered]@{
            type = 'extension'
            title = @('JPC Admin', 'JPC Vega', 'JPC Config')[$i]
            children = @()
        }
    }
    Write-Host "Created empty tree data since extensions directory doesn't exist"
}

# Ensure UTF-8 encoding without BOM is properly initialized
try {
    $Utf8NoBomEncoding = New-Object System.Text.UTF8Encoding $False
} catch {
    Write-Warning "Failed to create UTF8 encoding object: $_"
    # Fallback to default encoding
    $Utf8NoBomEncoding = [System.Text.Encoding]::UTF8
}

# Output tree-data.json with error handling
try {
    $treeJson = $treeData | ConvertTo-Json -Depth 20 -ErrorAction Stop
    Write-Host "Tree data converted to JSON successfully, length: $($treeJson.Length)"
    
    # Verify the JSON is valid
    if ($treeJson -eq "[]" -or $treeJson -eq "null") {
        Write-Warning "JSON conversion produced empty array or null"
        $treeJson = '[{"type":"extension","title":"JPC Admin","children":[]},{"type":"extension","title":"JPC Vega","children":[]},{"type":"extension","title":"JPC Config","children":[]}]'
    }
} catch {
    Write-Warning "Error converting tree data to JSON: $_"
    # Create a minimal valid JSON array directly
    $treeJson = '[{"type":"extension","title":"JPC Admin","children":[]},{"type":"extension","title":"JPC Vega","children":[]},{"type":"extension","title":"JPC Config","children":[]}]'
}

# Save the JSON data to a separate file for inspection
$jsonPath = Join-Path $PSScriptRoot "tree-data.json"
try {
    [System.IO.File]::WriteAllText($jsonPath, $treeJson, $Utf8NoBomEncoding)
    Write-Host "JSON data written to: $jsonPath (Length: $($treeJson.Length))"
}
catch {
    Write-Warning "Could not write JSON to file: $_"
}

# Generate a hierarchical navigation HTML file that uses style.css
$newHtmlPath = Join-Path $PSScriptRoot "v4_JPCVega Extensions Documentation.html"
$currentDate = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

# Define the hierarchical navigation HTML content with properly escaped JavaScript template literals
$hierarchicalNavHtml = @"
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>JPC Extensions Documentation</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="stylesheet" type="text/css" href="style.css">
    <style>
        /* Basic styles */
        body { 
            font-family: Arial, sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background: #222;
            color: #eee;
        }
        .header { 
            background: #444;
            padding: 20px;
            margin-bottom: 20px;
            border-radius: 5px;
        }
        .title { 
            font-size: 24px;
            font-weight: bold;
            margin-bottom: 10px;
        }
        .date-info { 
            font-size: 14px;
            color: #aaa;
        }
        .tab-container { 
            display: flex;
            margin-bottom: 20px;
        }
        .tab-buttons { 
            display: flex;
            gap: 5px;
        }
        .tab-button {
            padding: 10px 15px;
            background: #444;
            border: none;
            color: #eee;
            cursor: pointer;
        }
        .tab-button.active {
            background: #f37052;
            color: #000;
        }
        .tab-content {
            display: none;
            padding: 20px;
            background: #333;
        }
        .tab-content.active {
            display: block;
        }
        .tree-container {
            padding: 10px;
        }
        .extension-title {
            font-size: 20px;
            margin-bottom: 15px;
            color: #f37052;
        }
        .tree-list {
            list-style-type: none;
            padding-left: 15px;
        }
        .tree-item {
            margin: 5px 0;
            padding: 5px;
            background: #444;
        }
        .tree-item-header {
            display: flex;
            align-items: center;
            cursor: pointer;
        }
        .tree-title {
            margin-left: 10px;
        }
        .tree-description {
            font-size: 14px;
            color: #aaa;
            margin-left: 20px;
        }
        .children {
            display: none;
            padding-left: 20px;
        }
        .tree-item.expanded > .children {
            display: block;
        }
        footer {
            margin-top: 30px;
            padding-top: 10px;
            border-top: 1px solid #444;
            font-size: 12px;
            color: #888;
        }
    </style>
</head>
<body>
    <div class="header">
        <div class="title">JPC Extensions Documentation</div>
        <div class="date-info">Generated on: $currentDate</div>
    </div>

    <div class="main-container">
        <!-- Left sidebar for package navigation -->
        <nav class="package-nav" id="package-nav">
            <!-- Package buttons will be generated here -->
            <div class="empty-message">Loading packages...</div>
        </nav>
        
        <!-- Main content area with flyout navigation -->
        <div class="content-area">
            <!-- Tab flyout navigation -->
            <div class="tab-flyout" id="tab-flyout">
                <div class="empty-message">Select a package to view tabs</div>
            </div>
            
            <!-- Panel flyout navigation -->
            <div class="panel-flyout" id="panel-flyout">
                <div class="empty-message">Select a tab to view panels</div>
            </div>
            
            <!-- Card display area -->
            <div class="cards-display" id="cards-display">
                <div class="empty-message">Select a panel to view items</div>
            </div>
        </div>
    </div>

    <footer>
        <p>Generated for pyRevit version: $versionDisplay | Installation Path: $extensionPathDisplay</p>
    </footer>

    <!-- Script section -->
    <script id="tree-data" type="application/json">
$treeJson
    </script>

    <script>
    document.addEventListener('DOMContentLoaded', function() {
        // Load the tree data
        let treeData;
        try {
            const jsonElement = document.getElementById('tree-data');
            if (!jsonElement) {
                console.error('JSON data container not found');
                return;
            }
            
            const jsonText = jsonElement.textContent.trim();
            if (!jsonText) {
                console.error('JSON data is empty');
                treeData = [];
            } else {
                treeData = JSON.parse(jsonText);
                console.log('Tree data loaded successfully');
            }
        } catch (error) {
            console.error('Error loading tree data:', error);
            treeData = [];
        }
        
        // Reference to DOM elements
        const packageNav = document.getElementById('package-nav');
        const tabFlyout = document.getElementById('tab-flyout');
        const panelFlyout = document.getElementById('panel-flyout');
        const cardsDisplay = document.getElementById('cards-display');
        
        // State to track current selections
        let activePackage = null;
        let activeTab = null;
        let activePanel = null;
        
        // Build package navigation
        function buildPackageNavigation() {
            // Clear previous content
            packageNav.innerHTML = '';
            
            if (!treeData || treeData.length === 0) {
                packageNav.innerHTML = '<div class="empty-message">No packages available</div>';
                return;
            }
            
            // Create package buttons
            treeData.forEach((pkg, index) => {
                const button = document.createElement('button');
                button.className = 'package-button';
                button.textContent = pkg.title || 'Package ' + (index + 1);
                button.dataset.index = index;
                
                // Click handler for package button
                button.addEventListener('click', function() {
                    // Update active states
                    document.querySelectorAll('.package-button').forEach(btn => btn.classList.remove('active'));
                    this.classList.add('active');
                    
                    // Update state
                    activePackage = parseInt(this.dataset.index);
                    activeTab = null;
                    activePanel = null;
                    
                    // Build tab flyout for this package
                    buildTabFlyout(activePackage);
                    
                    // Reset panel flyout and cards display
                    panelFlyout.innerHTML = '<div class="empty-message">Select a tab to view panels</div>';
                    cardsDisplay.innerHTML = '<div class="empty-message">Select a panel to view items</div>';
                });
                
                packageNav.appendChild(button);
            });
            
            // Activate first package by default
            if (treeData.length > 0) {
                const firstButton = packageNav.querySelector('.package-button');
                if (firstButton) {
                    firstButton.click();
                }
            }
        }
        
        // Build tab flyout for the selected package
        function buildTabFlyout(packageIndex) {
            // Clear previous content
            tabFlyout.innerHTML = '';
            
            const pkg = treeData[packageIndex];
            if (!pkg || !pkg.children || pkg.children.length === 0) {
                tabFlyout.innerHTML = '<div class="empty-message">No tabs available for this package</div>';
                return;
            }
            
            // Filter for tab type items
            const tabs = pkg.children.filter(item => item.type === 'tab');
            
            if (tabs.length === 0) {
                tabFlyout.innerHTML = '<div class="empty-message">No tabs available for this package</div>';
                return;
            }
            
            // Create tab buttons
            tabs.forEach((tab, index) => {
                const button = document.createElement('button');
                button.className = 'tab-button';
                button.textContent = tab.title || 'Tab ' + (index + 1);
                button.dataset.index = index;
                button.dataset.packageIndex = packageIndex;
                
                // Click handler for tab button
                button.addEventListener('click', function() {
                    // Update active states
                    document.querySelectorAll('.tab-button').forEach(btn => btn.classList.remove('active'));
                    this.classList.add('active');
                    
                    // Update state
                    activeTab = parseInt(this.dataset.index);
                    activePanel = null;
                    
                    // Build panel flyout for this tab
                    buildPanelFlyout(packageIndex, activeTab);
                    
                    // Reset cards display
                    cardsDisplay.innerHTML = '<div class="empty-message">Select a panel to view items</div>';
                });
                
                tabFlyout.appendChild(button);
            });
            
            // Activate first tab by default
            if (tabs.length > 0) {
                const firstButton = tabFlyout.querySelector('.tab-button');
                if (firstButton) {
                    firstButton.click();
                }
            }
        }
        
        // Build panel flyout for the selected tab
        function buildPanelFlyout(packageIndex, tabIndex) {
            // Clear previous content
            panelFlyout.innerHTML = '';
            
            const pkg = treeData[packageIndex];
            if (!pkg || !pkg.children || tabIndex >= pkg.children.length) {
                panelFlyout.innerHTML = '<div class="empty-message">No panels available for this tab</div>';
                return;
            }
            
            const tab = pkg.children.filter(item => item.type === 'tab')[tabIndex];
            if (!tab || !tab.children || tab.children.length === 0) {
                panelFlyout.innerHTML = '<div class="empty-message">No panels available for this tab</div>';
                return;
            }
            
            // Filter for panel type items
            const panels = tab.children.filter(item => item.type === 'panel');
            
            if (panels.length === 0) {
                panelFlyout.innerHTML = '<div class="empty-message">No panels available for this tab</div>';
                return;
            }
            
            // Create panel buttons
            panels.forEach((panel, index) => {
                const button = document.createElement('button');
                button.className = 'panel-button';
                button.textContent = panel.title || 'Panel ' + (index + 1);
                button.dataset.index = index;
                button.dataset.packageIndex = packageIndex;
                button.dataset.tabIndex = tabIndex;
                
                // Click handler for panel button
                button.addEventListener('click', function() {
                    // Update active states
                    document.querySelectorAll('.panel-button').forEach(btn => btn.classList.remove('active'));
                    this.classList.add('active');
                    
                    // Update state
                    activePanel = parseInt(this.dataset.index);
                    
                    // Build cards display for this panel
                    buildCardsDisplay(packageIndex, tabIndex, activePanel);
                });
                
                panelFlyout.appendChild(button);
            });
            
            // Activate first panel by default
            if (panels.length > 0) {
                const firstButton = panelFlyout.querySelector('.panel-button');
                if (firstButton) {
                    firstButton.click();
                }
            }
        }
        
        // Build cards display for the selected panel
        function buildCardsDisplay(packageIndex, tabIndex, panelIndex) {
            // Clear previous content
            cardsDisplay.innerHTML = '';
            
            const pkg = treeData[packageIndex];
            if (!pkg || !pkg.children) return;
            
            const tabs = pkg.children.filter(item => item.type === 'tab');
            if (tabIndex >= tabs.length) return;
            
            const tab = tabs[tabIndex];
            if (!tab || !tab.children) return;
            
            const panels = tab.children.filter(item => item.type === 'panel');
            if (panelIndex >= panels.length) return;
            
            const panel = panels[panelIndex];
            if (!panel || !panel.children || panel.children.length === 0) {
                cardsDisplay.innerHTML = '<div class="empty-message">No items in this panel</div>';
                return;
            }
            
            // Create cards for each item in the panel
            panel.children.forEach(item => {
                // Create card
                const card = document.createElement('div');
                card.className = 'item-card fade-in';
                
                // Create card header with icon and title
                const cardHeader = document.createElement('div');
                cardHeader.className = 'card-header';
                
                // Add icon if available
                if (item.icon) {
                    const icon = document.createElement('img');
                    icon.className = 'card-icon';
                    icon.src = item.icon;
                    icon.alt = item.title + ' icon';
                    icon.onerror = function() {
                        // Replace broken icon with placeholder
                        this.src = 'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%23aaa"%3E%3Cpath d="M12 2L2 22h20L12 2zm0 4l7 14H5l7-14z"%3E%3C/path%3E%3C/svg%3E';
                        this.style.padding = '5px';
                    };
                    cardHeader.appendChild(icon);
                } else {
                    // Add placeholder icon
                    const iconPlaceholder = document.createElement('div');
                    iconPlaceholder.className = 'card-icon';
                    iconPlaceholder.style.display = 'flex';
                    iconPlaceholder.style.alignItems = 'center';
                    iconPlaceholder.style.justifyContent = 'center';
                    iconPlaceholder.innerHTML = '<svg width="32" height="32" viewBox="0 0 24 24" fill="#aaa"><path d="M12 2L2 22h20L12 2zm0 4l7 14H5l7-14z"></path></svg>';
                    cardHeader.appendChild(iconPlaceholder);
                }
                
                // Add title
                const title = document.createElement('div');
                title.className = 'card-title';
                title.textContent = item.title || 'Untitled';
                cardHeader.appendChild(title);
                
                // Add type badge
                const typeBadge = document.createElement('div');
                typeBadge.className = 'card-type card-type-' + item.type;
                typeBadge.textContent = item.type || 'item';
                cardHeader.appendChild(typeBadge);
                
                card.appendChild(cardHeader);
                
                // Add description if available
                if (item.description) {
                    const description = document.createElement('div');
                    description.className = 'card-description';
                    description.textContent = item.description;
                    card.appendChild(description);
                }
                
                // Handle subcategories (pulldowns, stacks, etc.) recursively
                if (item.children && item.children.length > 0) {
                    // Create nested items container
                    const nestedContainer = document.createElement('div');
                    nestedContainer.className = 'nested-items';
                    
                    item.children.forEach(child => {
                        const nestedItem = document.createElement('div');
                        nestedItem.className = 'nested-item';
                        
                        // Small bullet point
                        const bullet = document.createElement('div');
                        bullet.className = 'nested-bullet';
                        nestedItem.appendChild(bullet);
                        
                        // Item title
                        const itemTitle = document.createElement('div');
                        itemTitle.className = 'nested-title';
                        itemTitle.textContent = child.title || 'Untitled';
                        nestedItem.appendChild(itemTitle);
                        
                        // Add type indicator as a small tag
                        const typeTag = document.createElement('div');
                        typeTag.className = 'nested-type';
                        typeTag.textContent = child.type || 'item';
                        nestedItem.appendChild(typeTag);
                        
                        nestedContainer.appendChild(nestedItem);
                    });
                    
                    card.appendChild(nestedContainer);
                }
                
                // Add the card to the display
                cardsDisplay.appendChild(card);
            });
        }
        
        // Initialize the navigation
        buildPackageNavigation();
    });
    </script>
</body>
</html>
"@

# Generate a debug version of the HTML with no template literals to help diagnose any issues
$debugHtmlPath = Join-Path $PSScriptRoot "debug.html"

try {
    # First try writing the HTML file
    [System.IO.File]::WriteAllText($newHtmlPath, $hierarchicalNavHtml, $Utf8NoBomEncoding)
    Write-Host "Generated hierarchical navigation HTML at: $newHtmlPath"
    
    # Log file contents size as a diagnostic
    if (Test-Path $newHtmlPath) {
        $fileInfo = Get-Item $newHtmlPath
        Write-Host "HTML file size: $($fileInfo.Length) bytes"
        
        # Open the file in the default browser
        Start-Process $newHtmlPath
        Write-Host "Web page opened in default browser"
    } else {
        Write-Warning "File was not created successfully"
    }
} catch {
    Write-Warning "Failed to create hierarchical HTML file: $_"
    
    # Create a simplified debug version to help diagnose issues
    try {
        $simpleHtml = @"
<!DOCTYPE html>
<html>
<head>
    <title>Debug Version</title>
    <style>body { font-family: Arial; padding: 20px; }</style>
</head>
<body>
    <h1>Debug Version</h1>
    <p>This is a simplified version to diagnose issues with the main HTML file.</p>
    <div id="json-data"></div>
    <script>
        document.getElementById('json-data').textContent = 'JSON data length: ' + 
            (document.getElementById('tree-data') ? document.getElementById('tree-data').textContent.length : 'No data found');
    </script>
</body>
</html>
"@
        [System.IO.File]::WriteAllText($debugHtmlPath, $simpleHtml, $Utf8NoBomEncoding)
        Write-Host "Created debug HTML at: $debugHtmlPath"
        Start-Process $debugHtmlPath
    } catch {
        Write-Warning "Failed to create debug file: $_"
    }
}

# Original HTML file is still generated for compatibility
$outputPath = Join-Path $PSScriptRoot "directories.html"
# ...existing code...