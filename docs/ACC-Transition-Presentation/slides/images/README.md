# Presentation Images & Attribution

Place all presentation images in this folder and maintain a JSON sidecar metadata file for each (created by the download script) containing:

- `url`: original image URL
- `source`: publisher or page name
- `license`: license type (e.g., CC BY 4.0, Autodesk terms of use)
- `attribution`: text required by the license
- `downloaded`: timestamp

## Compliance Guidance

- Prefer images you own (screenshots from your ACC environment) or assets with explicit permission.
- If using third-party images, ensure license allows reuse in presentations. Many product docs are copyrighted; use links or request permission.
- Keep attribution clear in speaker notes or an appendix slide.

## Download Script

Use the PowerShell script to download permitted images and generate sidecar metadata files.

```powershell
# From repo root
pwsh -File docs/scripts/download_images.ps1 -ManifestPath docs/scripts/images-manifest.json -OutputDir docs/ACC-Transition-Presentation/slides/images
```

## Optional: Automated Screenshots (ACC)

Consider using a Playwright script to capture consistent screenshots from your ACC environment (requires credentials and consent).

- Benefits: up-to-date UI, avoids copyright issues.
- Store resulting images here (slides/images).

## Referencing in Slides

- Inline image: `<img class="img-stretch" src="images/acc-folders.png" alt="ACC folders" />`
- Background image: `<section data-background-image="images/change-visualization.png" data-background-size="contain" data-background-position="center">...</section>`
