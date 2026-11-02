param([switch]$SkipBootstrap,[switch]$SkipTests)
$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
if (-not $SkipBootstrap) { & (Join-Path $PSScriptRoot 'bootstrap-desktop.ps1') }
$ToolRoot = Join-Path $ProjectRoot '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
$Cmake = Join-Path $ProjectRoot '.deps/cmake-3.31.8-windows-x86_64/bin/cmake.exe'
$Ninja = Join-Path $ProjectRoot '.deps/ninja/ninja.exe'
$BuildRoot = Join-Path $ProjectRoot 'build'
$previousPath = $env:PATH
try {
    $env:PATH = "$ToolRoot;$previousPath"
    & $Cmake -S $ProjectRoot -B $BuildRoot -G Ninja "-DCMAKE_MAKE_PROGRAM=$Ninja" "-DCMAKE_C_COMPILER=$ToolRoot/clang.exe" "-DCMAKE_CXX_COMPILER=$ToolRoot/clang++.exe" '-DCMAKE_BUILD_TYPE=Release'
    if ($LASTEXITCODE -ne 0) { throw 'CMake configure failed.' }
    & $Cmake --build $BuildRoot --parallel 4
    if ($LASTEXITCODE -ne 0) { throw 'Desktop build failed.' }
    if (-not $SkipTests) {
        & (Join-Path (Split-Path $Cmake) 'ctest.exe') --test-dir $BuildRoot --output-on-failure
        if ($LASTEXITCODE -ne 0) { throw 'Desktop tests failed.' }
    }
} finally { $env:PATH = $previousPath }
