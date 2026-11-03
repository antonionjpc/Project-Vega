
$ErrorActionPreference = 'Stop';

$toolsDir   = "$(Split-Path -parent $MyInvocation.MyCommand.Definition)"
$url64 = 'https://github.com/pyrevitlabs/pyRevit/releases/download/v7.0.0.26278%2B2233/pyRevit_CLI_7.0.0.26278_admin_signed.exe'

$packageArgs = @{
    packageName    = $env:ChocolateyPackageName
    unzipLocation  = $toolsDir
    fileType       = 'exe'
    url64bit       = $url64

    softwareName   = 'pyrevit-cli*'

    checksum64     = 'BFBDD77A89CF026E215D124A90A4D1EDD594286CD7354F97D9843C3495492B46'
    checksumType64 = 'sha256'

    silentArgs     = "/VERYSILENT"
    validExitCodes = @(0, 3010, 1641)
}

Install-ChocolateyPackage @packageArgs










    







