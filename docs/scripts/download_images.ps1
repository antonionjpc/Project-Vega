param(
  [Parameter(Mandatory=$true)][string]$ManifestPath = "docs/scripts/images-manifest.json",
  [Parameter(Mandatory=$false)][string]$OutputDir = "docs/ACC-Transition-Presentation/slides/images"
)

Write-Host "Reading manifest from: $ManifestPath"
if (-not (Test-Path $ManifestPath)) { Write-Error "Manifest file not found."; exit 1 }

$manifest = Get-Content $ManifestPath -Raw | ConvertFrom-Json

if (-not (Test-Path $OutputDir)) { New-Item -ItemType Directory -Path $OutputDir | Out-Null }

foreach ($item in $manifest.images) {
  $url = $item.url
  $file = Join-Path $OutputDir $item.filename
  $license = $item.license
  $source = $item.source
  $attribution = $item.attribution

  if (-not $url -or -not $item.filename) { Write-Warning "Skipping invalid item: $item"; continue }

  Write-Host "Downloading: $url -> $file"
  try {
    Invoke-WebRequest -Uri $url -OutFile $file -UseBasicParsing -TimeoutSec 60
    # Write a sidecar metadata file for attribution/compliance
    $meta = @{ url = $url; source = $source; license = $license; attribution = $attribution; downloaded = (Get-Date).ToString("o") }
    ($meta | ConvertTo-Json -Depth 4) | Set-Content -Path "$file.json" -Encoding UTF8
  }
  catch {
    Write-Warning "Failed to download. URL=$url"
  }
}

Write-Host "Done. Images saved to: $OutputDir"