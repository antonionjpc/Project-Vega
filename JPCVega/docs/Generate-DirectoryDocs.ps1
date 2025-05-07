function Get-DirectoryStructure {
    param (
        [string]$Path,
        [int]$Level = 0,
        [string]$CurrentExtension = "",
        [string]$CurrentPanel = "",
        [string]$CurrentTab = ""
    )
    
    # Sort items with custom order: extensions -> tabs -> panels -> everything else
    $items = Get-ChildItem -Path $Path | Sort-Object {
        $priority = switch -Regex ($_.Name) {
            '\.extension$' { 1 }
            '\.tab$' { 2 }
            '\.panel$' { 3 }
            '\.stack$' { 4 }
            '\.pulldown$' { 5 }
            '\.pushbutton$|\.smartbutton$' { 6 }
            default { 99 }
        }
        "$priority$($_.Name)"
    }
    
    $html = ""
    
    foreach ($item in $items) {
        $indent = "    " * $Level
        
        # Track current location context
        $thisExtension = if ($item.Name -match '\.extension$') { $item.Name } else { $CurrentExtension }
        $thisTab = if ($item.Name -match '\.tab$') { $item.Name } else { $CurrentTab }
        $thisPanel = if ($item.Name -match '\.panel$') { $item.Name } else { $CurrentPanel }
        
        # Only process pyRevit component directories
        if ($item.PSIsContainer -and ($item.Name -match '\.(extension|tab|panel|pushbutton|smartbutton|pulldown|stack)$')) {
            $iconPath = Join-Path $item.FullName "icon.png"
            $hasIcon = Test-Path $iconPath
            $hasChildren = (Get-ChildItem -Path $item.FullName -Directory).Count -gt 0
            
            # Get bundle.yaml info
            $bundlePath = Join-Path $item.FullName "bundle.yaml"
            $yamlInfo = if (Test-Path $bundlePath) {
                Get-YamlDescription -FolderPath $item.FullName
            } else {
                @{ Title = ""; Description = "" }
            }
            
            # Start list item with appropriate class
            $itemClass = switch -Regex ($item.Name) {
                '\.extension$' { 'item-extension' }
                '\.tab$' { 'item-tab' }
                '\.panel$' { 'item-panel' }
                '\.pushbutton$' { 'item-pushbutton' }
                '\.smartbutton$' { 'item-smartbutton' }
                '\.pulldown$' { 'item-pulldown' }
                '\.stack$' { 'item-stack' }
                default { 'item-default' }
            }
            
            $html += "$indent<li class=`"$itemClass$(if ($hasChildren) { ' has-children' } else { '' })`">"
            $html += "<div class=`"item-content`">"
            
            # Add icon if exists
            if ($hasIcon) {
                $relativeIconPath = $iconPath.Replace($PSScriptRoot, "..").Replace("\", "/")
                # Quadruple the image size by adding width and height attributes (default 16px -> 64px, or scale up if needed)
                $html += "<img src=`"$relativeIconPath`" class=`"icon`" alt=`"icon`" style='width:64px;height:64px;' />"
            }
            
            # Add name/title and description
            $displayName = $item.Name -replace '\.(extension|tab|panel|pushbutton|smartbutton|pulldown|stack)$', ''
            if ($yamlInfo.Title) {
                $html += "<span class=`"title`">$($yamlInfo.Title)</span>"
                if ($yamlInfo.Description) {
                    $html += "<span class=`"description`">$($yamlInfo.Description)</span>"
                }
            } else {
                $html += "<span>$displayName</span>"
            }
            
            $html += "</div>"
            
            # Process children
            if ($hasChildren) {
                $html += "`n$indent<ul>`n"
                $html += Get-DirectoryStructure -Path $item.FullName -Level ($Level + 1) `
                    -CurrentExtension $thisExtension -CurrentTab $thisTab -CurrentPanel $thisPanel
                $html += "$indent</ul>"
            }
            
            $html += "</li>`n"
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

$structure = Get-DirectoryStructure -Path $extensionsPath

# Ensure UTF-8 encoding without BOM
$Utf8NoBomEncoding = New-Object System.Text.UTF8Encoding $False

$html = @"
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>JPCVega Extensions Documentation</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="stylesheet" type="text/css" href="style-2.css">
</head>
<body>
    <section class="wrap-standard">
        <div class="wrap">
            <div class="left-frame-top">
                <div class="panel-1">Revit<span class="hop">2022</span></div>
                <div class="panel-2">$($currentDate.Substring(0,2))<span class="hop">-$($currentDate.Substring(3))</span></div>
            </div>
            <div class="right-frame-top">
                <div class="banner">JPCVega | USER GUIDE</div>
                <div class="data-cascade-button-group">
                    <div class="bar-panel first-bar-panel">
                        <div class="bar-1"></div>
                        <div class="bar-2"></div>
                        <div class="bar-3"></div>
                        <div class="bar-4"></div>
                        <div class="bar-5"></div>
                    </div>
                </div>
            </div>
        </div>
        <div class="wrap">
            <div class="left-frame">
                <div class="panel-3">03<span class="hop">-111968</span></div>
                <div class="panel-4">04<span class="hop">-041969</span></div>
            </div>
            <div class="right-frame">
                <main>
                    <ul class="tree">
$structure
                    </ul>
                </main>
                <footer>
                    <p>Generated for pyRevit version: $version</p>
                    <p>Installation Path: $extensionsPath</p>
                    <p>Generated on: $(Get-Date -Format "yyyy-MM-dd HH:mm:ss")</p>
                </footer>
            </div>
        </div>
    </section>
    
    <script>
        document.addEventListener('DOMContentLoaded', function() {
            // Expand all extensions by default
            document.querySelectorAll('.tree li.item-extension').forEach(extension => {
                extension.classList.add('expanded');
            });

            // Add click handlers for all items with children
            document.querySelectorAll('.tree li').forEach(item => {
                const content = item.querySelector('.item-content');
                if (content && item.querySelector('ul')) {
                    content.addEventListener('click', function(e) {
                        e.stopPropagation();
                        if (!item.classList.contains('item-extension')) {
                            item.classList.toggle('expanded');
                        }
                    });
                }
            });

            // Prevent clicks on metadata and title from triggering expansion
            document.querySelectorAll('.metadata, .title').forEach(elem => {
                elem.addEventListener('click', function(e) {
                    e.stopPropagation();
                });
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