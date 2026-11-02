[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$lock = Get-Content -LiteralPath (Join-Path $projectRoot 'native/mesa/source.lock.json') -Raw | ConvertFrom-Json
$archive = Join-Path $projectRoot ".deps/downloads/mesa-$($lock.version).tar.xz"
New-Item -ItemType Directory -Force -Path (Split-Path $archive -Parent) | Out-Null
if (!(Test-Path -LiteralPath $archive)) {
    # Use Windows' certificate validation. Never disable TLS verification.
    Invoke-WebRequest -Uri $lock.url -OutFile $archive
}
$actualHash = (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant()
if ($actualHash -ne $lock.sha256) { throw "Mesa source archive hash mismatch: $actualHash" }
Write-Output "Verified Mesa $($lock.version) source: $archive"
