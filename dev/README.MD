"""PYTHONPATH environment variable must point to the "site-packages" 
"""directory, so modules installed with "pip" package manager, could be found and loaded."""

#pyrevit.py
""""""Utility to support pyRevit build and release workflows

<b>Usage:</b>
    {command_templates}

<b>  * Requirements:</b>
    Install these tools before starting the build process. Add the binary
    directory for these tools to your system PATH. Run `check` to test

    dotnet SDK              for building labs (https://dotnet.microsoft.com/download/dotnet)
    Visual Studio:          for building labs (https://visualstudio.microsoft.com/downloads/)
    └── msbuild                 building msi installers using Wix Tools
    └── certutil                managing signing certificate
    └── signtool                digitally signing binaries
    gcc                     for building sqlite package in telemetry server (http://mingw.org)
    go                      for building telemetry server (https://golang.org)
    Inno Setup Compiler     for buidling installers (https://jrsoftware.org/isinfo.php)
    └── iscc                    buidling installers from scripts
    choco                   for building and publishing choco packages (https://chocolatey.org)
    nuget                   for signing choco nuget package (https://www.nuget.org/downloads)
    Wix Tools               for building MSI installers (https://wixtoolset.org/releases/)
    pipenv                  for managing python virtual envs (https://pipenv.readthedocs.io/)
    python 3                for the build tools (https://www.python.org/downloads/)
    pygount                 for counting code lines (https://pypi.org/project/pygount/)
    git                     for creating release reports (https://git-scm.com)
    docker                  for telemetry server tests (https://www.docker.com/products/docker-desktop)

    Some of the commands call web APIs for necessary information.
    Access tokens must be set in env vars otherwise access will be
    limited to API rate limits:

    GITHUB_TOKEN            for accessing repo info on github
    AIRTABLE_TOKEN          for accessing shared tables on airtable

    Sign commands require certificate information on a series of
    env vars otherwise signing process will fail:

    CERTIFICATENAME         certificate name
    CERTIFICATESHA1         certificate fingerprint
    CERTIFICATE             certificate *.pfx contents in base64
    CERTIFICATEPASSWORD     certificate password"""
