<#
.SYNOPSIS
Checks the shipped IronPython engines and embedded standard libraries outside Revit.
.DESCRIPTION
Run each framework/engine combination in a fresh PowerShell process. Does not
execute extension scripts, discover user configuration, or change Revit attachments.
#>
[CmdletBinding()]
param(
    [ValidateSet('netcore', 'netfx')]
    [string]$Framework = 'netcore',
    [ValidateSet('IPY2712PR', 'IPY342')]
    [string]$Engine = 'IPY2712PR'
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

if (($Framework -eq 'netcore' -and $PSVersionTable.PSEdition -ne 'Core') -or
    ($Framework -eq 'netfx' -and $PSVersionTable.PSEdition -ne 'Desktop')) {
    throw 'Use pwsh for netcore or Windows PowerShell (powershell.exe) for netfx.'
}

$root = Split-Path -Parent $PSScriptRoot
$enginePath = Join-Path $root "bin\$Framework\engines\$Engine"
$prefix = ''
$resourceSuffix = 'python_342_lib.zip'
$expectedVersion = @(3, 4, 2)
if ($Engine -eq 'IPY2712PR') {
    $prefix = 'pyRevitLabs.'
    $resourceSuffix = 'python_2712pr_lib.zip'
    $expectedVersion = @(2, 7, 12)
}

foreach ($name in @('Microsoft.Scripting', 'Microsoft.Dynamic', 'IronPython', 'IronPython.Modules')) {
    [Reflection.Assembly]::LoadFrom((Join-Path $enginePath "$prefix$name.dll")) | Out-Null
}
$loader = [Reflection.Assembly]::LoadFrom((Join-Path $enginePath 'pyRevitLoader.dll'))
$resources = @($loader.GetManifestResourceNames() | Where-Object {
    $_.EndsWith($resourceSuffix, [StringComparison]::OrdinalIgnoreCase)
})
if ($resources.Count -ne 1) {
    throw "Expected one embedded $resourceSuffix resource; found $($resources.Count)."
}

$python = [IronPython.Hosting.Python]::CreateEngine()
try {
    $sitePackages = Join-Path $root 'site-packages'
    $searchPaths = [Collections.Generic.List[string]]::new()
    $searchPaths.Add($sitePackages)
    $python.SetSearchPaths($searchPaths)
    $scope = $python.CreateScope()
    $scope.SetVariable('_stdlib_importer',
        [IronPython.Modules.ResourceMetaPathImporter]::new($loader, $resources[0]))
    $scope.SetVariable('_site_packages', $sitePackages)
    $scope.SetVariable('_expected_version', $expectedVersion)
    $python.Execute(@'
import sys
sys.meta_path.append(_stdlib_importer)

import os
import ntpath
import warnings
import json
import io
import xlsxwriter
import xlrd

assert tuple(sys.version_info[:3]) == tuple(_expected_version), sys.version
assert ntpath.basename(r"C:\Vega\probe.xlsx") == "probe.xlsx"
assert json.loads(json.dumps({"engine": sys.version_info[0]}))["engine"] == _expected_version[0]
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    warnings.warn("Vega embedded stdlib probe", UserWarning)
    assert len(caught) == 1, "warnings did not capture the probe warning"

for package in (xlsxwriter, xlrd):
    actual = os.path.normcase(os.path.abspath(package.__file__))
    expected = os.path.normcase(os.path.abspath(_site_packages)) + os.sep
    assert actual.startswith(expected), "Package loaded outside Vega: " + actual

buffer = io.BytesIO()
workbook = xlsxwriter.Workbook(buffer, {"in_memory": True})
sheet = workbook.add_worksheet("Export")
headers = ["ElementId", "Length [m]", "Enabled", "Disabled", "Comments"]
values = ["9007199254740993", 123.5, "Yes", "No", u"Caf\u00e9 \u6771\u4eac"]
sheet.write_row(0, 0, headers)
sheet.write_row(1, 0, values)
workbook.close()
payload = buffer.getvalue()
assert len(payload) > 0, "Workbook is empty"
# xlrd uses cStringIO on Python 2, which requires str rather than IronPython's bytes.
if sys.version_info[0] == 2:
    payload = str(payload)
reader = xlrd.open_workbook(file_contents=payload)
try:
    assert reader.sheet_names() == ["Export"], reader.sheet_names()
    result = reader.sheet_by_name("Export")
    assert (result.nrows, result.ncols) == (2, 5), (result.nrows, result.ncols)
    assert result.row_values(0) == headers, result.row_values(0)
    assert result.row_values(1) == values, result.row_values(1)
    assert list(result.row_types(1)) == [
        xlrd.XL_CELL_TEXT, xlrd.XL_CELL_NUMBER, xlrd.XL_CELL_TEXT,
        xlrd.XL_CELL_TEXT, xlrd.XL_CELL_TEXT
    ], result.row_types(1)
finally:
    reader.release_resources()
    buffer.close()
'@, $scope) | Out-Null
    Write-Output "PASS: $Framework / $Engine embedded stdlib (os, ntpath, warnings, json) and in-memory XLS round-trip."

    $files = @(
        foreach ($extension in @('JPC Config', 'JPC Admin', 'JPC Vega')) {
            $extensionPath = Join-Path $root "extensions\$extension.extension"
            $extensionFiles = @(Get-ChildItem -LiteralPath $extensionPath -Filter '*.py' -Recurse -File)
            if ($extensionFiles.Count -eq 0) {
                throw "No Python scripts found in $extensionPath."
            }
            $extensionFiles
        }
    ) | Sort-Object -Property FullName
    $failures = [Collections.Generic.List[string]]::new()
    foreach ($file in $files) {
        try {
            $source = $python.CreateScriptSourceFromFile(
                $file.FullName, [Text.Encoding]::UTF8, [Microsoft.Scripting.SourceCodeKind]::File)
            $source.Compile() | Out-Null
        }
        catch {
            $relative = $file.FullName.Substring($root.Length + 1)
            $failures.Add("$relative : $($_.Exception.Message)")
        }
    }
    if ($failures.Count -gt 0) {
        throw ("$Framework / $Engine : $($failures.Count) of $($files.Count) scripts failed compile-only validation:`n" +
            ($failures -join "`n"))
    }
    Write-Output "PASS: $($files.Count) retained extension Python files compiled with $Engine; none executed."
    Write-Output "Host: PowerShell $($PSVersionTable.PSVersion), CLR $([Environment]::Version)."
    Write-Output 'Offline imports, workbook I/O, and compilation only; Revit startup and command execution remain unverified.'
}
catch {
    $formatter = [Microsoft.Scripting.Hosting.ScriptEngine].GetMethod('GetService').
        MakeGenericMethod([Microsoft.Scripting.Hosting.ExceptionOperations]).Invoke($python, @(, @()))
    throw $formatter.FormatException($_.Exception.GetBaseException())
}
finally {
    $python.Runtime.Shutdown()
}
