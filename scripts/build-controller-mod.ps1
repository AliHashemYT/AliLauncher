[CmdletBinding()]
param([string]$JavaHome='', [switch]$Offline)
$ErrorActionPreference='Stop'
$projectRoot=Split-Path $PSScriptRoot -Parent
$lock=Get-Content -LiteralPath (Join-Path $projectRoot 'compat-mod/dependencies.lock.json') -Raw | ConvertFrom-Json
$deps=Join-Path $projectRoot '.deps'
$archive=Join-Path $deps 'downloads/gradle-8.6-bin.zip'
$gradle=Join-Path $deps 'gradle-8.6/bin/gradle.bat'
if(!$JavaHome){$JavaHome=Join-Path $deps 'jdk-17.0.16+8'}
if(!(Test-Path -LiteralPath (Join-Path $JavaHome 'bin/java.exe'))){throw 'Run bootstrap-desktop.ps1 first or supply a Java 17 home.'}
New-Item -ItemType Directory -Force -Path (Join-Path $deps 'downloads') | Out-Null
if(!(Test-Path -LiteralPath $archive)){
    if($Offline){throw 'Gradle distribution is missing in offline mode.'}
    $ProgressPreference='SilentlyContinue';Invoke-WebRequest $lock.gradle.url -OutFile $archive
}
if((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant() -ne $lock.gradle.sha256){throw 'Gradle archive SHA256 mismatch.'}
if(!(Test-Path -LiteralPath $gradle)){Expand-Archive -LiteralPath $archive -DestinationPath $deps}
$savedJava=$env:JAVA_HOME;$savedGradle=$env:GRADLE_USER_HOME
try{
    $env:JAVA_HOME=[IO.Path]::GetFullPath($JavaHome);$env:GRADLE_USER_HOME=Join-Path $deps 'gradle-cache'
    $arguments=@('--no-daemon','--console=plain','-p',(Join-Path $projectRoot 'compat-mod'),'clean','build')
    if($Offline){$arguments+='--offline'}
    & $gradle @arguments
    if($LASTEXITCODE -ne 0){throw 'Fabric controller mod build failed.'}
    $jar=Join-Path $projectRoot 'compat-mod/build/libs/ps4java-controller-0.1.0.jar'
    if(!(Test-Path -LiteralPath $jar)){throw 'Remapped mod JAR was not produced.'}
    $artifacts=Join-Path $projectRoot 'artifacts'
    New-Item -ItemType Directory -Force -Path $artifacts | Out-Null
    Copy-Item -LiteralPath $jar -Destination (Join-Path $artifacts 'ps4java-controller-0.1.0.jar')
    [ordered]@{schema=1;status='passed';target='minecraft-java-1.20.1';minecraft='1.20.1';loader='fabric';fabricLoader='0.16.14';java=17;unitTests='passed';desktopGameplayTested=$false;ps4Tested=$false;sha256=(Get-FileHash -LiteralPath $jar -Algorithm SHA256).Hash.ToLowerInvariant()} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $artifacts 'controller-build-report.json') -Encoding utf8
    Write-Host "Built Fabric controller mod: $jar (gameplay and PS4 execution unverified)"
}finally{$env:JAVA_HOME=$savedJava;$env:GRADLE_USER_HOME=$savedGradle}
