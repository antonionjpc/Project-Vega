param()

Add-Type -AssemblyName System.Drawing

function New-ThemeIconPng {
    param(
        [string]$Path,
        [System.Drawing.Color]$FrameColor
    )

    $bmp = New-Object System.Drawing.Bitmap(32,32,[System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.Clear([System.Drawing.Color]::Transparent)

    # Frame
    $pen = New-Object System.Drawing.Pen $FrameColor, 2
    $g.DrawRectangle($pen, 3, 4, 26, 24)

    # Title bar
    $brushFrame = New-Object System.Drawing.SolidBrush $FrameColor
    $g.FillRectangle($brushFrame, 3, 4, 26, 4)

    # Three theme stripes (accent/info/success)
    $accent = [System.Drawing.Color]::FromArgb(255, 240, 171, 255) # #F0ABFF
    $info   = [System.Drawing.Color]::FromArgb(255,  79, 195, 247) # #4FC3F7
    $succ   = [System.Drawing.Color]::FromArgb(255, 129, 199, 132) # #81C784

    $brushAccent = New-Object System.Drawing.SolidBrush $accent
    $brushInfo   = New-Object System.Drawing.SolidBrush $info
    $brushSucc   = New-Object System.Drawing.SolidBrush $succ

    # Bars inside the frame
    $g.FillRectangle($brushAccent, 6, 11, 22, 4)
    $g.FillRectangle($brushInfo,   6, 17, 22, 4)
    $g.FillRectangle($brushSucc,   6, 23, 22, 4)

    # Save
    $bmp.Save($Path, [System.Drawing.Imaging.ImageFormat]::Png)

    $pen.Dispose();
    $brushFrame.Dispose();
    $brushAccent.Dispose();
    $brushInfo.Dispose();
    $brushSucc.Dispose();
    $g.Dispose();
    $bmp.Dispose()
}

$here = Split-Path -Parent $MyInvocation.MyCommand.Path

# Light UI icon (dark frame)
$darkFrame = [System.Drawing.Color]::FromArgb(255,34,34,34)
New-ThemeIconPng -Path (Join-Path $here 'icon.png') -FrameColor $darkFrame

# Dark UI icon (light frame)
$lightFrame = [System.Drawing.Color]::FromArgb(255,242,242,242)
New-ThemeIconPng -Path (Join-Path $here 'icon.dark.png') -FrameColor $lightFrame

Write-Host "Wrote: icon.png, icon.dark.png"