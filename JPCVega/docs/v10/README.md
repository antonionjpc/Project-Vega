# V10 Archive - Legacy PowerShell Scripts

This directory contains the previous versions of PowerShell scripts that were used for documentation generation before the optimization phase.

## Files Archived:

### `Generate-DirectoryDocs.ps1`
- **Description**: The original documentation generation script
- **Status**: Superseded by `Generate-DirectoryDocs-Optimized.ps1` in parent directory
- **Performance**: ~30+ seconds execution time with extensive debug output
- **Features**: Full YAML processing, comprehensive debugging, original implementation

### `Generate-DirectoryDocs-Original.ps1` 
- **Description**: Backup copy of the original script (identical to Generate-DirectoryDocs.ps1)
- **Purpose**: Safety backup created during optimization process
- **Status**: Archive copy for reference

### `Build-RemoteIndex.ps1`
- **Description**: Legacy script for building remote documentation index
- **Status**: Superseded by optimized workflow
- **Purpose**: Historical reference

### `generate-simplified-icons.ps1`
- **Description**: Utility script for icon processing
- **Status**: Legacy utility
- **Purpose**: Icon management for older documentation versions

## Current Active Script:
The active, optimized script is located in the parent directory:
- `../Generate-DirectoryDocs-Optimized.ps1` - **Use this for all future documentation generation**

## Performance Comparison:
- **Legacy Scripts**: 30+ seconds execution time
- **Optimized Script**: <1 second execution time (97% improvement)

## Migration Date:
**August 14, 2025** - Scripts archived as part of optimization cleanup

---
**Note**: All future changes and improvements should be made to the optimized script in the parent directory. These archived scripts are kept for historical reference and fallback purposes only.
