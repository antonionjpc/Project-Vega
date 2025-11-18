<#!
Generates TestWindow pushbutton icons (light + dark variants) with optional accent bars.
Usage:
    pwsh -File make-icons.ps1               # basic frame + title bar + X
    pwsh -File make-icons.ps1 -AccentHex '#F0ABFF','#4FC3F7','#81C784'
    pwsh -File make-icons.ps1 -Force         # overwrite existing icons
!>
param(
    [string[]]$AccentHex = @(),
    [switch]$Force
)

Add-Type -AssemblyName System.Drawing

function New-IconPng {
    param(
        [string]$Path,
        [System.Drawing.Color]$GlyphColor,
        [System.Drawing.Color[]]$AccentColors
    )
    if ((Test-Path $Path) -and -not $Force) { return }

    $bmp = New-Object System.Drawing.Bitmap(32,32,[System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    try {
        $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
        $g.Clear([System.Drawing.Color]::Transparent)

        # Frame
        $pen = New-Object System.Drawing.Pen $GlyphColor, 2
        $g.DrawRectangle($pen, 4, 6, 24, 20)

        # Title bar
        $brush = New-Object System.Drawing.SolidBrush $GlyphColor
        $g.FillRectangle($brush, 4, 6, 24, 5)

        # Close 'X'
        $g.DrawLine($pen, 24, 8, 26, 10)
        $g.DrawLine($pen, 26, 8, 24, 10)

        # Optional accent stripes (max 3) below title bar
        if ($AccentColors.Count -gt 0) {
            $stripeY = 13
            foreach ($col in $AccentColors | Select-Object -First 3) {
                $stripeBrush = New-Object System.Drawing.SolidBrush $col
                $g.FillRectangle($stripeBrush, 6, $stripeY, 20, 3)
                $stripeY += 5
                $stripeBrush.Dispose()
            }
        }

        # Save
        $bmp.Save($Path, [System.Drawing.Imaging.ImageFormat]::Png)
    }
    finally {
        if ($pen) { $pen.Dispose() }
        if ($brush) { $brush.Dispose() }
        $g.Dispose(); $bmp.Dispose()
    }
}

function Convert-HexToColor {
    param([string]$Hex)
    $hex = $Hex.TrimStart('#')
    if ($hex.Length -eq 6) {
        $r = [Convert]::ToInt32($hex.Substring(0,2),16)
        $g = [Convert]::ToInt32($hex.Substring(2,2),16)
        $b = [Convert]::ToInt32($hex.Substring(4,2),16)
        return [System.Drawing.Color]::FromArgb(255,$r,$g,$b)
    }
    throw "Invalid hex color: $Hex"
}

$accentColors = @()
foreach ($h in $AccentHex) {
    try { $accentColors += (Convert-HexToColor -Hex $h) } catch { Write-Warning $_ }
}

$here = Split-Path -Parent $MyInvocation.MyCommand.Path

# Light UI icon (dark glyphs)
$darkGlyph = [System.Drawing.Color]::FromArgb(255,34,34,34)
New-IconPng -Path (Join-Path $here 'icon.png') -GlyphColor $darkGlyph -AccentColors $accentColors

# Dark UI icon (light glyphs)
$lightGlyph = [System.Drawing.Color]::FromArgb(255,242,242,242)
New-IconPng -Path (Join-Path $here 'icon.dark.png') -GlyphColor $lightGlyph -AccentColors $accentColors

Write-Host "Wrote: icon.png, icon.dark.png (Force: $Force) AccentCount: $($accentColors.Count)"
