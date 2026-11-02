param([string]$ClientId = '', [switch]$NoBrowser)
$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Executable = Join-Path $ProjectRoot 'build/ps4java-launcher.exe'
if (-not (Test-Path -LiteralPath $Executable)) { & (Join-Path $PSScriptRoot 'build-desktop.ps1') }
Push-Location -LiteralPath $ProjectRoot
try {
  $Arguments = @('--serve')
  if ($ClientId) { $Arguments += @('--client-id',$ClientId) }
  if ($NoBrowser) { $Arguments += '--no-browser' }
  & $Executable @Arguments
} finally { Pop-Location }
