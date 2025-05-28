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
$currentDate = Get-Date -Format "MM-ddyyyy"

# Get pyRevit version from version.txt if it exists
$versionFile = Join-Path $PSScriptRoot "..\version.txt"
$version = if (Test-Path $versionFile) { 
    Get-Content $versionFile 
} else { 
    "Unknown" 
}

# Modified path to look in JPCVega\pyRevit\extensions
$extensionsPath = Join-Path $PSScriptRoot "..\pyRevit\extensions"
if (-not (Test-Path $extensionsPath)) {
    throw "Extensions directory not found at: $extensionsPath"
}

# Get paths for each main extension
$adminPath = Join-Path $extensionsPath "JPC Admin.extension"
$vegaPath = Join-Path $extensionsPath "JPC Vega.extension"
$configPath = Join-Path $extensionsPath "JPC Config.extension"

if (-not (Test-Path $adminPath)) { throw "JPC Admin.extension not found at: $adminPath" }
if (-not (Test-Path $vegaPath)) { throw "JPC Vega.extension not found at: $vegaPath" }
if (-not (Test-Path $configPath)) { throw "JPC Config.extension not found at: $configPath" }

# Ensure UTF-8 encoding without BOM
$Utf8NoBomEncoding = New-Object System.Text.UTF8Encoding $False

# Build the tree-data.json structure
$treeData = @()
foreach ($extPath in @($adminPath, $vegaPath, $configPath)) {
    $extName = (Split-Path $extPath -Leaf) -replace '\.extension$',''
    # Get extension title from bundle.yaml if available
    $extTitle = $extName
    $extBundlePath = Join-Path $extPath "bundle.yaml"
    if (Test-Path $extBundlePath) {
        $extYamlInfo = Get-YamlDescription -FolderPath $extPath
        if ($extYamlInfo.Title) {
            $extTitle = $extYamlInfo.Title
        }
        # Note: Description for the root extension node could also be added here if desired
    }

    $treeObj = [ordered]@{
        type = 'extension'
        title = $extTitle # Use title from YAML if available
        # Pass $PSScriptRoot to Get-TreeData for correct icon path resolution
        children = @(Get-TreeData -Path $extPath -Type 'extension' -PSScriptRootPath $PSScriptRoot) 
    }
    $treeData += $treeObj
}

# Output tree-data.json
$treeJson = $treeData | ConvertTo-Json -Depth 20
# Still save the JSON file for reference, but we'll also embed it in the HTML
$treeJsonPath = Join-Path $PSScriptRoot 'tree-data.json'
[System.IO.File]::WriteAllText($treeJsonPath, $treeJson, $Utf8NoBomEncoding)

$html = @"
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>JPC Extensions Documentation</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="stylesheet" type="text/css" href="style.css">
    <style>
        /* Styles for vertical tab layout - kept as they are page-specific */
        .vertical-tabs {
            display: flex;
            height: 100%;
        }
        .vertical-tab-list {
            min-width: 220px; /* Increased from 180px to 220px as requested */
            background: var(--color-quaternary); /* Updated to use CSS variable */
            border-radius: 12px 0 0 12px;
            padding: 0;
            margin: 0;
            list-style: none;
            display: flex;
            flex-direction: column;
            gap: 0;
        }
        .vertical-tab-list li {
            margin: 0;
            border-bottom: var(--border-width) solid var(--color-background);
            position: relative;
        }
        .vertical-tab-list a {
            display: flex;
            align-items: center;
            justify-content: flex-end; /* Right-aligned text like LCARS */
            padding: 18px 24px;
            color: var(--color-background); /* Updated for dark text on light background */
            text-decoration: none;
            font-size: 1.2em;
            font-weight: var(--font-bold);
            border-left: 4px solid transparent;
            transition: background var(--transition-fast), border-color var(--transition-fast);
        }
        .vertical-tab-list li a {
            background-color: var(--color-tertiary-hover); /* Light background for better contrast */
        }
        .vertical-tab-list a.active, .vertical-tab-list a:focus {
            background-color: var(--tab-highlight); /* Use tab highlight variable */
            border-left: 4px solid var(--tab-active-border); /* Replaced african-violet */
            color: var(--color-text-dark); /* Dark text on highlighted tab */
            transform: translateX(4px);
        }
        .vertical-tab-list a:hover:not(.active) {
            background-color: var(--color-secondary-hover);
            color: var(--color-text-dark); /* Dark text on hover for legibility */
            transform: translateX(2px);
        }
        .vertical-tab-content {
            flex: 1;
            padding: 32px 32px 32px 48px;
            background: var(--color-background);
            border-radius: 0 12px 12px 0;
            min-height: 600px;
        }
        @media (max-width: 900px) {
            .vertical-tabs { flex-direction: column; }
            .vertical-tab-list { flex-direction: row; border-radius: 12px 12px 0 0; }
            .vertical-tab-content { border-radius: 0 0 12px 12px; padding: 24px; }
        }

        /* Redesigned header section */
        .header-frame {
            display: flex;
            margin-bottom: 20px;
            position: relative;
        }
        
        .left-panel {
            background: var(--color-tertiary);
            border-radius: 0 20px 20px 0;
            padding: 10px 20px;
            min-width: 160px;
            z-index: 2;
        }
        
        .panel-1, .panel-2 {
            color: var(--color-text-dark);
            font-weight: var(--font-bold);
            margin: 4px 0;
        }
        
        .hop {
            color: var(--color-danger-bright);
            margin-left: 5px;
        }
        
        .right-panel {
            background: var(--color-primary);
            border-radius: 0 20px 20px 0;
            flex-grow: 1;
            position: relative;
            margin-left: -20px;
            padding-left: 30px;
        }
        
        .banner {
            color: var(--color-text);
            font-size: 36pt;
            padding: 10px 20px;
            position: relative;
            z-index: 3;
            background: var(--color-background);
            display: inline-block;
            margin-left: 20px;
            border-radius: 8px;
        }
        
        .data-cascade-button-group {
            position: absolute;
            right: 20px;
            bottom: 10px;
        }
        
        .bar-panel {
            display: flex;
            gap: 6px;
        }
        
        .bar-panel div {
            width: 15px;
            height: 30px;
            background: var(--color-danger-bright);
        }
        
        .bar-panel div:nth-child(even) {
            height: 15px;
            align-self: flex-end;
        }
        
        /* Debug styles to help troubleshoot layout issues */
        .debug-outline {
            border: 2px dashed red !important;
        }
        .debug-outline .tree {
            border: 2px dashed yellow !important; 
        }
        
        /* Ensure text visibility on dark backgrounds */
        body {
            color: var(--color-text); /* Using CSS variable */
        }
        
        /* Tree specific visibility improvements */
        .tree {
            color: var(--color-text); /* Using CSS variable */
        }
        
        /* Improved layout to ensure titles and descriptions appear next to icons */
        .tree .item-content {
            display: flex;
            align-items: center; /* Center items vertically */
            padding: 5px;
            margin: 2px 0;
        }
        
        /* Fixed icon size - increased from 32px to 64px */
        .tree .icon, .tree .icon-placeholder {
            width: 64px;
            height: 64px;
            min-width: 64px; /* Prevent icon from shrinking */
            margin-right: 10px; /* Space between icon and text */
            display: block;
            object-fit: contain; /* Maintain aspect ratio */
        }
        
        /* Superscript styling for node type indicators */
        .tree .type-indicator {
            font-size: 0.6em;
            vertical-align: super;
            color: rgba(255,255,255,0.6);
            margin-left: 5px;
            font-weight: normal;
            text-transform: uppercase;
        }
        
        /* Text content container */
        .tree .text-content {
            display: flex;
            flex-direction: column;
            flex: 1; /* Take remaining space */
        }

        /* Critical fix for tree visibility - make expanded items visible */
        .tree li.expanded > ul {
            display: block !important; /* Show children of expanded nodes */
        }
        
        /* Ensure tree items are properly hidden by default */
        .tree li ul {
            display: none !important; /* Hide all child lists by default */
        }
        
        /* Add visual cues for expandable items */
        .tree li.has-children > .item-content::before {
            content: "+";
            display: inline-block;
            width: 16px;
            text-align: center;
            margin-right: 5px;
            color: var(--color-tertiary-hover);
        }
        
        .tree li.has-children.expanded > .item-content::before {
            content: "-";
        }
        
        /* Ensure item type colors have enough contrast and consistent font colors */
        .item-extension, .tree li.item-extension { color: var(--color-extension); }
        .tree li.item-extension .title { color: var(--color-extension); }
        
        .item-tab, .tree li.item-tab { color: var(--color-tab); }
        .tree li.item-tab .title { color: var(--color-tab); }
        
        .item-panel, .tree li.item-panel { color: var(--color-panel); }
        .tree li.item-panel .title { color: var(--color-panel); }
        
        .item-pushbutton, .tree li.item-pushbutton { color: var(--color-pushbutton); }
        .tree li.item-pushbutton .title { color: var(--color-pushbutton); }
        
        .item-smartbutton, .tree li.item-smartbutton { color: var(--color-smartbutton); }
        .tree li.item-smartbutton .title { color: var(--color-smartbutton); }
        
        .item-pulldown, .tree li.item-pulldown { color: var(--color-pulldown); }
        .tree li.item-pulldown .title { color: var(--color-pulldown); }
        
        .item-stack, .tree li.item-stack { color: var(--color-stack); }
        .tree li.item-stack .title { color: var(--color-stack); }
        
        /* Empty and error messages */
        .tree .empty, .tree .error, .tree .loading {
            color: var(--color-red-alert); /* Using CSS variable */
            font-style: italic;
        }
    </style>
</head>
<body>
    <!-- Modify the HTML structure to ensure IDs are very explicit -->
    <section class="wrap-standard">
        <div class="header-frame">
            <div class="left-panel">
                <div class="panel-1">Revit<span class="hop">2022</span></div>
                <div class="panel-2">$($currentDate.Substring(0,2))<span class="hop">-$($currentDate.Substring(3))</span></div>
            </div>
            <div class="right-panel">
                <div class="banner">JPCVega | USER GUIDE</div>
                <div class="data-cascade-button-group">
                    <div class="bar-panel">
                        <div></div>
                        <div></div>
                        <div></div>
                        <div></div>
                        <div></div>
                    </div>
                </div>
            </div>
        </div>
        
        <!-- Force structure with explicit IDs -->
        <div class="wrap vertical-tabs">
            <ul class="vertical-tab-list">
                <li><a href="#jpc-admin-tab" class="active" onclick="showTab(event, 'jpc-admin-tab')">JPC Admin</a></li>
                <li><a href="#jpc-vega-tab" onclick="showTab(event, 'jpc-vega-tab')">JPC Vega</a></li>
                <li><a href="#jpc-config-tab" onclick="showTab(event, 'jpc-config-tab')">JPC Config</a></li>
            </ul>
            <div class="vertical-tab-content">
                <div id="jpc-admin-tab" class="tab-pane" style="display:block;">
                    <h1>JPC Admin</h1>
                    <ul id="jpc-admin-tree" class="tree"></ul>
                </div>
                <div id="jpc-vega-tab" class="tab-pane" style="display:none;">
                    <h1>JPC Vega</h1>
                    <ul id="jpc-vega-tree" class="tree"></ul>
                </div>
                <div id="jpc-config-tab" class="tab-pane" style="display:none;">
                    <h1>JPC Config</h1>
                    <ul id="jpc-config-tree" class="tree"></ul>
                </div>
            </div>
        </div>
        
        <footer>
            <p>Generated for pyRevit version: $version</p>
            <p>Installation Path: $((Resolve-Path -LiteralPath $extensionsPath).ProviderPath)</p>
            <p>Generated on: $(Get-Date -Format "yyyy-MM-dd HH:mm:ss")</p>
        </footer>
    </section>
    
    <!-- Embed tree data directly to avoid CORS issues when loading local files -->
    <script>
    // Tree data embedded directly to avoid CORS issues with fetch()
    const treeData = $treeJson;
    
    // Vertical tab switching logic
    function showTab(e, tabId) {
        e.preventDefault();
        console.log('Switching to tab:', tabId);
        document.querySelectorAll('.vertical-tab-list a').forEach(a => a.classList.remove('active'));
        e.target.classList.add('active');
        document.querySelectorAll('.tab-pane').forEach(pane => pane.style.display = 'none');
        const tabEl = document.getElementById(tabId);
        if (tabEl) {
            tabEl.style.display = 'block';
            console.log('Tab display set to block:', tabId);
        } else {
            console.error('Tab element not found:', tabId);
        }
    }

    // Tree rendering logic
    function createTreeItem(node) {
        const li = document.createElement('li');
        li.classList.add('item-' + node.type); // Add type-specific class e.g. item-panel

        if (node.children && node.children.length) {
            li.classList.add('has-children');
        }

        const div = document.createElement('div');
        div.className = 'item-content';

        // Icon
        if (node.icon && node.icon.trim() !== "") {
            const img = document.createElement('img');
            img.src = node.icon;
            img.className = 'icon';
            img.alt = node.type + ' icon';
            img.onerror = function() { 
                const placeholder = document.createElement('div');
                placeholder.className = 'icon-placeholder icon';
                placeholder.style.width = '64px';
                placeholder.style.height = '64px';
                placeholder.style.visibility = 'hidden';
                if(this.parentNode) { this.parentNode.replaceChild(placeholder, this); }
            };
            div.appendChild(img);
        } else {
            const placeholder = document.createElement('div');
            placeholder.className = 'icon-placeholder icon';
            placeholder.style.width = '64px';
            placeholder.style.height = '64px';
            placeholder.style.visibility = 'hidden';
            div.appendChild(placeholder);
        }
        
        const textContentDiv = document.createElement('div');
        textContentDiv.className = 'text-content';

        // Title
        const spanTitle = document.createElement('span');
        spanTitle.className = 'title';
        spanTitle.textContent = node.title || 'Untitled';
        
        // Add superscript indicators for major heading types
        const majorTypes = ['extension', 'tab', 'panel', 'pulldown', 'pushbutton', 'smartbutton']; // Added 'panel' as requested
        if (majorTypes.includes(node.type)) {
            const typeIndicator = document.createElement('span');
            typeIndicator.className = 'type-indicator';
            typeIndicator.textContent = node.type;
            spanTitle.appendChild(typeIndicator);
        }
        
        textContentDiv.appendChild(spanTitle);

        // Description (if present and not empty)
        if (node.description && node.description.trim() !== "") {
            const spanDesc = document.createElement('span');
            spanDesc.className = 'description';
            spanDesc.textContent = node.description;
            textContentDiv.appendChild(spanDesc);
        }
        div.appendChild(textContentDiv);
        li.appendChild(div);

        // Children
        if (node.children && node.children.length) {
            const ul = document.createElement('ul');
            node.children.forEach(child => ul.appendChild(createTreeItem(child)));
            li.appendChild(ul);
            
            // Collapsible logic with better click handling
            div.style.cursor = 'pointer';
            div.addEventListener('click', function(e) {
                // Check if clicked on a link or button element
                let targetElement = e.target;
                let isInteractive = false;
                while(targetElement && targetElement !== div) {
                    if (targetElement.tagName === 'A' || targetElement.tagName === 'BUTTON') {
                        isInteractive = true;
                        break;
                    }
                    targetElement = targetElement.parentNode;
                }

                // Only handle click if not on interactive element
                if (!isInteractive) {
                    e.stopPropagation(); // Prevent bubbling to parent items
                    li.classList.toggle('expanded'); // Simplified toggle
                    
                    // Log for debugging
                    console.log('Toggled node:', node.title, 'Expanded:', li.classList.contains('expanded'));
                }
            });
        }
        return li;
    }

    // Wait for DOM to be fully loaded before touching the DOM
    document.addEventListener('DOMContentLoaded', function() {
        console.log('DOM loaded, processing tree data...');
        
        // Log all elements with IDs for debugging
        const allElementsWithId = document.querySelectorAll('[id]');
        console.log('All elements with IDs:', Array.from(allElementsWithId).map(el => '#' + el.id));
        
        // Use direct ID selectors for tree containers
        let treeContainers = {
            'jpc-admin': document.getElementById('jpc-admin-tree'),
            'jpc-vega': document.getElementById('jpc-vega-tree'),
            'jpc-config': document.getElementById('jpc-config-tree')
        };
        
        console.log('Container elements found by ID:', 
            Object.entries(treeContainers).map(([id, el]) => id + ': ' + (el ? 'YES' : 'NO'))
        );
        
        // Process the embedded tree data with the updated containers
        try {
            if (!treeData || !Array.isArray(treeData) || treeData.length === 0) {
                throw new Error('Tree data is empty or invalid');
            }
            
            treeData.forEach((ext, i) => {
                const tabId = ['jpc-admin', 'jpc-vega', 'jpc-config'][i];
                if (!tabId) return; // Skip if we have more data than tabs
                
                const treeRoot = treeContainers[tabId];
                if (!treeRoot) {
                    console.error('Tree container for ' + tabId + ' not found');
                    return; // Skip this iteration
                }
                
                // Clear loading message
                treeRoot.innerHTML = '';
                
                // Add extension type class to the root ul
                treeRoot.classList.add('item-' + ext.type + '-root');
                
                if (ext.children && ext.children.length) {
                    console.log('Rendering ' + ext.children.length + ' child nodes for ' + tabId);
                    ext.children.forEach(child => treeRoot.appendChild(createTreeItem(child)));
                } else {
                    treeRoot.innerHTML = '<li class="empty">No items found</li>';
                    console.log('No children for ' + tabId);
                }
            });
            
            // Expand first level nodes automatically for better UX
            document.querySelectorAll('.tree > li').forEach(node => {
                node.classList.add('expanded');
            });
            
            console.log('Tree rendering completed successfully');
        } catch (error) {
            console.error('Error processing tree data:', error);
            Object.values(treeContainers).filter(Boolean).forEach(container => {
                container.innerHTML = '<li class="error">Error processing data: ' + error.message + '</li>';
            });
        }
    });
    </script>

    <!-- Add global error handler to catch JavaScript syntax errors -->
    <script>
    window.addEventListener('error', function(e) {
        console.error('JavaScript error:', e.error);
        alert('JavaScript error: ' + e.error.message + '\nSee console for details');
    });
    </script>
</body>
</html>
"@
# Save the HTML file with UTF-8 encoding without BOM
$outputPath = Join-Path $PSScriptRoot "directories.html"
[System.IO.File]::WriteAllText($outputPath, $html, $Utf8NoBomEncoding)
Write-Host "Documentation generated at: $outputPath"

# Open the generated file in the default browser
Start-Process $outputPath