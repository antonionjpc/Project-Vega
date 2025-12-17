# Automation Setup Guide

This guide helps developers and maintainers set up and use the automation workflows in Project Vega. See also: [automation-workflows.md](./automation-workflows.md).

## Quick Start

### 1. Enable GitHub Actions

The workflows are automatically enabled when this code is merged. GitHub Actions will start running on the next push or PR.

### 2. Configure Repository Settings

#### Branch Protection (Recommended)

1. Go to Settings → Branches
2. Add protection rule for `main`:
   - Require pull request reviews
   - Require status checks (select the CI build check)
   - Require branches to be up to date
   - Restrict pushes to main

#### GitHub Pages (for Documentation)

1. Go to Settings → Pages
2. Source: "GitHub Actions"
3. Documentation will be available at `https://anorsworthy.github.io/Project-Vega/`

### 3. Repository Secrets (Optional)

Add these in Settings → Secrets and variables → Actions:

- `CERTIFICATE` - Base64 encoded code signing certificate (.pfx file)
- `CERTIFICATEPASSWORD` - Password for the certificate
- `CERTIFICATESHA1` - SHA1 fingerprint of the certificate
- `CERTIFICATENAME` - Display name of the certificate

## Development Workflow

### Working with Branches

```bash
# Create feature branch from develop
git checkout develop
git pull origin develop
git checkout -b feature/my-new-feature

# Work on your feature...
git add .
git commit -m "Add new feature"
git push origin feature/my-new-feature

# Create PR to develop branch
# Automation will run code quality checks and build tests
```

### Code Quality

Before pushing, run local checks:

```bash
# Format code
black pyrevitlib/ dev/

# Fix linting issues
ruff check --fix pyrevitlib/ dev/

# Check types (optional)
mypy pyrevitlib/ --ignore-missing-imports
```

### Triggering Builds

- **Automatic**: Push to main/develop or create PR
- **Manual**: Go to Actions tab → Select workflow → "Run workflow"
- **Nightly**: Runs automatically at 2 AM UTC daily
- **Release**: Push a version tag or use manual release workflow

## Release Process

### Automatic Release (via PR)

1. Create PR from `develop` to `main`
2. Automation detects this as a release build
3. Review and merge the PR
4. Release is automatically created with installers

### Manual Release

1. Go to Actions → Release workflow → "Run workflow"
2. Enter version number (e.g., "1.2.3")
3. Choose if it's a pre-release
4. Workflow creates the release

### Version Tags

Tag format: `v1.2.2`

```bash
git tag v1.2.2
git push origin v1.2.2
```

## Monitoring

### Build Status

- Check the Actions tab for build status
- Green checkmark = successful build
- Red X = failed build (click for details)

### Artifacts

- Build artifacts are available in the Actions tab
- Click on a workflow run → Scroll to "Artifacts"
- Download for testing or debugging

### Reports

Quality and security reports are uploaded as artifacts:

- Code quality reports
- Security scan results
- Build logs

## Troubleshooting

### Common Issues

#### Build Failures

1. Check the build logs in Actions tab
2. Look for error messages in the failing step
3. Common causes:
   - Python syntax errors
   - Missing dependencies
   - Build environment issues

#### Code Quality Failures

1. Run `black` to fix formatting
2. Run `ruff check --fix` to fix linting
3. Address any remaining issues manually

#### Permission Issues

1. Ensure GitHub token has necessary permissions
2. Check repository settings for restricted branches
3. Verify secrets are correctly configured

#### Windows-Specific Build Tools

The full build requires Windows tools:

- MSBuild (Visual Studio)
- Inno Setup Compiler
- Code signing tools
- Chocolatey (for package publishing)

For development on other platforms, use the limited build mode.

### Getting Help

1. Check existing workflow logs for similar issues
2. Review the automation documentation
3. Create an issue with build logs and error details

## Maintenance

### Regular Tasks

- Monitor stale issues/PRs (automated cleanup runs daily)
- Review security reports from code quality workflow
- Update dependencies periodically
- Manage nightly build retention (automated)

### Workflow Updates

When modifying workflows:

1. Test changes in a feature branch first
2. Use `workflow_dispatch` triggers for testing
3. Monitor first few runs after changes
4. Document any new requirements or secrets

### Dependency Updates

Use Dependabot for automated dependency updates:

1. Dependabot will create PRs for outdated dependencies
2. Review and test the updates
3. Merge if all checks pass

## Advanced Configuration

### Custom Build Types

Modify `dev/pyrevit.py` to add new build types:

```python
# Add to set build command
if build_type == "custom":
    # Custom build logic here
    pass
```

### Additional Quality Checks

Add new tools to the code quality workflow:

```yaml
- name: Run Custom Linter
  run: |
    custom-linter pyrevitlib/
```

### Notification Integrations

Add Slack/Teams notifications:

```yaml
- name: Notify Team
  if: failure()
  uses: slack-notify-action@v1
  with:
    webhook: ${{ secrets.SLACK_WEBHOOK }}
```

This setup provides a robust development environment with automated quality assurance and deployment capabilities.
