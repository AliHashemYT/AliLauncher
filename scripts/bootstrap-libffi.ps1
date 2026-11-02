[CmdletBinding()]
param([string]$DependencyDirectory='')
$ErrorActionPreference='Stop'
$libffiRoot=Split-Path $PSScriptRoot -Parent
if(!$DependencyDirectory) {$DependencyDirectory=Join-Path $libffiRoot '.deps'}
$DependencyDirectory=[IO.Path]::GetFullPath($DependencyDirectory)
$libffiLock=Get-Content -LiteralPath (Join-Path $libffiRoot 'native/libffi/dependency.lock.json') -Raw | ConvertFrom-Json
$libffiDownloads=Join-Path $DependencyDirectory 'downloads'
New-Item -ItemType Directory -Force -Path $libffiDownloads | Out-Null
$libffiArchive=Join-Path $libffiDownloads "libffi-$($libffiLock.version).tar.gz"
if(!(Test-Path -LiteralPath $libffiArchive)) {
    Invoke-WebRequest -Uri $libffiLock.sourceUrl -OutFile $libffiArchive
}
$libffiHash=(Get-FileHash -LiteralPath $libffiArchive -Algorithm SHA256).Hash.ToLowerInvariant()
if($libffiHash -ne $libffiLock.archiveSha256) {throw "libffi archive SHA-256 mismatch: $libffiHash"}
& tar -xzf $libffiArchive -C $DependencyDirectory
if($LASTEXITCODE -ne 0) {throw 'libffi source extraction failed'}
$libffiSource=Join-Path $DependencyDirectory "libffi-$($libffiLock.version)"
if(!(Test-Path -LiteralPath (Join-Path $libffiSource 'src/x86/unix64.S'))) {throw 'libffi source tree is incomplete'}
Write-Host "Verified libffi $($libffiLock.version) source: $libffiSource"
