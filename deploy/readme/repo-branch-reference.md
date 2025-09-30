# Repository Branch Reference

## Repo Branch Flow

deploy --> Vega-<version>/deploy/.. --> develop --> main

patch --> Vega-<version>/deploy/.. --> develop --> main

minor --> Vega-<version>/deploy/.. --> develop --> main

major --> Vega-<version>/deploy/.. --> develop --> main


## Semantic Versioning 

major.minor.patch/nightly

## Branches

### deploy

installation scripts, dependencies, revit configs, and install readme/notes files

### patch

critical fixes and updates

### minor

improvements to icons, interface, workflows, etc.

### major

restructuring of directories, automation workflows, deployment dependencies/methods, new tools, etc.

### Vega-major.minor.patch/nightly

working repository for next release

### develop

source for nightly build automations and release packages

### main

stable release branch; only updated via PR from develop branch. Pushes to this branch trigger the release build automation.

See also: [automation-workflows.md](./automation-workflows.md) for how branches integrate with CI/CD.
