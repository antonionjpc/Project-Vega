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
$treeJsonPath = Join-Path $PSScriptRoot 'tree-data.json'
[System.IO.File]::WriteAllText($treeJsonPath, $treeJson, $Utf8NoBomEncoding)

$html = @"
<!DOCTYPE html>
<html lang=\"en\">
<head>
    <meta charset=\"UTF-8\">
    <title>JPC Extensions Documentation</title>
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">
    <link rel=\"stylesheet\" type=\"text/css\" href=\"style.css\">
    <style>
        /* Styles for vertical tab layout - kept as they are page-specific */
        .vertical-tabs {
            display: flex;
            height: 100%;
        }
        .vertical-tab-list {
            min-width: 180px;
            background: var(--dark-grayish-blue, #6e748a);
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
            border-bottom: 1px solid var(--dark-gray, #313748);
        }
        .vertical-tab-list a {
            display: block;
            padding: 18px 24px;
            color: var(--ice, #88ccff);
            text-decoration: none;
            font-size: 1.2em;
            font-weight: 500;
            border-left: 4px solid transparent;
            transition: background 0.2s, border-color 0.2s;
        }
        .vertical-tab-list a.active, .vertical-tab-list a:focus {
            background: var(--dark-gray, #313748);
            border-left: 4px solid var(--african-violet, #cc99ff);
            color: var(--african-violet, #cc99ff);
        }
        .vertical-tab-content {
            flex: 1;
            padding: 32px 32px 32px 48px;
            background: #000;
            border-radius: 0 12px 12px 0;
            min-height: 600px;
        }
        /* Tree-specific styles removed from here - will be sourced from style.css */
        @media (max-width: 900px) {
            .vertical-tabs { flex-direction: column; }
            .vertical-tab-list { flex-direction: row; border-radius: 12px 12px 0 0; }
            .vertical-tab-content { border-radius: 0 0 12px 12px; padding: 24px; }
        }
    </style>
</head>
<body>
    <section class=\"wrap-standard\">
        <div class=\"wrap\">
            <div class=\"left-frame-top\">
                <div class=\"panel-1\">Revit<span class=\"hop\">2022</span></div>
                <div class=\"panel-2\">$($currentDate.Substring(0,2))<span class=\"hop\">-$($currentDate.Substring(3))</span></div>
            </div>
            <div class=\"right-frame-top\">
                <div class=\"banner\">JPCVega | USER GUIDE</div>
                <div class=\"data-cascade-button-group\">
                    <div class=\"bar-panel first-bar-panel\">
                        <div class=\"bar-1\"></div>
                        <div class=\"bar-2\"></div>
                        <div class=\"bar-3\"></div>
                        <div class=\"bar-4\"></div>
                        <div class=\"bar-5\"></div>
                    </div>
                </div>
            </div>
        </div>
        <div class=\"wrap vertical-tabs\">
            <ul class=\"vertical-tab-list\">
                <li><a href=\"#jpc-admin\" class=\"active\" onclick=\"showTab(event, 'jpc-admin')\">JPC Admin</a></li>
                <li><a href=\"#jpc-vega\" onclick=\"showTab(event, 'jpc-vega')\">JPC Vega</a></li>
                <li><a href=\"#jpc-config\" onclick=\"showTab(event, 'jpc-config')\">JPC Config</a></li>
            </ul>
            <div class=\"vertical-tab-content\">
                <div id=\"jpc-admin\" class=\"tab-pane\" style=\"display:block;\">
                    <h1>JPC Admin</h1>
                    <ul class=\"tree\"></ul>
                </div>
                <div id=\"jpc-vega\" class=\"tab-pane\" style=\"display:none;\">
                    <h1>JPC Vega</h1>
                    <ul class=\"tree\"></ul>
                </div>
                <div id=\"jpc-config\" class=\"tab-pane\" style=\"display:none;\">
                    <h1>JPC Config</h1>
                    <ul class=\"tree\"></ul>
                </div>
            </div>
        </div>
        <footer>
            <p>Generated for pyRevit version: $version</p>
            <p>Installation Path: $((Resolve-Path -LiteralPath $extensionsPath).ProviderPath)</p>
            <p>Generated on: $(Get-Date -Format "yyyy-MM-dd HH:mm:ss")</p>
        </footer>
    </section>
    <script>
    // Vertical tab switching logic
    function showTab(e, tabId) {
        e.preventDefault();
        document.querySelectorAll('.vertical-tab-list a').forEach(a => a.classList.remove('active'));
        e.target.classList.add('active');
        document.querySelectorAll('.tab-pane').forEach(pane => pane.style.display = 'none');
        document.getElementById(tabId).style.display = 'block';
    }

    // Tree rendering logic
    function createTreeItem(node) {
        const li = document.createElement('li');
        li.classList.add('item-' + node.type); // Add type-specific class e.g. item-panel

        if (node.children && node.children.length) {
            li.classList.add('has-children');
            // Children are hidden by default by 'li ul { display: none; }' in style.css
            // The 'expanded' class will be toggled on click.
        }

        const div = document.createElement('div');
        div.className = 'item-content';

        // Icon
        if (node.icon && node.icon.trim() !== "") {
            const img = document.createElement('img');
            img.src = node.icon; // Path should be relative to directories.html
            img.className = 'icon';
            img.alt = node.type + ' icon';
            img.onerror = function() { 
                // this.style.display='none'; // Optionally hide if icon fails to load
                // Or replace with a placeholder if needed
                const placeholder = document.createElement('div');
                placeholder.className = 'icon-placeholder icon'; // Use icon class for spacing
                placeholder.style.width = '32px'; // Match style.css icon size
                placeholder.style.height = '32px';
                placeholder.style.visibility = 'hidden';
                if(this.parentNode) { this.parentNode.replaceChild(placeholder, this); }
            };
            div.appendChild(img);
        } else {
            const placeholder = document.createElement('div');
            placeholder.className = 'icon-placeholder icon'; // Use icon class for spacing
            placeholder.style.width = '32px'; // Match style.css icon size, or ensure CSS handles this
            placeholder.style.height = '32px';
            placeholder.style.visibility = 'hidden'; // Takes up space but not visible
            div.appendChild(placeholder);
        }
        
        const textContentDiv = document.createElement('div');
        textContentDiv.className = 'text-content'; // Wrapper for title and description

        // Title
        const spanTitle = document.createElement('span');
        spanTitle.className = 'title';
        spanTitle.textContent = node.title || 'Untitled'; // Fallback for title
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
            
            // Collapsible logic - toggle 'expanded' class on li
            div.style.cursor = 'pointer'; // Make the item content clickable
            div.onclick = function(e) {
                // Prevent click from bubbling if other clickable elements are inside item-content
                // Allow clicks on actual links or buttons if they were part of the content
                let targetElement = e.target;
                let isInteractive = false;
                while(targetElement && targetElement !== div) {
                    if (targetElement.tagName === 'A' || targetElement.tagName === 'BUTTON') {
                        isInteractive = true;
                        break;
                    }
                    targetElement = targetElement.parentNode;
                }

                if (!isInteractive) {
                     e.stopPropagation(); // Stop if not clicking on a nested interactive element
                     li.classList.toggle('expanded');
                }
            };
        }
        return li;
    }

    // Render each extension tree in its own tab
    fetch('tree-data.json').then(r => r.json()).then(data => {
        const tabIds = ['jpc-admin','jpc-vega','jpc-config'];
        data.forEach((ext, i) => {
            const treeRoot = document.querySelector('#'+tabIds[i]+' .tree');
            if(treeRoot) {
                // Add extension type class to the root ul for specific styling if needed
                treeRoot.classList.add('item-' + ext.type + '-root');
                if (ext.children) {
                    ext.children.forEach(child => treeRoot.appendChild(createTreeItem(child)));
                }
            }
        });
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