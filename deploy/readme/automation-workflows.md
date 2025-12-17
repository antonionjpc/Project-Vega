# Project Vega Automation Workflows

This document describes the automation workflows implemented for the Project Vega repository, modeled after the continuous iteration workflows in pyrevitlabs/pyrevit.

## Overview

The automation system provides comprehensive CI/CD capabilities including continuous integration, nightly builds, releases, documentation deployment, code quality checks, and issue management.

## Workflows Implemented

### 1. Main CI/CD Workflow (`.github/workflows/main.yml`)

**Triggers:**
- Push to `main` or `develop` branches
- Pull requests to `main` branch
- Manual trigger via workflow_dispatch

**Features:**
- Cross-platform builds (Windows-based for Revit compatibility)
- Python 3.12 environment setup
- Build environment validation
- Automatic version management (WIP vs Release builds)
- Build artifacts generation
- Release creation for main branch builds
- Automatic tagging and version incrementing
- Issue thread notifications

**Build Process:**
1. Environment setup and validation
2. Copyright and build info updates
3. Product building using `python dev/pyrevit.py build products`
4. Installer creation using `python dev/pyrevit.py build installers`
5. Artifact upload and release publishing

### 2. Nightly Build Workflow (`.github/workflows/nightly.yml`)

**Triggers:**
- Scheduled daily at 2 AM UTC
- Manual trigger via workflow_dispatch

**Features:**
- Builds from `develop` branch
- Creates pre-release versions tagged as `nightly-{run_number}-{date}`
- Generates build reports with changelog
- Retains only last 7 nightly releases
- 7-day artifact retention

### 3. Release Workflow (`.github/workflows/release.yml`)

**Triggers:**
- Push of version tags (v*)
- Manual trigger with version input

**Features:**
- Full release pipeline with comprehensive packaging
- Support for pre-release marking
- Release notes generation
- Documentation deployment
- Automatic PR creation for develop branch sync
- Release archive creation

**Release Artifacts (Preferred Distribution):**

- Inner package: `JPCVega-<version>.zip` (contains Extensions/, docs/, site-packages/)
- Single-file distribution: `Deploy-Vega-<version>.zip` (the entire `deploy/` folder contents)
- Optional: traditional build artifacts under `dist/`

```mermaid
flowchart TD
  T[Tag vX.Y.Z or workflow_dispatch] --> B[Build products & installers]
  B --> P1[Create JPCVega-<ver>.zip\n(Extensions/, docs/, site-packages/)]
  P1 --> P2[Create Deploy-Vega-<ver>.zip\n(from deploy/ contents)]
  P2 --> R[Publish GitHub Release\nUpload inner + single-file zips]
```

### 4. Documentation Workflow (`.github/workflows/docs.yml`)

#### Triggers (docs.yml)

- Push to `main` or `develop` branches (docs changes)
- Pull requests to `main` (docs changes)
- Manual trigger

#### Features (docs.yml)

- MkDocs-based documentation building
- GitHub Pages deployment for main branch
- Artifact upload for development builds
- Material theme with mkdocstrings integration

### 5. Code Quality Workflow (`.github/workflows/code-quality.yml`)

#### Triggers (code-quality.yml)

- Push to `main` or `develop` branches (Python files)
- Pull requests (Python files)
- Manual trigger

#### Features (code-quality.yml)

- **Black** for code formatting checks
- **Ruff** for fast Python linting
- **MyPy** for type checking (warnings allowed)
- **Pylint** for code quality analysis (warnings allowed)
- **Bandit** for security vulnerability scanning
- **Safety** for dependency vulnerability checks
- Quality reports generation and upload

### 6. Issue Management Workflow (`.github/workflows/issue-management.yml`)

#### Triggers (issue-management.yml)

- Issues opened, edited, or reopened
- Issue comments created

#### Features (issue-management.yml)

- Automatic triage labeling for new issues
- Auto-labeling for bug reports and feature requests
- Welcome messages for first-time contributors
- Reaction-based feedback acknowledgment

### 7. Stale Issues Workflow (`.github/workflows/stale-issues.yml`)

#### Triggers (stale-issues.yml)

- Scheduled daily at 1 AM UTC
- Manual trigger

#### Features (stale-issues.yml)

- Marks issues stale after 60 days of inactivity
- Closes stale issues after 7 additional days
- Marks PRs stale after 30 days of inactivity
- Closes stale PRs after 7 additional days
- Exempts pinned, security, and important labels
- Removes stale label when updated

## Build System Integration

The workflows integrate with the existing pyRevit build system:

### Available Build Commands

- `python dev/pyrevit.py check` - Validate build environment
- `python dev/pyrevit.py build products` - Build all projects
- `python dev/pyrevit.py build installers` - Create installers
- `python dev/pyrevit.py set year` - Update copyright
- `python dev/pyrevit.py set build <type>` - Set build type (wip/release/nightly)
- `python dev/pyrevit.py set version <ver>` - Set version number
- `python dev/pyrevit.py report changelog` - Generate changelog
- `python dev/pyrevit.py report releasenotes` - Generate release notes

### Environment Requirements

The build system requires several tools (primarily for Windows builds):
- Python 3.12+ with specific packages (docopt, requests, pygount, etc.)
- .NET SDK 8.0
- MSBuild (for Windows builds)
- Git for version control and changelog generation

## Environment Variables and Secrets

### Required Secrets

- `GITHUB_TOKEN` - For GitHub API access (auto-provided)

### Optional Secrets (for enhanced functionality)

- `CERTIFICATE` - Code signing certificate
- `CERTIFICATEPASSWORD` - Certificate password
- `CERTIFICATESHA1` - Certificate fingerprint
- `CERTIFICATENAME` - Certificate name

## Branch Strategy

The automation follows a Git Flow-inspired branching model:

- **`main`** - Production-ready releases
- **`develop`** - Integration branch for development
- **Feature branches** - Individual feature development
- **Release branches** - Release preparation (via PRs to main)

## Artifact Management

### Build Artifacts

- **Main builds**: 30-day retention for debugging and deployment
- **Nightly builds**: 7-day retention for quick testing
- **Release builds**: Permanent retention via GitHub Releases

### Documentation

- **Development**: Uploaded as artifacts for review
- **Production**: Deployed to GitHub Pages from main branch

## Usage Guidelines

### For Developers
1. Create feature branches from `develop`
2. Open PRs to `develop` for feature integration
3. Use PR to `main` from `develop` for releases
4. Manual releases can be triggered with version tags or workflow dispatch

### For Maintainers
1. Monitor build status and quality reports
2. Review and manage stale issues/PRs
3. Coordinate releases through the main branch
4. Configure repository secrets for enhanced functionality

## Monitoring and Notifications

- Build status visible in GitHub Actions tab
- Failed builds create issue notifications
- Release notifications sent to issue threads
- Quality reports uploaded as artifacts
- Email notifications for workflow failures (configurable)

## Future Enhancements

Potential improvements:
1. Code signing integration with certificates
2. Dependency vulnerability automated fixes
3. Performance benchmarking
4. Integration testing with Revit environments
5. Slack/Teams notifications
6. Advanced security scanning
7. Deployment to package repositories

This automation system provides a robust foundation for continuous integration and delivery while maintaining the flexibility to adapt to project-specific needs.