[CmdletBinding()]
param(
    [ValidateSet('foundation','extended','zero-core')] [string]$Scope='zero-core',
    [int]$Jobs=4,
    [switch]$SkipMath,
    [string]$SourceDirectory='',
    [string]$OutputDirectory=''
)
$ErrorActionPreference='Stop'
$projectRoot=Split-Path $PSScriptRoot -Parent
$arguments=@((Join-Path $projectRoot 'native/openjdk/compile-native.py'),'--scope',$Scope,'--jobs',"$Jobs")
if ($SkipMath) { $arguments+='--skip-math' }
if ($SourceDirectory) { $arguments+=@('--source',[IO.Path]::GetFullPath($SourceDirectory)) }
if ($OutputDirectory) { $arguments+=@('--output',[IO.Path]::GetFullPath($OutputDirectory)) }
& python @arguments
if ($LASTEXITCODE -ne 0) { throw 'OpenJDK component build failed before completing its report.' }
Write-Host 'Review compile-report.json: individual blocked units are expected while the Orbis port is incomplete.'
Write-Host 'libhotspot-orbis-components.a is an incomplete component archive, not libjvm.so and not a Java runtime.'
