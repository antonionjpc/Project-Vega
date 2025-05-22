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
                $html += '<li class="' + $itemClass + ($hasChildren ? ' has-children' : '') + '">' 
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
                $html += $indent + '<li class="' + $itemClass + ($hasChildren ? ' has-children' : '') + '">' 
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
        [string]$Type = "extension"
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
            $type = switch -Regex ($item.Name) {
                '\.tab$' { 'tab'; break }
                '\.panel$' { 'panel'; break }
                '\.pulldown$' { 'pulldown'; break }
                '\.stack$' { 'stack'; break }
                '\.pushbutton$' { 'pushbutton'; break }
                '\.smartbutton$' { 'smartbutton'; break }
                default { 'unknown' }
            }
            $title = $item.Name -replace '\.(tab|panel|pulldown|stack|pushbutton|smartbutton)$', ''
            $child = [ordered]@{
                type = $type
                title = $title
                children = @(Get-TreeData -Path $item.FullName -Type $type)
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
    $extName = Split-Path $extPath -Leaf -replace '\.extension$',''
    $treeObj = [ordered]@{
        type = 'extension'
        title = $extName
        children = @(Get-TreeData -Path $extPath -Type 'extension')
    }
    $treeData += $treeObj
}

# Output tree-data.json
$treeJson = $treeData | ConvertTo-Json -Depth 10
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
        <nav class=\"main-nav\">
            <ul>
                <li><a href=\"#jpc-admin\">JPC Admin</a></li>
                <li><a href=\"#jpc-vega\">JPC Vega</a></li>
                <li><a href=\"#jpc-config\">JPC Config</a></li>
            </ul>
        </nav>
        <div class=\"wrap\">
            <div class=\"left-frame\">
                <div class=\"panel-3\">03<span class=\"hop\">-111968</span></div>
                <div class=\"panel-4\">04<span class=\"hop\">-041969</span></div>
            </div>
            <div class=\"right-frame\">
                <main>
                    <ul class=\"tree\"></ul>
                </main>
                <footer>
                    <p>Generated for pyRevit version: $version</p>
                    <p>Installation Path: $extensionsPath</p>
                    <p>Generated on: $(Get-Date -Format "yyyy-MM-dd HH:mm:ss")</p>
                </footer>
            </div>
        </div>
    </section>
    <script src=\"script.js\"></script>
</body>
</html>
"@

# Save the HTML file with UTF-8 encoding without BOM
$outputPath = Join-Path $PSScriptRoot "directories.html"
[System.IO.File]::WriteAllText($outputPath, $html, $Utf8NoBomEncoding)
Write-Host "Documentation generated at: $outputPath"

# Open the generated file in the default browser
Start-Process $outputPath