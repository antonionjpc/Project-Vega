<#
.SYNOPSIS
Checks Vega extension discovery with the shipped v7 parser, without starting Revit.
.DESCRIPTION
Run in a fresh PowerShell process. Uses an isolated read-only configuration;
does not execute extension scripts, attach a clone, or change user settings.
#>
[CmdletBinding()]
param(
    [ValidateSet('netcore', 'netfx')]
    [string]$Framework = 'netcore',
    [ValidateRange(2022, 2027)]
    [int]$RevitYear = 2025
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

if (($Framework -eq 'netcore' -and $PSVersionTable.PSEdition -ne 'Core') -or
    ($Framework -eq 'netfx' -and $PSVersionTable.PSEdition -ne 'Desktop')) {
    throw 'Use pwsh for netcore or Windows PowerShell (powershell.exe) for netfx.'
}

$root = Split-Path -Parent $PSScriptRoot
$bin = Join-Path $root "bin\$Framework"
foreach ($name in @(
    'pyRevitLabs.NLog.dll',
    'pyRevitLabs.Json.dll',
    'YamlDotNet.dll',
    'pyRevitLabs.Common.dll',
    'pyRevitLabs.Configurations.dll',
    'pyRevitLabs.Configurations.Ini.dll',
    'engines\IPY2712PR\pyRevitExtensionParser.dll'
)) {
    [Reflection.Assembly]::LoadFrom((Join-Path $bin $name)) | Out-Null
}

function Get-ComponentTree {
    param($Component)
    $Component
    foreach ($child in $Component.Children) {
        Get-ComponentTree $child
    }
}

# Bypass shared config discovery and migrations, including any real user settings.
$configPath = Join-Path ([IO.Path]::GetTempPath()) ("VegaParser-" + [guid]::NewGuid() + '.ini')
$config = [pyRevitLabs.Configurations.Ini.IniConfiguration]::Create($configPath, $true)
$builder = [pyRevitLabs.Configurations.ConfigurationBuilder]::new($true)
$service = $builder.AddConfigurationSource($config).Build()
[pyRevitLabs.Configurations.PyRevitConfigStore]::SetFactory(
    [Func[pyRevitLabs.Configurations.Abstractions.IConfigurationService]] { $service }
)

$previousLogging = [pyRevitLabs.NLog.LogManager]::Configuration
$logging = [pyRevitLabs.NLog.Config.LoggingConfiguration]::new()
$messages = [pyRevitLabs.NLog.Targets.MemoryTarget]::new()
$messages.Layout = '${level}|${message}'
$logging.AddRule([pyRevitLabs.NLog.LogLevel]::Warn, [pyRevitLabs.NLog.LogLevel]::Fatal, $messages)
[pyRevitLabs.NLog.LogManager]::Configuration = $logging

try {
    $components = @{}
    foreach ($name in @('JPC Config', 'JPC Admin', 'JPC Vega')) {
        $extensionPath = Join-Path $root "extensions\$name.extension"
        $parsed = @([pyRevitExtensionParser.ExtensionParser]::ParseInstalledExtensions(
            [string]$extensionPath, $RevitYear
        ))
        if ($parsed.Count -ne 1 -or $parsed[0].Name -ne $name) {
            throw "Extension not discovered: $name"
        }
        $extension = $parsed[0]
        if (-not $extension.RocketModeCompatible) {
            throw "Rocket-mode metadata was lost: $name"
        }
        if ($name -eq 'JPC Config' -and
            $extension.StartupScript -ne (Join-Path $extensionPath 'startup.py')) {
            throw 'Vega Config startup script was not discovered.'
        }
        $tree = @(Get-ComponentTree $extension)
        foreach ($component in $tree) {
            if ($component.Directory -and $component.Type -ne 'Separator') {
                $relative = $component.Directory.Substring($root.Length + 1)
                $components[$relative] = $component
            }
            if ($component.BundleFile -and (Test-Path -LiteralPath $component.BundleFile)) {
                $yaml = Get-Content -LiteralPath $component.BundleFile -Raw
                if ($yaml -match '(?m)^title:\s*\r?\n  en_us:' -and
                    (-not $component.LocalizedTitles -or
                        -not $component.LocalizedTitles.ContainsKey('en_us'))) {
                    throw "English title was lost: $($component.BundleFile)"
                }
                if ($yaml -match '(?m)^tooltip:\s*\r?\n  en_us:' -and
                    (-not $component.LocalizedTooltips -or
                        -not $component.LocalizedTooltips.ContainsKey('en_us'))) {
                    throw "English tooltip was lost: $($component.BundleFile)"
                }
            }
        }
        $commands = @($tree | Where-Object { $_.ScriptPath })
        if ($commands.Count -eq 0) {
            throw "No script commands discovered: $name"
        }
        Write-Output "$name : $($commands.Count) script commands discovered"
    }

    $required = @(
        'extensions\JPC Config.extension\Vega.tab\Config.panel\Reload.pushbutton',
        'extensions\JPC Config.extension\Vega.tab\Config.panel\Settings.smartbutton',
        'extensions\JPC Config.extension\Vega.tab\Config.panel\Search.pushbutton',
        'extensions\JPC Vega.extension\Vega.tab\Drawing Set.panel\Sheets.pulldown\Batch Sheet Maker.pushbutton',
        'extensions\JPC Vega.extension\Vega.tab\Modify.panel\ReValue.pushbutton',
        'extensions\JPC Admin.extension\Vega Admin.tab\Admin.panel\Diagnostics.pulldown\Wipe AVF.pushbutton',
        'extensions\JPC Admin.extension\Vega Admin.tab\Admin.panel\Diagnostics.pulldown\Wipe External Services.pushbutton',
        'extensions\JPC Admin.extension\Vega Admin.tab\Family Fixes.panel\Family Test.pushbutton',
        'extensions\JPC Admin.extension\Vega Admin.tab\Admin.panel\Links.pulldown\Relink Textures.pushbutton',
        'extensions\JPC Vega.extension\Vega.tab\UI.panel\Diagnose Invisibility.pushbutton',
        'extensions\JPC Vega.extension\Vega.tab\UI.panel\Section Box Navigator.pushbutton',
        'extensions\JPC Vega.extension\Vega.tab\Drawing Set.panel\Automatic Dimensions.pushbutton',
        'extensions\JPC Vega.extension\Vega.tab\Drawing Set.panel\3D Measure.pushbutton',
        'extensions\JPC Vega.extension\Vega.tab\Drawing Set.panel\Viewport Lineweight.pushbutton',
        'extensions\JPC Vega.extension\Vega.tab\Families.panel\Cycle Family Types.pushbutton',
        'extensions\JPC Vega.extension\Vega.tab\Families.panel\Load More Types.pushbutton',
        'extensions\JPC Vega.extension\Vega.tab\Families.panel\Load Families.pushbutton',
        'extensions\JPC Vega.extension\Vega.tab\Families.panel\Save Families.pushbutton',
        'extensions\JPC Vega.extension\Vega.tab\Families.panel\Easy Swap.pushbutton',
        'extensions\JPC Vega.extension\Vega.tab\Families.panel\InPlace to Loadable.pushbutton'
    )
    $families = $components['extensions\JPC Vega.extension\Vega.tab\Families.panel']
    $familyButtons = @($families.Children | Where-Object { $_.Type -ne 'Separator' })
    if ($familyButtons.Count -ne 6 -or
        @($familyButtons | Where-Object { $_.Type -ne 'PushButton' -or -not $_.ScriptPath }).Count -ne 0) {
        throw 'Families must contain exactly six stand-alone commands, without a dropdown.'
    }
    foreach ($path in $required) {
        if (-not $components.ContainsKey($path) -or -not $components[$path].ScriptPath) {
            throw "Required command missing from parsed ribbon: $path"
        }
        if (-not (Test-Path -LiteralPath $components[$path].ScriptPath -PathType Leaf)) {
            throw "Required command script is missing: $path"
        }
        if (-not $components[$path].HasValidIcons) {
            Write-Output "ICON REVIEW REQUIRED (no bundle-local icon): $path"
        }
    }
    if ($messages.Logs.Count -gt 0) {
        throw ("Parser warnings/errors:`n" + ($messages.Logs -join "`n"))
    }
    Write-Output "PASS: $Framework parser, Revit $RevitYear metadata, $($required.Count) required commands; no warnings/errors."
    Write-Output 'Offline discovery only; Revit startup, ribbon rendering, and command execution remain unverified.'
}
finally {
    [pyRevitExtensionParser.ExtensionParser]::ClearAllCaches()
    [pyRevitLabs.Configurations.PyRevitConfigStore]::Reset()
    [pyRevitLabs.NLog.LogManager]::Configuration = $previousLogging
}
