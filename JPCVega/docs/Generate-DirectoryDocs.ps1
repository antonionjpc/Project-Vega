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
        
        /* Horizontal tabs and panels navigation */
        .horizontal-navigation {
            margin: 20px 0;
        }
        
        .horizontal-tabs {
            display: flex;
            background: var(--color-primary);
            border-radius: 8px 8px 0 0;
            overflow: hidden;
        }
        
        .horizontal-tab {
            padding: 12px 20px;
            color: var(--color-text);
            background: var(--color-tertiary);
            cursor: pointer;
            font-weight: var(--font-bold);
            border-right: 2px solid var(--color-background);
            transition: background var(--transition-fast);
        }
        
        .horizontal-tab.active {
            background: var(--tab-highlight);
            color: var(--color-text-dark);
        }
        
        .horizontal-tab:hover:not(.active) {
            background: var(--color-secondary);
        }
        
        .horizontal-panels-container {
            display: none;
            background: var(--color-primary);
            padding: 10px;
            border-radius: 0 0 8px 8px;
        }
        
        .horizontal-panels-container.active {
            display: block;
        }
        
        .horizontal-panels {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
        }
        
        .panel-button {
            padding: 8px 16px;
            background: var(--color-quaternary);
            color: var(--color-text-dark);
            border-radius: var(--radius50);
            cursor: pointer;
            transition: transform var(--transition-fast), background var(--transition-fast);
            font-weight: var(--font-light);
        }
        
        .panel-button.active {
            background: var(--tab-highlight);
            color: var(--color-text-dark);
            transform: translateY(-2px);
        }
        
        /* Panel content display area */
        .panel-content-display {
            background: var(--color-primary);
            border-radius: 8px;
            margin-top: 20px;
            padding: 20px;
            min-height: 300px;
            display: none;
        }
        
        .panel-content-display.visible {
            display: block;
        }
        
        .panel-header {
            display: flex;
            align-items: center;
            margin-bottom: 15px;
            border-bottom: 2px solid var(--color-quaternary);
            padding-bottom: 10px;
        }
        
        .panel-icon {
            width: 48px;
            height: 48px;
            margin-right: 15px;
            object-fit: contain;
        }
        
        .panel-header h2 {
            margin: 0;
            color: var(--color-tertiary-hover);
        }
        
        .panel-description {
            margin-bottom: 20px;
            color: var(--color-text);
            font-style: italic;
        }
        
        .panel-children {
            display: flex;
            flex-direction: column;
            gap: 20px;
        }
        
        .panel-section h3.section-title {
            color: var(--color-tertiary-hover);
            margin-bottom: 10px;
            font-size: 1.2em;
            text-transform: capitalize;
        }
        
        .panel-items-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
            gap: 15px;
        }
        
        .panel-item {
            background: var(--color-disabled);
            border-radius: var(--radius50);
            padding: 12px;
            display: flex;
            align-items: center;
            transition: all var(--transition-fast);
        }
        
        .panel-item.has-children {
            cursor: pointer;
        }
        
        .panel-item.has-children:hover {
            background: var(--color-secondary);
            transform: translateY(-2px);
        }
        
        .item-icon {
            width: 32px;
            height: 32px;
            margin-right: 10px;
            object-fit: contain;
        }
        
        .item-details h4 {
            margin: 0 0 5px 0;
            font-size: 1em;
        }
        
        .item-details p {
            margin: 0;
            font-size: 0.9em;
            opacity: 0.8;
        }
        
        .back-button {
            background: var(--color-quaternary);
            color: var(--color-text-dark);
            border: none;
            border-radius: var(--radius25);
            padding: 5px 10px;
            margin-right: 10px;
            cursor: pointer;
            transition: background var(--transition-fast);
        }
        
        .back-button:hover {
            background: var(--tab-highlight);
        }
        
        .empty-message {
            font-style: italic;
            color: var(--color-text);
            text-align: center;
            padding: 20px;
        }
        
        .panel-breadcrumbs {
            margin-bottom: 20px;
            padding: 8px 12px;
            background: var(--color-disabled);
            border-radius: var(--radius25);
            font-size: 0.9em;
        }
        
        .breadcrumb-item {
            color: var(--color-text);
        }
        
        .breadcrumb-item.clickable {
            color: var(--color-tertiary-hover);
            cursor: pointer;
            text-decoration: underline;
        }
        
        .breadcrumb-item.clickable:hover {
            color: var(--tab-highlight);
        }
        
        .breadcrumb-item.current {
            color: var(--color-text);
            font-weight: var(--font-bold);
        }
        
        .breadcrumb-separator {
            color: var(--color-text);
            opacity: 0.6;
            margin: 0 4px;
        }
    </style>
    
    <!-- Add global script to define showTab function -->
    <script>
    // Define showTab globally so it's available to onclick handlers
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
    </script>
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
        
        <!-- New horizontal tabs and panels navigation -->
        <div class="horizontal-navigation">
            <div class="horizontal-tabs" id="horizontal-tabs">
                <!-- Tabs will be populated by JavaScript -->
            </div>
            <div id="panels-container">
                <!-- Panel rows will be dynamically generated here -->
            </div>
        </div>
        
        <!-- Original vertical tab navigation -->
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
            <p>Generated for pyRevit version: $versionDisplay</p>
            <p>Installation Path: $extensionPathDisplay</p>
            <p>Generated on: $(Get-Date -Format "yyyy-MM-dd HH:mm:ss")</p>
        </footer>
    </section>
    
    <!-- Embed tree data directly to avoid CORS issues when loading local files -->
    <script>
    // Create a safer approach to handling the JSON data
    let treeData = [];
    
    document.addEventListener('DOMContentLoaded', function() {
        try {
            // Get the JSON data from a safer container (using text content avoids HTML parsing)
            const jsonText = document.getElementById('tree-data-json').textContent.trim();
            
            // Safely parse the JSON data
            if (jsonText) {
                treeData = JSON.parse(jsonText);
                console.log('Tree data loaded successfully');
            } else {
                console.warn('Tree data is empty');
                // Create empty fallback tree data
                treeData = [
                    { type: 'extension', title: 'JPC Admin', children: [] },
                    { type: 'extension', title: 'JPC Vega', children: [] },
                    { type: 'extension', title: 'JPC Config', children: [] }
                ];
            }
        } catch (error) {
            console.error('Error parsing tree data:', error);
            // Create empty fallback tree data
            treeData = [
                { type: 'extension', title: 'JPC Admin', children: [] },
                { type: 'extension', title: 'JPC Vega', children: [] },
                { type: 'extension', title: 'JPC Config', children: [] }
            ];
        }
        
        // Initialize the UI with the tree data
        initializeUI();
    });
    
    function initializeUI() {
        // Process the tree data for the vertical navigation
        let treeContainers = {
            'jpc-admin': document.getElementById('jpc-admin-tree'),
            'jpc-vega': document.getElementById('jpc-vega-tree'),
            'jpc-config': document.getElementById('jpc-config-tree')
        };
        
        // Clear existing content and show loading state
        Object.values(treeContainers).forEach(container => {
            if (container) {
                container.innerHTML = '<li class="loading">Loading...</li>';
            }
        });
        
        try {
            // Process each extension in the tree data
            treeData.forEach((ext, i) => {
                const tabId = ['jpc-admin', 'jpc-vega', 'jpc-config'][i];
                const treeRoot = treeContainers[tabId];
                
                if (treeRoot) {
                    treeRoot.innerHTML = ''; // Clear loading message
                    
                    if (ext.children && ext.children.length) {
                        ext.children.forEach(child => treeRoot.appendChild(createTreeItem(child)));
                        console.log('Rendering ' + ext.children.length + ' child nodes for ' + tabId);
                    } else {
                        treeRoot.innerHTML = '<li class="empty">No items found</li>';
                        console.log('No children for ' + tabId);
                    }
                    
                    treeRoot.classList.add('item-' + ext.type + '-root'); // Add extension type class to the root ul
                } else {
                    console.error('Tree container for ' + tabId + ' not found');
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
        
        // Create the horizontal navigation
        createHorizontalNavigation();
        
        console.log('Navigation systems initialized');
    }
    
    // Function to create the horizontal navigation system
    function createHorizontalNavigation() {
        const horizontalTabsContainer = document.getElementById('horizontal-tabs');
        const panelsContainer = document.getElementById('panels-container');
        
        // Create a dedicated panel content area
        const panelContentArea = document.createElement('div');
        panelContentArea.id = 'panel-content-display';
        panelContentArea.className = 'panel-content-display';
        panelContentArea.innerHTML = '<div class="panel-content-header"></div><div class="panel-content-body"></div>';
        document.querySelector('.horizontal-navigation').appendChild(panelContentArea);
        
        // Clear any existing content
        horizontalTabsContainer.innerHTML = '';
        panelsContainer.innerHTML = '';
        
        // Process each extension
        treeData.forEach((extension, extIndex) => {
            const extensionId = ['jpc-admin', 'jpc-vega', 'jpc-config'][extIndex];
            
            // Create tab elements for each extension
            const tabElement = document.createElement('div');
            tabElement.className = 'horizontal-tab';
            tabElement.textContent = extension.title;
            tabElement.dataset.extensionId = extensionId;
            if (extIndex === 0) tabElement.classList.add('active');
            horizontalTabsContainer.appendChild(tabElement);
            
            // Create container for panels
            const panelsForExtension = document.createElement('div');
            panelsForExtension.className = 'horizontal-panels-container';
            panelsForExtension.id = `${extensionId}-panels`;
            if (extIndex === 0) panelsForExtension.classList.add('active');
            
            // Create row of panels
            const panelsRow = document.createElement('div');
            panelsRow.className = 'horizontal-panels';
            
            // If this extension has tabs (children)
            if (extension.children && extension.children.length) {
                // Each child is a tab
                extension.children.forEach(tab => {
                    // Create panel button for each tab
                    const panelButton = document.createElement('div');
                    panelButton.className = 'panel-button';
                    panelButton.textContent = tab.title || 'Untitled';
                    panelButton.dataset.tabData = JSON.stringify(tab);
                    
                    // Add click handler to show tab details in the panel content area
                    panelButton.addEventListener('click', function() {
                        // Get all panel buttons
                        const allPanelButtons = document.querySelectorAll('.panel-button');
                        
                        // Remove active class from all panels
                        allPanelButtons.forEach(btn => btn.classList.remove('active'));
                        
                        // Add active class to clicked panel
                        this.classList.add('active');
                        
                        // Get tab data and display in content area
                        const tabData = JSON.parse(this.dataset.tabData);
                        displayPanelContent(tabData);
                    });
                    
                    panelsRow.appendChild(panelButton);
                });
            } else {
                // No tabs found
                const noTabsMsg = document.createElement('div');
                noTabsMsg.className = 'panel-button disabled';
                noTabsMsg.textContent = 'No tabs found';
                panelsRow.appendChild(noTabsMsg);
            }
            
            panelsForExtension.appendChild(panelsRow);
            panelsContainer.appendChild(panelsForExtension);
            
            // Add click handler for tab switching
            tabElement.addEventListener('click', function() {
                // Deactivate all tabs
                document.querySelectorAll('.horizontal-tab').forEach(tab => {
                    tab.classList.remove('active');
                });
                
                // Deactivate all panel containers
                document.querySelectorAll('.horizontal-panels-container').forEach(container => {
                    container.classList.remove('active');
                });
                
                // Activate this tab and its panels
                this.classList.add('active');
                document.getElementById(`${this.dataset.extensionId}-panels`).classList.add('active');
            });
        });
    }

    // Function to display panel content
    function displayPanelContent(panelData) {
        const contentHeader = document.querySelector('.panel-content-header');
        const contentBody = document.querySelector('.panel-content-body');
        
        if (!contentHeader || !contentBody) return;
        
        // Clear previous content
        contentHeader.innerHTML = '';
        contentBody.innerHTML = '';
        
        // Create header with icon and title - using string concatenation instead of template literals
        const headerHTML = 
            '<div class="panel-header">' +
                (panelData.icon ? '<img src="' + panelData.icon + '" class="panel-icon" alt="' + (panelData.title || 'Untitled') + ' icon">' : '') +
                '<h2>' + (panelData.title || 'Untitled') + '<span class="type-indicator">' + panelData.type + '</span></h2>' +
            '</div>' +
            (panelData.description ? '<p class="panel-description">' + panelData.description + '</p>' : '');
        contentHeader.innerHTML = headerHTML;
        
        // Create content for child items
        if (panelData.children && panelData.children.length > 0) {
            const childrenContainer = document.createElement('div');
            childrenContainer.className = 'panel-children';
            
            // Group children by type
            const groupedChildren = {};
            panelData.children.forEach(child => {
                // Set parent reference to enable proper back navigation
                child.parent = panelData;
                
                if (!groupedChildren[child.type]) {
                    groupedChildren[child.type] = [];
                }
                groupedChildren[child.type].push(child);
            });
            
            // Add navigation breadcrumbs
            if (panelData.parent) {
                const breadcrumbs = document.createElement('div');
                breadcrumbs.className = 'panel-breadcrumbs';
                
                // Build navigation path
                let currentItem = panelData;
                const path = [];
                
                while (currentItem) {
                    path.unshift(currentItem);
                    currentItem = currentItem.parent;
                }
                
                // Create breadcrumb items
                path.forEach((item, index) => {
                    if (index > 0) {
                        const separator = document.createElement('span');
                        separator.className = 'breadcrumb-separator';
                        separator.textContent = ' > ';
                        breadcrumbs.appendChild(separator);
                    }
                    
                    const crumb = document.createElement('span');
                    crumb.className = 'breadcrumb-item';
                    crumb.textContent = item.title || 'Untitled';
                    
                    // Make all but current item clickable
                    if (index < path.length - 1) {
                        crumb.classList.add('clickable');
                        crumb.addEventListener('click', () => displayPanelContent(item));
                    } else {
                        crumb.classList.add('current');
                    }
                    
                    breadcrumbs.appendChild(crumb);
                });
                
                contentBody.appendChild(breadcrumbs);
            }
            
            // Create section for each type
            for (const type in groupedChildren) {
                const typeSection = document.createElement('div');
                typeSection.className = 'panel-section panel-type-' + type;
                typeSection.innerHTML = '<h3 class="section-title">' + type + 's</h3>';
                
                const itemsGrid = document.createElement('div');
                itemsGrid.className = 'panel-items-grid';
                
                // Add each child of this type
                groupedChildren[type].forEach(child => {
                    const itemCard = document.createElement('div');
                    itemCard.className = 'panel-item item-' + child.type;
                    
                    // Use string concatenation instead of template literals
                    itemCard.innerHTML = 
                        (child.icon ? '<img src="' + child.icon + '" class="item-icon" alt="' + (child.title || 'Untitled') + ' icon">' : '') +
                        '<div class="item-details">' +
                            '<h4>' + (child.title || 'Untitled') + '</h4>' +
                            (child.description ? '<p>' + child.description + '</p>' : '') +
                        '</div>';
                    
                    // Add click handler for drill-down
                    if (child.children && child.children.length) {
                        itemCard.classList.add('has-children');
                        itemCard.addEventListener('click', function() {
                            displayPanelContent(child);
                        });
                    }
                    
                    itemsGrid.appendChild(itemCard);
                });
                
                typeSection.appendChild(itemsGrid);
                childrenContainer.appendChild(typeSection);
            }
            
            contentBody.appendChild(childrenContainer);
        } else {
            contentBody.innerHTML = '<p class="empty-message">No items found in this section.</p>';
        }
        
        // Add a back button if needed
        if (panelData.parent) {
            const backButton = document.createElement('button');
            backButton.className = 'back-button';
            backButton.innerText = '← Back';
            backButton.addEventListener('click', function() {
                displayPanelContent(panelData.parent);
            });
            contentHeader.insertBefore(backButton, contentHeader.firstChild);
        }
        
        // Show the content area if hidden
        document.getElementById('panel-content-display').classList.add('visible');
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
        const majorTypes = ['extension', 'tab', 'panel', 'pulldown', 'pushbutton', 'smartbutton']; 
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
        
        // Process the tree data for the vertical navigation
        let treeContainers = {
            'jpc-admin': document.getElementById('jpc-admin-tree'),
            'jpc-vega': document.getElementById('jpc-vega-tree'),
            'jpc-config': document.getElementById('jpc-config-tree')
        };
        
        // Clear existing content and show loading state
        Object.values(treeContainers).forEach(container => {
            if (container) {
                container.innerHTML = '<li class="loading">Loading...</li>';
            }
        });
        
        try {
            // Process each extension in the tree data
            treeData.forEach((ext, i) => {
                const tabId = ['jpc-admin', 'jpc-vega', 'jpc-config'][i];
                const treeRoot = treeContainers[tabId];
                
                if (treeRoot) {
                    treeRoot.innerHTML = ''; // Clear loading message
                    
                    if (ext.children && ext.children.length) {
                        ext.children.forEach(child => treeRoot.appendChild(createTreeItem(child)));
                        console.log('Rendering ' + ext.children.length + ' child nodes for ' + tabId);
                    } else {
                        treeRoot.innerHTML = '<li class="empty">No items found</li>';
                        console.log('No children for ' + tabId);
                    }
                    
                    treeRoot.classList.add('item-' + ext.type + '-root'); // Add extension type class to the root ul
                } else {
                    console.error('Tree container for ' + tabId + ' not found');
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
        
        // Create the horizontal navigation
        createHorizontalNavigation();
        
        console.log('Navigation systems initialized');
    });
    </script>
    
    <!-- Store JSON data in a safer container -->
    <script id="tree-data-json" type="application/json">
$treeJson
    </script>
</body>
</html>
"@

# Modified path to look in JPCVega\pyRevit\extensions
$extensionsPath = Join-Path $PSScriptRoot "..\pyRevit\extensions"

# Add better error handling with default values
$extensionPathDisplay = "Not Found"
$versionDisplay = "Unknown"

# Ensure the extensions path exists or provide a fallback
if (Test-Path $extensionsPath) {
    try {
        $extensionPathDisplay = (Resolve-Path -LiteralPath $extensionsPath).ProviderPath
    } catch {
        Write-Warning "Could not resolve extensions path: $_"
        $extensionPathDisplay = $extensionsPath
    }
    
    # Get paths for each main extension
    $adminPath = Join-Path $extensionsPath "JPC Admin.extension"
    $vegaPath = Join-Path $extensionsPath "JPC Vega.extension"
    $configPath = Join-Path $extensionsPath "JPC Config.extension"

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
    } else {
        # Existing tree data building logic
        # ...existing code for building treeData...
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
$treeJson = $treeData | ConvertTo-Json -Depth 20 -ErrorAction SilentlyContinue
if ([string]::IsNullOrEmpty($treeJson)) {
    $treeJson = "[]" # Provide empty array as fallback
}

# Update the footer in the HTML template to use the safe display values
$html = @"
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>JPC Extensions Documentation</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="stylesheet" type="text/css" href="style.css">
    <style>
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
        
        /* Horizontal tabs and panels navigation */
        .horizontal-navigation {
            margin: 20px 0;
        }
        
        .horizontal-tabs {
            display: flex;
            background: var(--color-primary);
            border-radius: 8px 8px 0 0;
            overflow: hidden;
        }
        
        .horizontal-tab {
            padding: 12px 20px;
            color: var(--color-text);
            background: var(--color-tertiary);
            cursor: pointer;
            font-weight: var(--font-bold);
            border-right: 2px solid var(--color-background);
            transition: background var(--transition-fast);
        }
        
        .horizontal-tab.active {
            background: var(--tab-highlight);
            color: var(--color-text-dark);
        }
        
        .horizontal-tab:hover:not(.active) {
            background: var(--color-secondary);
        }
        
        .horizontal-panels-container {
            display: none;
            background: var(--color-primary);
            padding: 10px;
            border-radius: 0 0 8px 8px;
        }
        
        .horizontal-panels-container.active {
            display: block;
        }
        
        .horizontal-panels {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
        }
        
        .panel-button {
            padding: 8px 16px;
            background: var(--color-quaternary);
            color: var(--color-text-dark);
            border-radius: var(--radius50);
            cursor: pointer;
            transition: transform var(--transition-fast), background var(--transition-fast);
            font-weight: var(--font-light);
        }
        
        .panel-button.active {
            background: var(--tab-highlight);
            color: var(--color-text-dark);
            transform: translateY(-2px);
        }
        
        /* Panel content display area */
        .panel-content-display {
            background: var(--color-primary);
            border-radius: 8px;
            margin-top: 20px;
            padding: 20px;
            min-height: 300px;
            display: none;
        }
        
        .panel-content-display.visible {
            display: block;
        }
        
        .panel-header {
            display: flex;
            align-items: center;
            margin-bottom: 15px;
            border-bottom: 2px solid var(--color-quaternary);
            padding-bottom: 10px;
        }
        
        .panel-icon {
            width: 48px;
            height: 48px;
            margin-right: 15px;
            object-fit: contain;
        }
        
        .panel-header h2 {
            margin: 0;
            color: var(--color-tertiary-hover);
        }
        
        .panel-description {
            margin-bottom: 20px;
            color: var(--color-text);
            font-style: italic;
        }
        
        .panel-children {
            display: flex;
            flex-direction: column;
            gap: 20px;
        }
        
        .panel-section h3.section-title {
            color: var(--color-tertiary-hover);
            margin-bottom: 10px;
            font-size: 1.2em;
            text-transform: capitalize;
        }
        
        .panel-items-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
            gap: 15px;
        }
        
        .panel-item {
            background: var(--color-disabled);
            border-radius: var(--radius50);
            padding: 12px;
            display: flex;
            align-items: center;
            transition: all var(--transition-fast);
        }
        
        .panel-item.has-children {
            cursor: pointer;
        }
        
        .panel-item.has-children:hover {
            background: var(--color-secondary);
            transform: translateY(-2px);
        }
        
        .item-icon {
            width: 32px;
            height: 32px;
            margin-right: 10px;
            object-fit: contain;
        }
        
        .item-details h4 {
            margin: 0 0 5px 0;
            font-size: 1em;
        }
        
        .item-details p {
            margin: 0;
            font-size: 0.9em;
            opacity: 0.8;
        }
        
        .back-button {
            background: var(--color-quaternary);
            color: var(--color-text-dark);
            border: none;
            border-radius: var(--radius25);
            padding: 5px 10px;
            margin-right: 10px;
            cursor: pointer;
            transition: background var(--transition-fast);
        }
        
        .back-button:hover {
            background: var(--tab-highlight);
        }
        
        .empty-message {
            font-style: italic;
            color: var(--color-text);
            text-align: center;
            padding: 20px;
        }
        
        .panel-breadcrumbs {
            margin-bottom: 20px;
            padding: 8px 12px;
            background: var(--color-disabled);
            border-radius: var(--radius25);
            font-size: 0.9em;
        }
        
        .breadcrumb-item {
            color: var(--color-text);
        }
        
        .breadcrumb-item.clickable {
            color: var(--color-tertiary-hover);
            cursor: pointer;
            text-decoration: underline;
        }
        
        .breadcrumb-item.clickable:hover {
            color: var(--tab-highlight);
        }
        
        .breadcrumb-item.current {
            color: var(--color-text);
            font-weight: var(--font-bold);
        }
        
        .breadcrumb-separator {
            color: var(--color-text);
            opacity: 0.6;
            margin: 0 4px;
        }
    </style>
    
    <!-- Add global script to define showTab function -->
    <script>
    // Define showTab globally so it's available to onclick handlers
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
    </script>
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
        
        <!-- New horizontal tabs and panels navigation -->
        <div class="horizontal-navigation">
            <div class="horizontal-tabs" id="horizontal-tabs">
                <!-- Tabs will be populated by JavaScript -->
            </div>
            <div id="panels-container">
                <!-- Panel rows will be dynamically generated here -->
            </div>
        </div>
        
        <!-- Original vertical tab navigation -->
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
            <p>Generated for pyRevit version: $versionDisplay</p>
            <p>Installation Path: $extensionPathDisplay</p>
            <p>Generated on: $(Get-Date -Format "yyyy-MM-dd HH:mm:ss")</p>
        </footer>
    </section>
    
    <!-- Embed tree data directly to avoid CORS issues when loading local files -->
    <script>
    // Create a safer approach to handling the JSON data
    let treeData = [];
    
    document.addEventListener('DOMContentLoaded', function() {
        try {
            // Get the JSON data from a safer container (using text content avoids HTML parsing)
            const jsonText = document.getElementById('tree-data-json').textContent.trim();
            
            // Safely parse the JSON data
            if (jsonText) {
                treeData = JSON.parse(jsonText);
                console.log('Tree data loaded successfully');
            } else {
                console.warn('Tree data is empty');
                // Create empty fallback tree data
                treeData = [
                    { type: 'extension', title: 'JPC Admin', children: [] },
                    { type: 'extension', title: 'JPC Vega', children: [] },
                    { type: 'extension', title: 'JPC Config', children: [] }
                ];
            }
        } catch (error) {
            console.error('Error parsing tree data:', error);
            // Create empty fallback tree data
            treeData = [
                { type: 'extension', title: 'JPC Admin', children: [] },
                { type: 'extension', title: 'JPC Vega', children: [] },
                { type: 'extension', title: 'JPC Config', children: [] }
            ];
        }
        
        // Initialize the UI with the tree data
        initializeUI();
    });
    
    function initializeUI() {
        // Process the tree data for the vertical navigation
        let treeContainers = {
            'jpc-admin': document.getElementById('jpc-admin-tree'),
            'jpc-vega': document.getElementById('jpc-vega-tree'),
            'jpc-config': document.getElementById('jpc-config-tree')
        };
        
        // Clear existing content and show loading state
        Object.values(treeContainers).forEach(container => {
            if (container) {
                container.innerHTML = '<li class="loading">Loading...</li>';
            }
        });
        
        try {
            // Process each extension in the tree data
            treeData.forEach((ext, i) => {
                const tabId = ['jpc-admin', 'jpc-vega', 'jpc-config'][i];
                const treeRoot = treeContainers[tabId];
                
                if (treeRoot) {
                    treeRoot.innerHTML = ''; // Clear loading message
                    
                    if (ext.children && ext.children.length) {
                        ext.children.forEach(child => treeRoot.appendChild(createTreeItem(child)));
                        console.log('Rendering ' + ext.children.length + ' child nodes for ' + tabId);
                    } else {
                        treeRoot.innerHTML = '<li class="empty">No items found</li>';
                        console.log('No children for ' + tabId);
                    }
                    
                    treeRoot.classList.add('item-' + ext.type + '-root'); // Add extension type class to the root ul
                } else {
                    console.error('Tree container for ' + tabId + ' not found');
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
        
        // Create the horizontal navigation
        createHorizontalNavigation();
        
        console.log('Navigation systems initialized');
    }
    
    // Function to create the horizontal navigation system
    function createHorizontalNavigation() {
        const horizontalTabsContainer = document.getElementById('horizontal-tabs');
        const panelsContainer = document.getElementById('panels-container');
        
        // Create a dedicated panel content area
        const panelContentArea = document.createElement('div');
        panelContentArea.id = 'panel-content-display';
        panelContentArea.className = 'panel-content-display';
        panelContentArea.innerHTML = '<div class="panel-content-header"></div><div class="panel-content-body"></div>';
        document.querySelector('.horizontal-navigation').appendChild(panelContentArea);
        
        // Clear any existing content
        horizontalTabsContainer.innerHTML = '';
        panelsContainer.innerHTML = '';
        
        // Process each extension
        treeData.forEach((extension, extIndex) => {
            const extensionId = ['jpc-admin', 'jpc-vega', 'jpc-config'][extIndex];
            
            // Create tab elements for each extension
            const tabElement = document.createElement('div');
            tabElement.className = 'horizontal-tab';
            tabElement.textContent = extension.title;
            tabElement.dataset.extensionId = extensionId;
            if (extIndex === 0) tabElement.classList.add('active');
            horizontalTabsContainer.appendChild(tabElement);
            
            // Create container for panels
            const panelsForExtension = document.createElement('div');
            panelsForExtension.className = 'horizontal-panels-container';
            panelsForExtension.id = `${extensionId}-panels`;
            if (extIndex === 0) panelsForExtension.classList.add('active');
            
            // Create row of panels
            const panelsRow = document.createElement('div');
            panelsRow.className = 'horizontal-panels';
            
            // If this extension has tabs (children)
            if (extension.children && extension.children.length) {
                // Each child is a tab
                extension.children.forEach(tab => {
                    // Create panel button for each tab
                    const panelButton = document.createElement('div');
                    panelButton.className = 'panel-button';
                    panelButton.textContent = tab.title || 'Untitled';
                    panelButton.dataset.tabData = JSON.stringify(tab);
                    
                    // Add click handler to show tab details in the panel content area
                    panelButton.addEventListener('click', function() {
                        // Get all panel buttons
                        const allPanelButtons = document.querySelectorAll('.panel-button');
                        
                        // Remove active class from all panels
                        allPanelButtons.forEach(btn => btn.classList.remove('active'));
                        
                        // Add active class to clicked panel
                        this.classList.add('active');
                        
                        // Get tab data and display in content area
                        const tabData = JSON.parse(this.dataset.tabData);
                        displayPanelContent(tabData);
                    });
                    
                    panelsRow.appendChild(panelButton);
                });
            } else {
                // No tabs found
                const noTabsMsg = document.createElement('div');
                noTabsMsg.className = 'panel-button disabled';
                noTabsMsg.textContent = 'No tabs found';
                panelsRow.appendChild(noTabsMsg);
            }
            
            panelsForExtension.appendChild(panelsRow);
            panelsContainer.appendChild(panelsForExtension);
            
            // Add click handler for tab switching
            tabElement.addEventListener('click', function() {
                // Deactivate all tabs
                document.querySelectorAll('.horizontal-tab').forEach(tab => {
                    tab.classList.remove('active');
                });
                
                // Deactivate all panel containers
                document.querySelectorAll('.horizontal-panels-container').forEach(container => {
                    container.classList.remove('active');
                });
                
                // Activate this tab and its panels
                this.classList.add('active');
                document.getElementById(`${this.dataset.extensionId}-panels`).classList.add('active');
            });
        });
    }

    // Function to display panel content
    function displayPanelContent(panelData) {
        const contentHeader = document.querySelector('.panel-content-header');
        const contentBody = document.querySelector('.panel-content-body');
        
        if (!contentHeader || !contentBody) return;
        
        // Clear previous content
        contentHeader.innerHTML = '';
        contentBody.innerHTML = '';
        
        // Create header with icon and title - using string concatenation instead of template literals
        const headerHTML = 
            '<div class="panel-header">' +
                (panelData.icon ? '<img src="' + panelData.icon + '" class="panel-icon" alt="' + (panelData.title || 'Untitled') + ' icon">' : '') +
                '<h2>' + (panelData.title || 'Untitled') + '<span class="type-indicator">' + panelData.type + '</span></h2>' +
            '</div>' +
            (panelData.description ? '<p class="panel-description">' + panelData.description + '</p>' : '');
        contentHeader.innerHTML = headerHTML;
        
        // Create content for child items
        if (panelData.children && panelData.children.length > 0) {
            const childrenContainer = document.createElement('div');
            childrenContainer.className = 'panel-children';
            
            // Group children by type
            const groupedChildren = {};
            panelData.children.forEach(child => {
                // Set parent reference to enable proper back navigation
                child.parent = panelData;
                
                if (!groupedChildren[child.type]) {
                    groupedChildren[child.type] = [];
                }
                groupedChildren[child.type].push(child);
            });
            
            // Add navigation breadcrumbs
            if (panelData.parent) {
                const breadcrumbs = document.createElement('div');
                breadcrumbs.className = 'panel-breadcrumbs';
                
                // Build navigation path
                let currentItem = panelData;
                const path = [];
                
                while (currentItem) {
                    path.unshift(currentItem);
                    currentItem = currentItem.parent;
                }
                
                // Create breadcrumb items
                path.forEach((item, index) => {
                    if (index > 0) {
                        const separator = document.createElement('span');
                        separator.className = 'breadcrumb-separator';
                        separator.textContent = ' > ';
                        breadcrumbs.appendChild(separator);
                    }
                    
                    const crumb = document.createElement('span');
                    crumb.className = 'breadcrumb-item';
                    crumb.textContent = item.title || 'Untitled';
                    
                    // Make all but current item clickable
                    if (index < path.length - 1) {
                        crumb.classList.add('clickable');
                        crumb.addEventListener('click', () => displayPanelContent(item));
                    } else {
                        crumb.classList.add('current');
                    }
                    
                    breadcrumbs.appendChild(crumb);
                });
                
                contentBody.appendChild(breadcrumbs);
            }
            
            // Create section for each type
            for (const type in groupedChildren) {
                const typeSection = document.createElement('div');
                typeSection.className = 'panel-section panel-type-' + type;
                typeSection.innerHTML = '<h3 class="section-title">' + type + 's</h3>';
                
                const itemsGrid = document.createElement('div');
                itemsGrid.className = 'panel-items-grid';
                
                // Add each child of this type
                groupedChildren[type].forEach(child => {
                    const itemCard = document.createElement('div');
                    itemCard.className = 'panel-item item-' + child.type;
                    
                    // Use string concatenation instead of template literals
                    itemCard.innerHTML = 
                        (child.icon ? '<img src="' + child.icon + '" class="item-icon" alt="' + (child.title || 'Untitled') + ' icon">' : '') +
                        '<div class="item-details">' +
                            '<h4>' + (child.title || 'Untitled') + '</h4>' +
                            (child.description ? '<p>' + child.description + '</p>' : '') +
                        '</div>';
                    
                    // Add click handler for drill-down
                    if (child.children && child.children.length) {
                        itemCard.classList.add('has-children');
                        itemCard.addEventListener('click', function() {
                            displayPanelContent(child);
                        });
                    }
                    
                    itemsGrid.appendChild(itemCard);
                });
                
                typeSection.appendChild(itemsGrid);
                childrenContainer.appendChild(typeSection);
            }
            
            contentBody.appendChild(childrenContainer);
        } else {
            contentBody.innerHTML = '<p class="empty-message">No items found in this section.</p>';
        }
        
        // Add a back button if needed
        if (panelData.parent) {
            const backButton = document.createElement('button');
            backButton.className = 'back-button';
            backButton.innerText = '← Back';
            backButton.addEventListener('click', function() {
                displayPanelContent(panelData.parent);
            });
            contentHeader.insertBefore(backButton, contentHeader.firstChild);
        }
        
        // Show the content area if hidden
        document.getElementById('panel-content-display').classList.add('visible');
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
        const majorTypes = ['extension', 'tab', 'panel', 'pulldown', 'pushbutton', 'smartbutton']; 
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
        
        // Process the tree data for the vertical navigation
        let treeContainers = {
            'jpc-admin': document.getElementById('jpc-admin-tree'),
            'jpc-vega': document.getElementById('jpc-vega-tree'),
            'jpc-config': document.getElementById('jpc-config-tree')
        };
        
        // Clear existing content and show loading state
        Object.values(treeContainers).forEach(container => {
            if (container) {
                container.innerHTML = '<li class="loading">Loading...</li>';
            }
        });
        
        try {
            // Process each extension in the tree data
            treeData.forEach((ext, i) => {
                const tabId = ['jpc-admin', 'jpc-vega', 'jpc-config'][i];
                const treeRoot = treeContainers[tabId];
                
                if (treeRoot) {
                    treeRoot.innerHTML = ''; // Clear loading message
                    
                    if (ext.children && ext.children.length) {
                        ext.children.forEach(child => treeRoot.appendChild(createTreeItem(child)));
                        console.log('Rendering ' + ext.children.length + ' child nodes for ' + tabId);
                    } else {
                        treeRoot.innerHTML = '<li class="empty">No items found</li>';
                        console.log('No children for ' + tabId);
                    }
                    
                    treeRoot.classList.add('item-' + ext.type + '-root'); // Add extension type class to the root ul
                } else {
                    console.error('Tree container for ' + tabId + ' not found');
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
        
        // Create the horizontal navigation
        createHorizontalNavigation();
        
        console.log('Navigation systems initialized');
    });
    </script>
    
    <!-- Store JSON data in a safer container -->
    <script id="tree-data-json" type="application/json">
$treeJson
    </script>
</body>
</html>
"@

# Make sure the HTML file is properly saved and opened
try {
    # Ensure the directory exists
    $outputPath = Join