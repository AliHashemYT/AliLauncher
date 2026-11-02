[CmdletBinding()]
param([string]$DependencyDirectory = '')
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
if (!$DependencyDirectory) { $DependencyDirectory = Join-Path $projectRoot '.deps' }
$DependencyDirectory = [IO.Path]::GetFullPath($DependencyDirectory)
$lock = Get-Content -LiteralPath (Join-Path $projectRoot 'native/ps4/dependencies.lock.json') -Raw | ConvertFrom-Json
$archive = Join-Path $DependencyDirectory 'openorbis-0.5.4-llvm18.tar.gz'
$destination = Join-Path $DependencyDirectory 'openorbis-0.5.4'
New-Item -ItemType Directory -Force -Path $DependencyDirectory | Out-Null
if (!(Test-Path -LiteralPath $archive)) {
    $ProgressPreference = 'SilentlyContinue'
    Invoke-WebRequest $lock.openorbis.url -OutFile $archive
}
$actual = (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant()
if ($actual -ne $lock.openorbis.sha256) { throw "OpenOrbis SHA256 mismatch. Remove the archive and retry: $archive" }
if (!(Test-Path -LiteralPath (Join-Path $destination 'lib/crt1.o'))) {
    New-Item -ItemType Directory -Force -Path $destination | Out-Null
    & tar -xzf $archive -C $destination --strip-components=2
    if ($LASTEXITCODE -ne 0) { throw 'OpenOrbis extraction failed.' }
}
Write-Host "OpenOrbis 0.5.4 verified: $destination"
Write-Host 'Set OO_PS4_TOOLCHAIN to this path, or use scripts/build-ps4.ps1 with its default local dependency path.'
