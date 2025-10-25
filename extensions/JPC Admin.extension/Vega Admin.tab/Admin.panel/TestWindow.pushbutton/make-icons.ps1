param()

Add-Type -AssemblyName System.Drawing

function New-IconPng {
    param(
        [string]$Path,
        [System.Drawing.Color]$GlyphColor
    )

    $bmp = New-Object System.Drawing.Bitmap(32,32,[System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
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

    # Save
    $bmp.Save($Path, [System.Drawing.Imaging.ImageFormat]::Png)

    $pen.Dispose(); $brush.Dispose(); $g.Dispose(); $bmp.Dispose()
}

$here = Split-Path -Parent $MyInvocation.MyCommand.Path

# Light UI icon (dark glyphs)
$darkGlyph = [System.Drawing.Color]::FromArgb(255,34,34,34)
New-IconPng -Path (Join-Path $here 'icon.png') -GlyphColor $darkGlyph

# Dark UI icon (light glyphs)
$lightGlyph = [System.Drawing.Color]::FromArgb(255,242,242,242)
New-IconPng -Path (Join-Path $here 'icon.dark.png') -GlyphColor $lightGlyph

Write-Host "Wrote: icon.png, icon.dark.png"
