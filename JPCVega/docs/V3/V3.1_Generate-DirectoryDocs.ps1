function Get-DirectoryStructure {
    param (
        [string]$Path,
        [int]$Level = 0
    )
    
    $items = Get-ChildItem -Path $Path | Sort-Object Name
    $html = ""
    
    foreach ($item in $items) {
        $indent = "    " * $Level
        
        # Determine item class for CSS
        $class = if ($item.Name -match '\.extension$') { 
            'item-extension'
        } elseif ($item.Name -match '\.panel$') { 
            'item-panel'
        } elseif ($item.Name -match '\.pushbutton$') { 
            'item-pushbutton'
        } elseif ($item.Name -match '\.pulldown$') { 
            'item-pulldown'
        } elseif ($item.Name -match '\.stack$') { 
            'item-stack'
        } elseif ($item.Name -match '\.smartbutton$') { 
            'item-smartbutton'
        } elseif ($item.Name -match '\.py$') { 
            'item-python'
        } elseif ($item.Name -match '\.ya?ml$') { 
            'item-yaml'
        } elseif ($item.Name -match '\.json$') { 
            'item-json'
        } elseif ($item.Name -match '\.png$') { 
            'item-png'
        } else { 
            'item-default' 
        }

        # Check for icon.png in the current directory
        $iconPath = Join-Path $item.FullName "icon.png"
        $hasIcon = Test-Path $iconPath
        
        # Get description from bundle.yaml if available, otherwise try component yaml
        $description = ""
        if ($item.PSIsContainer) {
            # First try bundle.yaml in current directory
            $description = Get-YamlDescription -FolderPath $item.FullName
            
            # If no description found and it's a UI component, look for other yaml files
            if (-not $description -and ($item.Name -match '\.pushbutton$|\.pulldown$|\.smartbutton$|\.stack$|\.panel$|\.extension$')) {
                $yamlFiles = Get-ChildItem -Path $item.FullName -Filter "*.yaml" | Where-Object { $_.Name -ne "bundle.yaml" } | Select-Object -First 1
                if ($yamlFiles) {
                    $yamlContent = Get-Content $yamlFiles[0].FullName -Raw
                    if ($yamlContent -match '(?m)^(?:tooltip:|context:|title:)\s*\n\s+en:\s*(.+?)(?:\r?\n\s+[a-z]{2}:|$|\r?\n\s*\r?\n|$)') {
                        $description = " - " + $matches[1].Trim()
                    }
                }
            }
        }
        
        if ($item.PSIsContainer) {
            $html += "$indent<li class=`"$class`">"
            if ($hasIcon) {
                $relativeIconPath = $iconPath.Replace($PSScriptRoot, "..").Replace("\", "/")
                $html += "<img src=`"$relativeIconPath`" class=`"icon`" alt=`"icon`" />"
            }
            $html += "<span data-description=`"$($description.TrimStart(' -'))`">$($item.Name)</span>"
            if (Get-ChildItem -Path $item.FullName) {
                $html += "`n$indent<ul>`n"
                $html += Get-DirectoryStructure -Path $item.FullName -Level ($Level + 1)
                $html += "$indent</ul>"
            }
            $html += "</li>`n"
        } else {
            $html += "$indent<li class=`"$class`"><span data-description=`"$($description.TrimStart(' -'))`">$($item.Name)</span></li>`n"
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
            # Look for description in bundle.yaml
            if ($yamlContent -match '(?m)^description:\s*\n\s+en:\s*(.+?)(?:\r?\n\s+[a-z]{2}:|$|\r?\n\s*\r?\n|$)') {
                return " - " + $matches[1].Trim()
            }
            # Fallback to tooltip if description not found
            elseif ($yamlContent -match '(?m)^tooltip:\s*\n\s+en:\s*(.+?)(?:\r?\n\s+[a-z]{2}:|$|\r?\n\s*\r?\n|$)') {
                return " - " + $matches[1].Trim()
            }
        } catch {
            Write-Warning "Could not read bundle.yaml in $FolderPath"
        }
    }
    return ""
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
                <div class="panel-1">JPCVega<span class="hop">Tools</span></div>
                <div class="panel-2">$($currentDate.Substring(0,2))<span class="hop">-$($currentDate.Substring(3))</span></div>
            </div>
            <div class="right-frame-top">
                <div class="banner">LCARS &#8226; Directory Structure</div>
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
            document.querySelectorAll('.tree li').forEach(item => {
                if (item.querySelector('ul')) {
                    item.classList.add('has-children');
                    item.addEventListener('click', function(e) {
                        e.stopPropagation();
                        this.classList.toggle('expanded');
                    });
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