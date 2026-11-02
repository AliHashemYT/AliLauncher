[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$archive = Join-Path $root '.deps/downloads/shadps4-win64-sdl-0.19.0.zip'
$destination = Join-Path $root '.deps/shadps4-0.19.0'
$expected = 'b9600602a809b7cb4aaf29cbeb0917d32caecf27bc5a9232df76200fbf80c017'
New-Item -ItemType Directory -Force -Path (Split-Path $archive -Parent) | Out-Null
if (!(Test-Path -LiteralPath $archive)) {
    Invoke-WebRequest -Uri 'https://github.com/shadps4-emu/shadPS4/releases/download/v.0.19.0/shadps4-win64-sdl-0.19.0.zip' -OutFile $archive
}
if ((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expected) {
    throw 'Official shadPS4 release archive SHA256 mismatch.'
}
if (!(Test-Path -LiteralPath (Join-Path $destination 'shadPS4.exe'))) {
    Expand-Archive -LiteralPath $archive -DestinationPath $destination -Force
}
Write-Output "Verified shadPS4 0.19.0: $destination"
