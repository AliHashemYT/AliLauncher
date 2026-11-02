param([switch]$WithMesa)
$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$DependencyRoot = Join-Path $ProjectRoot '.deps'
$DownloadRoot = Join-Path $DependencyRoot 'downloads'
New-Item -ItemType Directory -Force -Path $DependencyRoot,$DownloadRoot | Out-Null
& (Join-Path $PSScriptRoot 'bootstrap-core.ps1')

function Install-VerifiedArchive {
    param([string]$Url,[string]$Sha256,[string]$Archive,[string]$Check,[string]$Destination)
    if (Test-Path -LiteralPath (Join-Path $DependencyRoot $Check)) { return }
    $archivePath = Join-Path $DownloadRoot $Archive
    if (-not (Test-Path -LiteralPath $archivePath)) {
        Write-Host "Downloading $Archive"
        & curl.exe --fail --location --retry 3 --silent --show-error $Url --output $archivePath
        if ($LASTEXITCODE -ne 0) { throw "Download failed: $Archive" }
    }
    $actual = (Get-FileHash -LiteralPath $archivePath -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actual -ne $Sha256) { throw "SHA-256 mismatch for $Archive; remove that archive and retry." }
    $destinationPath = Join-Path $DependencyRoot $Destination
    New-Item -ItemType Directory -Force -Path $destinationPath | Out-Null
    if ($Archive.EndsWith('.zip')) {
        Expand-Archive -LiteralPath $archivePath -DestinationPath $destinationPath -Force
    } else {
        & (Join-Path $DownloadRoot '7zr.exe') x '-y' "-o$destinationPath" $archivePath | Out-Null
        if ($LASTEXITCODE -ne 0) { throw "Extraction failed: $Archive" }
    }
    if (-not (Test-Path -LiteralPath (Join-Path $DependencyRoot $Check))) { throw "Expected tool absent after extraction: $Check" }
}

Install-VerifiedArchive 'https://github.com/mstorsjo/llvm-mingw/releases/download/20250709/llvm-mingw-20250709-ucrt-x86_64.zip' '82babcd6aae4dc3606e8e0471d816989c384b4bf86a139f184a8b4a1b2c2758d' 'llvm-mingw-20250709-ucrt-x86_64.zip' 'llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe' '.'
Install-VerifiedArchive 'https://github.com/Kitware/CMake/releases/download/v3.31.8/cmake-3.31.8-windows-x86_64.zip' '81aa9964dbabd71fe02e7ec50472fd3ad56138c49944515ece9001efbff8d719' 'cmake-3.31.8-windows-x86_64.zip' 'cmake-3.31.8-windows-x86_64/bin/cmake.exe' '.'
Install-VerifiedArchive 'https://github.com/ninja-build/ninja/releases/download/v1.13.1/ninja-win.zip' '26a40fa8595694dec2fad4911e62d29e10525d2133c9a4230b66397774ae25bf' 'ninja-1.13.1-win.zip' 'ninja/ninja.exe' 'ninja'
Install-VerifiedArchive 'https://github.com/adoptium/temurin17-binaries/releases/download/jdk-17.0.16%2B8/OpenJDK17U-jdk_x64_windows_hotspot_17.0.16_8.zip' '8c7cfff78a55c56ebaf470ed6a89c6466b47d8274bdabdda997d7507c20325c5' 'OpenJDK17U-jdk_x64_windows_hotspot_17.0.16_8.zip' 'jdk-17.0.16+8/bin/java.exe' '.'

if ($WithMesa) {
    # 7zr is used because Windows tar does not support this archive's LZMA codec.
    $sevenZip = Join-Path $DownloadRoot '7zr.exe'
    if (-not (Test-Path -LiteralPath $sevenZip)) {
        & curl.exe --fail --location --retry 3 --silent --show-error 'https://www.7-zip.org/a/7zr.exe' --output $sevenZip
        if ($LASTEXITCODE -ne 0) { throw '7zr download failed.' }
    }
    $sevenZipHash = (Get-FileHash -LiteralPath $sevenZip -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($sevenZipHash -ne 'ad4c82fadcbdf93c03b4fc440f300509c7d60c5c2f4d183e35d9d70d6957037d') { throw '7zr SHA-256 mismatch. Upstream binary changed; use the documented pinned release.' }
    Install-VerifiedArchive 'https://github.com/pal1000/mesa-dist-win/releases/download/25.0.7/mesa3d-25.0.7-release-msvc.7z' 'e81be9e5990fabc5e528f544b1a2e2f37f70fe098822eb9c70555501f3621287' 'mesa3d-25.0.7-release-msvc.7z' 'mesa-25.0.7/x64/osmesa.dll' 'mesa-25.0.7'
}
Write-Host 'Portable build tools and Java 17 are ready in .deps. No machine settings were changed.'
