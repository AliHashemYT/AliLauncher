[CmdletBinding()]
param([string]$Toolchain='', [string]$LLVMDirectory='', [string]$SourceDirectory='', [string]$OutputDirectory='')
$ErrorActionPreference='Stop'
$libffiRoot=Split-Path $PSScriptRoot -Parent
if(!$Toolchain) {$Toolchain=Join-Path $libffiRoot '.deps/openorbis-0.5.4'}
if(!$LLVMDirectory) {$LLVMDirectory=Join-Path $libffiRoot '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'}
if(!$SourceDirectory) {$SourceDirectory=Join-Path $libffiRoot '.deps/libffi-3.4.8'}
if(!$OutputDirectory) {$OutputDirectory=Join-Path $libffiRoot 'build/libffi-ps4'}
$Toolchain=[IO.Path]::GetFullPath($Toolchain)
$LLVMDirectory=[IO.Path]::GetFullPath($LLVMDirectory)
$SourceDirectory=[IO.Path]::GetFullPath($SourceDirectory)
$OutputDirectory=[IO.Path]::GetFullPath($OutputDirectory)
$libffiLock=Get-Content -LiteralPath (Join-Path $libffiRoot 'native/libffi/dependency.lock.json') -Raw | ConvertFrom-Json
$libffiArchive=Join-Path $libffiRoot ".deps/downloads/libffi-$($libffiLock.version).tar.gz"
if(!(Test-Path -LiteralPath $libffiArchive)) {throw 'Run scripts/bootstrap-libffi.ps1 first'}
if((Get-FileHash -LiteralPath $libffiArchive -Algorithm SHA256).Hash.ToLowerInvariant() -ne $libffiLock.archiveSha256) {throw 'Pinned libffi source archive failed SHA-256 validation'}
foreach($libffiRequired in @('clang.exe','llvm-ar.exe','llvm-nm.exe','llvm-readobj.exe')) {
    if(!(Test-Path -LiteralPath (Join-Path $LLVMDirectory $libffiRequired))) {throw "LLVM tool missing: $libffiRequired"}
}
if(!(Test-Path -LiteralPath (Join-Path $Toolchain 'include/stdlib.h'))) {throw 'OpenOrbis SDK headers are missing'}
$libffiInclude=Join-Path $OutputDirectory 'include'
$libffiObjects=Join-Path $OutputDirectory 'objects'
$libffiLibDir=Join-Path $OutputDirectory 'lib'
New-Item -ItemType Directory -Force -Path $OutputDirectory,$libffiInclude,$libffiObjects,$libffiLibDir | Out-Null
$libffiHeader=Get-Content -LiteralPath (Join-Path $SourceDirectory 'include/ffi.h.in') -Raw
$libffiHeader=$libffiHeader.Replace('@VERSION@',$libffiLock.version).Replace('@TARGET@','X86_64').Replace('@HAVE_LONG_DOUBLE@','1').Replace('@FFI_EXEC_TRAMPOLINE_TABLE@','0')
if($libffiHeader -match '@[A-Z_]+@') {throw 'Unexpanded libffi header configuration'}
[IO.File]::WriteAllText((Join-Path $libffiInclude 'ffi.h'),$libffiHeader,[Text.UTF8Encoding]::new($false))
Copy-Item -LiteralPath (Join-Path $SourceDirectory 'src/x86/ffitarget.h') -Destination (Join-Path $libffiInclude 'ffitarget.h')
Copy-Item -LiteralPath (Join-Path $libffiRoot 'native/libffi/fficonfig-orbis.h') -Destination (Join-Path $libffiInclude 'fficonfig.h')
Copy-Item -LiteralPath (Join-Path $libffiRoot 'native/libffi/ffi_probe.h') -Destination (Join-Path $libffiInclude 'ffi_probe.h')
Copy-Item -LiteralPath (Join-Path $SourceDirectory 'LICENSE') -Destination (Join-Path $OutputDirectory 'LICENSE.libffi')
$libffiClang=Join-Path $LLVMDirectory 'clang.exe'
$libffiAr=Join-Path $LLVMDirectory 'llvm-ar.exe'
$libffiCommon=@('--target=x86_64-pc-freebsd12-elf','-O2','-g','-fPIC','-funwind-tables','-isysroot',$Toolchain,'-isystem',"$Toolchain/include",'-I',$libffiInclude,'-I',"$SourceDirectory/include",'-I',"$SourceDirectory/src/x86")
function Invoke-LibffiChecked([string]$Program,[string[]]$Arguments) {
    & $Program @Arguments
    if($LASTEXITCODE -ne 0) {throw "libffi build command failed ($LASTEXITCODE): $Program"}
}
# Verify the explicit config against the compiler's actual Orbis type/ABI layout.
Invoke-LibffiChecked $libffiClang ($libffiCommon+@('-std=gnu11','-Werror','-c',"$libffiRoot/native/libffi/config-check.c",'-o',"$libffiObjects/config-check.o"))
$libffiSources=@('src/prep_cif.c','src/types.c','src/raw_api.c','src/java_raw_api.c','src/closures.c','src/tramp.c','src/x86/ffi64.c','src/x86/unix64.S','src/x86/ffiw64.c','src/x86/win64.S')
$libffiObjectPaths=@()
$libffiSourceHashes=[ordered]@{}
foreach($libffiRelative in $libffiSources) {
    $libffiSourcePath=Join-Path $SourceDirectory $libffiRelative
    $libffiObjectPath=Join-Path $libffiObjects (($libffiRelative -replace '[/\\]','_')+'.o')
    $libffiFlags=if($libffiRelative.EndsWith('.c')) {@('-std=gnu11')} else {@()}
    Invoke-LibffiChecked $libffiClang ($libffiCommon+$libffiFlags+@('-c',$libffiSourcePath,'-o',$libffiObjectPath))
    $libffiObjectPaths+=$libffiObjectPath
    $libffiSourceHashes[$libffiRelative]=(Get-FileHash -LiteralPath $libffiSourcePath -Algorithm SHA256).Hash.ToLowerInvariant()
}
$libffiArchiveOut=Join-Path $OutputDirectory 'libffi.a'
if(Test-Path -LiteralPath $libffiArchiveOut) {Remove-Item -LiteralPath $libffiArchiveOut}
Invoke-LibffiChecked $libffiAr (@('rcsD',$libffiArchiveOut)+$libffiObjectPaths)
# Conventional lib/ layout is also provided for OpenJDK configure.
Copy-Item -LiteralPath $libffiArchiveOut -Destination (Join-Path $libffiLibDir 'libffi.a')
$libffiProbeObject=Join-Path $OutputDirectory 'ffi_probe.o'
Invoke-LibffiChecked $libffiClang ($libffiCommon+@('-std=gnu11','-Werror','-c',"$libffiRoot/native/libffi/ffi_probe.c",'-o',$libffiProbeObject))
$libffiSymbols=& (Join-Path $LLVMDirectory 'llvm-nm.exe') --defined-only $libffiArchiveOut
if($LASTEXITCODE -ne 0) {throw 'libffi symbol inspection failed'}
foreach($libffiSymbol in @('ffi_call','ffi_call_unix64','ffi_prep_cif','ffi_prep_cif_var')) {
    if(($libffiSymbols -join "`n") -notmatch "(?m)\b$libffiSymbol\s*$") {throw "libffi required symbol missing: $libffiSymbol"}
}
$libffiElf=& (Join-Path $LLVMDirectory 'llvm-readobj.exe') --file-headers $libffiProbeObject
if($LASTEXITCODE -ne 0 -or ($libffiElf -join "`n") -notmatch 'elf64-x86-64') {throw 'libffi probe is not an x86_64 ELF object'}
$libffiCompilerVersion=(& $libffiClang --version | Select-Object -First 1)
$libffiEvidence=[ordered]@{schema=1;dependency='libffi';version=$libffiLock.version;sourceUrl=$libffiLock.sourceUrl;sourceArchiveSha256=$libffiLock.archiveSha256;target=$libffiLock.target;abi='FFI_UNIX64';compiler=$libffiCompilerVersion;upstreamSourcePatches=@();sourceFiles=$libffiSourceHashes;configLayoutCheck='passed';library=$libffiArchiveOut;librarySha256=(Get-FileHash -LiteralPath $libffiArchiveOut -Algorithm SHA256).Hash.ToLowerInvariant();probeObject=$libffiProbeObject;probeObjectSha256=(Get-FileHash -LiteralPath $libffiProbeObject -Algorithm SHA256).Hash.ToLowerInvariant();callCases=9;execution='not_run';closures='compiled_upstream_unvalidated';consoleTested=$false}
$libffiEvidence | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $OutputDirectory 'build-evidence.json') -Encoding utf8
New-Item -ItemType Directory -Force -Path (Join-Path $libffiRoot 'artifacts') | Out-Null
$libffiEvidence | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $libffiRoot 'artifacts/libffi-native-build.json') -Encoding utf8
Write-Host "Built actual libffi $($libffiLock.version) Orbis static archive: $libffiArchiveOut"
Write-Host "Nine-case probe object: $libffiProbeObject (execution remains unverified)"
