[CmdletBinding()]
param(
    [string]$Toolchain = '',
    [string]$LLVMDirectory = '',
    [string]$OutputDirectory = '',
    [ValidateSet('diagnostic','boot')] [string]$Probe = 'diagnostic',
    [ValidateSet('Windows','WSL')] [string]$Backend = 'Windows',
    [switch]$NoPackage,
    [switch]$EmulatorSmoke,
    [switch]$RuntimeDependencies,
    [switch]$MesaProbe,
    [switch]$LwjglCoreProbe,
    [switch]$JvmFoundationProbe,
    [switch]$JvmOsProbe,
    [switch]$JvmContextProbe,
    [switch]$JvmModuleProbe,
    [switch]$LibjavaIoProbe,
    [switch]$JvmProtectionProbe,
    [switch]$JvmIdentityProbe,
    [switch]$FileMetadataProbe,
    [switch]$JvmBootstrapProbe,
    [switch]$JvmEmbeddedPreflight,
    [switch]$JvmZeroBootstrap,
    [switch]$NioMetadataProbe
)
$ErrorActionPreference = 'Stop'
if ($NioMetadataProbe) { $JvmZeroBootstrap=$true }
if ($JvmZeroBootstrap -and ($JvmEmbeddedPreflight -or $JvmBootstrapProbe)) { throw 'Choose one JVM diagnostic mode.' }
if ($JvmZeroBootstrap) { $FileMetadataProbe = $true }
if ($JvmEmbeddedPreflight) { $FileMetadataProbe = $true }
if ($JvmBootstrapProbe) { $FileMetadataProbe = $true }
if ($FileMetadataProbe) { $JvmIdentityProbe = $true }
if ($JvmIdentityProbe) { $JvmProtectionProbe = $true }
if ($JvmProtectionProbe) { $LibjavaIoProbe = $true }
if ($LibjavaIoProbe) { $JvmModuleProbe = $true }
if ($JvmModuleProbe) { $JvmContextProbe = $true }
if ($JvmContextProbe) { $JvmOsProbe = $true }
if ($JvmOsProbe) { $JvmFoundationProbe = $true }
if ($JvmFoundationProbe) { $LwjglCoreProbe = $true }
if ($LwjglCoreProbe) { $MesaProbe = $true }
if ($MesaProbe) { $RuntimeDependencies = $true }
if ($RuntimeDependencies -and ($Probe -ne 'diagnostic' -or $Backend -ne 'Windows')) {
    throw 'RuntimeDependencies currently requires the Windows diagnostic cross-build backend.'
}
if ($EmulatorSmoke -and (!$NoPackage -or $Backend -ne 'Windows')) {
    throw 'EmulatorSmoke requires Windows -NoPackage; it must never be delivered as a console PKG.'
}
$projectRoot = Split-Path $PSScriptRoot -Parent
if (!$OutputDirectory -and $NioMetadataProbe) { $OutputDirectory = 'D:/PS4-Java-Builds/diagnostics-1.29' }
if (!$OutputDirectory -and $JvmZeroBootstrap) { $OutputDirectory = 'D:/PS4-Java-Builds/diagnostics-1.28' }
if (!$OutputDirectory -and $JvmEmbeddedPreflight) { $OutputDirectory = Join-Path $projectRoot 'build/ps4-embedded-preflight' }
if (!$Toolchain) { $Toolchain = if ($env:OO_PS4_TOOLCHAIN) {$env:OO_PS4_TOOLCHAIN} else {Join-Path $projectRoot '.deps/openorbis-0.5.4'} }
if (!$OutputDirectory) { $OutputDirectory = Join-Path $projectRoot $(if ($JvmBootstrapProbe) {'build/ps4-jni-bootstrap'} elseif ($FileMetadataProbe) {'build/ps4-file-metadata'} elseif ($JvmIdentityProbe) {'build/ps4-jvm-identity'} elseif ($JvmProtectionProbe) {'build/ps4-jvm-protection'} elseif ($LibjavaIoProbe) {'build/ps4-libjava-io'} elseif ($JvmModuleProbe) {'build/ps4-jvm-module-context'} elseif ($JvmContextProbe) {'build/ps4-jvm-context'} elseif ($JvmOsProbe) {'build/ps4-jvm-os'} elseif ($JvmFoundationProbe) {'build/ps4-jvm-foundation'} elseif ($LwjglCoreProbe) {'build/ps4-lwjgl'} elseif ($MesaProbe) {'build/ps4-mesa'} elseif ($RuntimeDependencies) {'build/ps4-runtime'} elseif ($Probe -eq 'boot') {'build/ps4-boot'} else {'build/ps4'}) }
$Toolchain = [IO.Path]::GetFullPath($Toolchain)
$OutputDirectory = [IO.Path]::GetFullPath($OutputDirectory)
if (!(Test-Path -LiteralPath (Join-Path $Toolchain 'lib/crt1.o'))) { throw 'Run scripts/bootstrap-ps4.ps1 first or supply an OpenOrbis 0.5.4 Toolchain path.' }
if ($Backend -eq 'WSL') {
    function WslPath([string]$path) {
        $converted = & wsl wslpath -a -u $path
        if ($LASTEXITCODE -ne 0) { throw 'A configured WSL distro is required for -Backend WSL.' }
        return "$converted".Trim()
    }
    $sourcePath = WslPath $projectRoot
    $sdkPath = WslPath $Toolchain
    $outPath = WslPath $OutputDirectory
    & wsl bash ("$sourcePath/native/ps4/build-wsl.sh") $sourcePath $sdkPath $outPath $(if($NoPackage){'no-package'}else{'package'}) $Probe
    if ($LASTEXITCODE -ne 0) { throw 'WSL PS4 build failed.' }
    return
}
if (!$LLVMDirectory) {
    $candidate = Join-Path $projectRoot '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
    if (Test-Path -LiteralPath (Join-Path $candidate 'clang++.exe')) { $LLVMDirectory = $candidate }
}
function Find-Compiler([string]$name) {
    if ($LLVMDirectory) {
        $path = Join-Path $LLVMDirectory "$name.exe"
        if (!(Test-Path -LiteralPath $path)) { throw "Missing LLVM executable: $path" }
        return $path
    }
    $command = Get-Command $name -ErrorAction Stop
    return $command.Source
}
function Run-Checked([string]$program, [string[]]$arguments) {
    & $program @arguments
    if ($LASTEXITCODE -ne 0) { throw "Command failed ($LASTEXITCODE): $program" }
}
$clang = Find-Compiler 'clang++'
$linker = Find-Compiler 'ld.lld'
$tools = Join-Path $Toolchain 'bin/windows'
$authInfoPath = Join-Path $projectRoot 'native/ps4/self-authinfo.hex'
$authInfo = (Get-Content -LiteralPath $authInfoPath -Raw).Trim()
if ($authInfo -notmatch '^[0-9A-Fa-f]{272}$') { throw 'SELF AUTHINFO must contain exactly 136 bytes of hexadecimal data.' }
$stage = Join-Path $OutputDirectory 'package'
New-Item -ItemType Directory -Force -Path $OutputDirectory,$stage,(Join-Path $stage 'sce_sys/about'),(Join-Path $stage 'sce_module') | Out-Null
$object = Join-Path $OutputDirectory 'diagnostic.o'
$hostObject = Join-Path $OutputDirectory 'runtime_host.o'
$elf = Join-Path $OutputDirectory 'diagnostic.elf'
$oelf = Join-Path $OutputDirectory 'diagnostic.oelf'
$eboot = Join-Path $stage 'eboot.bin'
$probeSource = if ($Probe -eq 'boot') {'boot_probe.cpp'} else {'main.cpp'}
[string[]]$testFlags = @()
if ($EmulatorSmoke) { $testFlags += '-DPS4JAVA_EMULATOR_SMOKE=1' }
if ($RuntimeDependencies) { $testFlags += '-DPS4JAVA_RUNTIME_DEPENDENCIES=1' }
if ($MesaProbe) { $testFlags += '-DPS4JAVA_MESA_PROBE=1' }
if ($LwjglCoreProbe) { $testFlags += '-DPS4JAVA_LWJGL_CORE=1' }
if ($JvmFoundationProbe) { $testFlags += '-DPS4JAVA_JVM_FOUNDATION=1' }
if ($JvmOsProbe) { $testFlags += '-DPS4JAVA_JVM_OS_PROBE=1' }
if ($JvmContextProbe) { $testFlags += '-DPS4JAVA_JVM_CONTEXT_PROBE=1' }
if ($JvmModuleProbe) { $testFlags += '-DPS4JAVA_JVM_MODULE_PROBE=1' }
if ($LibjavaIoProbe) { $testFlags += '-DPS4JAVA_LIBJAVA_IO_PROBE=1' }
if ($JvmProtectionProbe) { $testFlags += '-DPS4JAVA_JVM_PROTECTION_PROBE=1' }
if ($JvmIdentityProbe) { $testFlags += '-DPS4JAVA_JVM_IDENTITY_PROBE=1' }
if ($JvmBootstrapProbe) { $testFlags += '-DPS4JAVA_JNI_BOOTSTRAP_PROBE=1' }
if ($JvmEmbeddedPreflight) { $testFlags += '-DPS4JAVA_EMBEDDED_PREFLIGHT=1' }
if ($JvmZeroBootstrap) { $testFlags += '-DPS4JAVA_ZERO_BOOTSTRAP=1' }
if ($NioMetadataProbe) { $testFlags += '-DPS4JAVA_NIO_METADATA_PROBE=1' }
if ($FileMetadataProbe) { $testFlags += '-DPS4JAVA_FILE_METADATA_PROBE=1' }
$mainSource=Join-Path $projectRoot "native/ps4/$probeSource"
$mainSourceHash=(Get-FileHash -LiteralPath $mainSource).Hash.ToLowerInvariant()
Run-Checked $clang (@('--target=x86_64-pc-freebsd12-elf','-std=c++17','-O2','-g','-fPIC','-funwind-tables','-fno-exceptions','-fno-rtti','-nostdinc++','-isysroot',$Toolchain,'-isystem',"$Toolchain/include",'-isystem',"$Toolchain/include/c++/v1",'-c',"$projectRoot/native/ps4/$probeSource",'-o',$object) + $testFlags)
if((Get-FileHash -LiteralPath $mainSource).Hash.ToLowerInvariant() -ne $mainSourceHash) { throw 'Diagnostic source changed during compilation.' }
$mainInputs=@{source=$mainSource;sourceSha256=$mainSourceHash;object=$object;objectSha256=(Get-FileHash -LiteralPath $object).Hash.ToLowerInvariant();defines=$testFlags;builder=$PSCommandPath;builderSha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()}
Run-Checked $clang @('--target=x86_64-pc-freebsd12-elf','-std=c++17','-O2','-g','-fPIC','-funwind-tables','-fno-exceptions','-fno-rtti','-nostdinc++','-isysroot',$Toolchain,'-isystem',"$Toolchain/include",'-isystem',"$Toolchain/include/c++/v1",'-c',"$projectRoot/native/ps4/runtime_host.cpp",'-o',$hostObject)
$dependencyObjects = @()
if ($NioMetadataProbe) {
    $nioBuild=Get-Content -LiteralPath "$projectRoot/artifacts/libnio-metadata-build.json" -Raw | ConvertFrom-Json
    $nioReference=Get-Content -LiteralPath "$projectRoot/artifacts/libnio-metadata-reference.json" -Raw | ConvertFrom-Json
    if($nioBuild.status -ne 'compiled_and_strict_linked' -or $nioReference.status -ne 'passed' -or !$nioReference.nativeIdentityProbeAndFormatterVerified -or $nioReference.consoleTested -or $nioReference.targetJniExecuted) { throw 'Native NIO metadata desktop reference must pass; no console/JNI claims allowed.' }
    if($nioReference.buildReport.sha256 -ne (Get-FileHash -LiteralPath "$projectRoot/artifacts/libnio-metadata-build.json").Hash.ToLowerInvariant()) { throw 'NIO reference differs from target build.' }
    $nioBackend=$nioBuild.units | Where-Object { [IO.Path]::GetFileName($_.source.path) -eq 'orbis_metadata.cpp' }
    foreach($item in @($nioBackend.source,$nioBackend.object,$nioReference.consoleProbeSource,$nioReference.consoleProbeHeader)) {
        if((Get-FileHash -LiteralPath $item.path).Hash.ToLowerInvariant() -ne $item.sha256) { throw 'NIO metadata input hash changed.' }
    }
    $nioProbeObject=Join-Path $OutputDirectory 'nio_metadata_console.o'
    Run-Checked $clang @('--target=x86_64-pc-freebsd12-elf','-std=c++17','-O2','-g','-fPIC','-isysroot',$Toolchain,'-isystem',"$Toolchain/include",'-c',$nioReference.consoleProbeSource.path,'-o',$nioProbeObject)
    $nioInputs=@{source=$nioReference.consoleProbeSource.path;sourceSha256=$nioReference.consoleProbeSource.sha256;header=$nioReference.consoleProbeHeader.path;headerSha256=$nioReference.consoleProbeHeader.sha256;object=$nioProbeObject;objectSha256=(Get-FileHash -LiteralPath $nioProbeObject).Hash.ToLowerInvariant();backendSource=$nioBackend.source;backendObject=$nioBackend.object;reference=@{path="$projectRoot/artifacts/libnio-metadata-reference.json";sha256=(Get-FileHash -LiteralPath "$projectRoot/artifacts/libnio-metadata-reference.json").Hash.ToLowerInvariant()};targetBuild=@{path="$projectRoot/artifacts/libnio-metadata-build.json";sha256=$nioReference.buildReport.sha256};jniExecuted=$false;javaNioMetadataVerified=$false}
}
if ($RuntimeDependencies) {
    $dependencyObjects = @('libffi-ps4/ffi_probe.o','zlib-ps4/zlib_probe.o','openjdk-ps4/fdlibm_probe.o','libffi-ps4/libffi.a','zlib-ps4/libz.a','openjdk-ps4/libfdlibm.a') | ForEach-Object {Join-Path $projectRoot "build/$_"}
    foreach ($path in $dependencyObjects) { if (!(Test-Path -LiteralPath $path)) { throw "Build the native dependency first: $path" } }
}
if ($MesaProbe) {
    $syncEvidence = Get-Content -LiteralPath "$projectRoot/artifacts/openjdk-native-sync-probe.json" -Raw | ConvertFrom-Json
    $syncObject = Join-Path $projectRoot 'build/openjdk-ps4/orbis_sync_probe.o'
    if ($syncEvidence.exitCode -ne 0 -or (Get-FileHash -LiteralPath $syncObject).Hash.ToLowerInvariant() -ne $syncEvidence.objectSha256 -or (Get-FileHash -LiteralPath "$projectRoot/native/openjdk/orbis_sync_probe.cpp").Hash.ToLowerInvariant() -ne $syncEvidence.sourceSha256) { throw 'Build the current native JVM synchronization probe before packaging.' }
    $dependencyObjects += $syncObject
    $mesaManifest = Get-Content -LiteralPath "$projectRoot/build/mesa-ps4/archive-link-group.json" -Raw | ConvertFrom-Json
    $mesaBuild = Get-Content -LiteralPath "$projectRoot/build/mesa-ps4/build-evidence.json" -Raw | ConvertFrom-Json
    if (!$mesaBuild.probeLinked -or $mesaManifest.mesaVersion -ne '25.0.7' -or $mesaManifest.linkGroupRequired) { throw 'Build and link the native Mesa probe first.' }
    $mesaFiles = @($mesaManifest.objects) + @($mesaManifest.libraries)
    foreach ($path in $mesaFiles) {
        $expected = $mesaManifest.sha256.PSObject.Properties[$path].Value
        if (!$expected -or (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expected) { throw "Mesa artifact hash mismatch: $path" }
    }
    $dependencyObjects += $mesaFiles
}
if ($LwjglCoreProbe) {
    $lwjglBuild = Get-Content -LiteralPath "$projectRoot/artifacts/lwjgl-native-build.json" -Raw | ConvertFrom-Json
    if ($lwjglBuild.status -ne 'compiled_and_strict_linked_components' -or $lwjglBuild.sourceVersion -ne '3.3.1') { throw 'Build the real LWJGL 3.3.1 core before packaging.' }
    foreach ($item in @(@{path=$lwjglBuild.archive;sha=$lwjglBuild.archiveSha256},@{path=$lwjglBuild.probeObject;sha=$lwjglBuild.probeObjectSha256},@{path=$lwjglBuild.libffiArchive.path;sha=$lwjglBuild.libffiArchive.sha256})) {
        if ((Get-FileHash -LiteralPath $item.path).Hash.ToLowerInvariant() -ne $item.sha) { throw "LWJGL artifact hash mismatch: $($item.path)" }
    }
    $dependencyObjects += @($lwjglBuild.probeObject,$lwjglBuild.archive,$lwjglBuild.libffiArchive.path)
}
if ($JvmFoundationProbe) {
    $imageBuild = Get-Content -LiteralPath "$projectRoot/build/jimage-ps4/build-evidence.json" -Raw | ConvertFrom-Json
    $imageProbe = Get-Content -LiteralPath "$projectRoot/build/jimage-ps4/console-probe-build.json" -Raw | ConvertFrom-Json
    if ($imageBuild.status -ne 'compiled_and_strict_linked' -or $imageProbe.status -ne 'compiled' -or $imageProbe.readerArchiveSha256 -ne $imageBuild.archiveSha256) { throw 'Build the jimage reader and console fixture first.' }
    foreach ($item in @($imageProbe.probe,$imageProbe.memory,$imageProbe.fixture,$imageProbe.notice,@{path=$imageBuild.archive;sha256=$imageBuild.archiveSha256})) {
        if ((Get-FileHash -LiteralPath $item.path).Hash.ToLowerInvariant() -ne $item.sha256) { throw "JVM probe artifact hash mismatch: $($item.path)" }
    }
    foreach ($item in $imageProbe.inputs) {
        if ((Get-FileHash -LiteralPath (Join-Path $projectRoot $item.path)).Hash.ToLowerInvariant() -ne $item.sha256) { throw "JVM probe source hash mismatch: $($item.path)" }
    }
    $dependencyObjects += @($imageProbe.probe.path,$imageProbe.memory.path,$imageBuild.archive,(Join-Path $projectRoot 'build/zlib-ps4/libz.a'))
    New-Item -ItemType Directory -Force -Path (Join-Path $stage 'fixtures') | Out-Null
    Copy-Item -LiteralPath $imageProbe.fixture.path -Destination (Join-Path $stage 'fixtures/java-base.modules')
    Copy-Item -LiteralPath $imageProbe.notice.path -Destination (Join-Path $stage 'fixtures/LICENSE.txt')
}
if ($JvmOsProbe) {
    $osReportPath = if ($JvmProtectionProbe) { "$projectRoot/build/openjdk-protection-context-probes/build-evidence.json" } elseif ($JvmModuleProbe) { "$projectRoot/build/openjdk-module-context-probes/build-evidence.json" } elseif ($JvmContextProbe) { "$projectRoot/build/openjdk-context-probes/build-evidence.json" } else { "$projectRoot/build/openjdk-os-probes/build-evidence.json" }
    $osProbes = Get-Content -LiteralPath $osReportPath -Raw | ConvertFrom-Json
    if ($osProbes.status -ne 'compiled') { throw 'Build native JVM OS probes first.' }
    foreach ($unit in $osProbes.objects) {
        foreach ($item in @(@{path=$unit.path;sha=$unit.sha256},@{path=$unit.source;sha=$unit.sourceSha256},@{path=$unit.header;sha=$unit.headerSha256})) {
            if ((Get-FileHash -LiteralPath $item.path).Hash.ToLowerInvariant() -ne $item.sha) { throw "Native OS probe hash mismatch: $($item.path)" }
        }
        $dependencyObjects += $unit.path
    }
    if ($JvmContextProbe) {
        foreach ($item in @(@{path=$osProbes.overlay.source;sha=$osProbes.overlay.sourceSha256},@{path=$osProbes.overlay.extension;sha=$osProbes.overlay.extensionSha256})) {
            if ((Get-FileHash -LiteralPath $item.path).Hash.ToLowerInvariant() -ne $item.sha) { throw "Context overlay input hash mismatch: $($item.path)" }
        }
    }
}
if ($LibjavaIoProbe) {
    $ioProbes = Get-Content -LiteralPath "$projectRoot/build/libjava-io-probe/build-evidence.json" -Raw | ConvertFrom-Json
    if ($ioProbes.status -ne 'compiled') { throw 'Compile the real descriptor I/O helpers first.' }
    foreach($unit in $ioProbes.objects) {
        if((Get-FileHash -LiteralPath $unit.path).Hash.ToLowerInvariant() -ne $unit.sha256) { throw 'I/O probe object hash mismatch' }
        if($unit.source) {
            if((Get-FileHash -LiteralPath $unit.source).Hash.ToLowerInvariant() -ne $unit.sourceSha256 -or (Get-FileHash -LiteralPath $unit.header).Hash.ToLowerInvariant() -ne $unit.headerSha256) { throw 'I/O probe source hash mismatch' }
        }
        $dependencyObjects += $unit.path
    }
    foreach($item in @(@{path=$ioProbes.adapter.source;sha=$ioProbes.adapter.sourceSha256},@{path=$ioProbes.adapter.header;sha=$ioProbes.adapter.headerSha256},@{path=$ioProbes.adapter.overlays[0].generated;sha=$ioProbes.adapter.overlays[0].generatedSha256},@{path=$ioProbes.notice.path;sha=$ioProbes.notice.sha256})) {
        if((Get-FileHash -LiteralPath $item.path).Hash.ToLowerInvariant() -ne $item.sha) { throw 'I/O adapter input hash mismatch' }
    }
    if((Get-FileHash -LiteralPath "$projectRoot/native/openjdk/orbis_file_stat.h").Hash.ToLowerInvariant() -ne $ioProbes.adapter.nativeStatHeaderSha256) { throw 'Native stat ABI input hash mismatch' }
    Copy-Item -LiteralPath $ioProbes.notice.path -Destination (Join-Path $stage 'libjava-NOTICES.txt')
}
$identityInputs = @()
if ($FileMetadataProbe) {
    $metadataSource = "$projectRoot/native/libjava/metadata_probe.cpp"
    $metadataTarget = Join-Path $OutputDirectory 'metadata_probe.o'
    Run-Checked $clang @('--target=x86_64-pc-freebsd12-elf','-std=c++17','-O2','-g','-fPIC','-D_GNU_SOURCE=1','-fno-exceptions','-fno-rtti','-isysroot',$Toolchain,'-isystem',"$Toolchain/include",'-c',$metadataSource,'-o',$metadataTarget)
    $dependencyObjects += $metadataTarget
    $metadataInputs = @{source=$metadataSource;sourceSha256=(Get-FileHash -LiteralPath $metadataSource).Hash.ToLowerInvariant();header="$projectRoot/native/libjava/metadata_probe.h";headerSha256=(Get-FileHash -LiteralPath "$projectRoot/native/libjava/metadata_probe.h").Hash.ToLowerInvariant();object=$metadataTarget;objectSha256=(Get-FileHash -LiteralPath $metadataTarget).Hash.ToLowerInvariant()}
}
if ($JvmIdentityProbe) {
    foreach ($unit in @('orbis_module_bridge','module_bridge_probe')) {
        $source = "$projectRoot/native/openjdk/$unit.cpp"
        $target = Join-Path $OutputDirectory "$unit.o"
        Run-Checked $clang @('--target=x86_64-pc-freebsd12-elf','-std=c++17','-O2','-g','-fPIC','-funwind-tables','-fno-exceptions','-fno-rtti','-nostdinc++','-isysroot',$Toolchain,'-isystem',"$Toolchain/include",'-isystem',"$Toolchain/include/c++/v1",'-c',$source,'-o',$target)
        $dependencyObjects += $target
        $identityInputs += @{source=$source;sourceSha256=(Get-FileHash -LiteralPath $source).Hash.ToLowerInvariant();header="$projectRoot/native/openjdk/$unit.h";headerSha256=(Get-FileHash -LiteralPath "$projectRoot/native/openjdk/$unit.h").Hash.ToLowerInvariant();object=$target;objectSha256=(Get-FileHash -LiteralPath $target).Hash.ToLowerInvariant()}
    }
}
if ($JvmBootstrapProbe) {
    $hotspot = Get-Content -LiteralPath "$projectRoot/build/openjdk-ps4/compile-report.json" -Raw | ConvertFrom-Json
    $hotspotArchive = $hotspot.hotspotComponentArchive
    if((Get-FileHash -LiteralPath $hotspotArchive.archive).Hash.ToLowerInvariant() -ne $hotspotArchive.sha256) { throw 'HotSpot archive changed after build' }
    foreach($unit in $hotspot.forcedIncludeInputs) {
        if((Get-FileHash -LiteralPath $unit.path).Hash.ToLowerInvariant() -ne $unit.sha256) { throw 'HotSpot forced include changed; recompile Zero' }
    }
    $strictLink = Get-Content -LiteralPath "$projectRoot/build/openjdk-ps4/link-report.json" -Raw | ConvertFrom-Json
    if($strictLink.componentArchiveSha256 -ne $hotspotArchive.sha256 -or $strictLink.strictSharedLibraryLink.exitCode -ne 0) { throw 'Current HotSpot archive needs successful strict ELF link' }
    $bootstrapSource = "$projectRoot/native/openjdk/jni_bootstrap_probe.cpp"
    $bootstrapTarget = Join-Path $OutputDirectory 'jni_bootstrap_probe.o'
    Run-Checked $clang @('--target=x86_64-pc-freebsd12-elf','-std=c++17','-O2','-g','-fPIC','-funwind-tables','-fno-exceptions','-fno-rtti','-nostdinc++','-isysroot',$Toolchain,'-isystem',"$Toolchain/include",'-isystem',"$Toolchain/include/c++/v1",'-I',"$projectRoot/.deps/openjdk17-bsd/src/java.base/share/native/include",'-I',"$projectRoot/.deps/openjdk17-bsd/src/java.base/unix/native/include",'-c',$bootstrapSource,'-o',$bootstrapTarget)
    $dependencyObjects += @($bootstrapTarget,$hotspotArchive.archive,"$Toolchain/lib/libclang_rt.builtins-x86_64.a")
    $bootstrapInputs = @{source=$bootstrapSource;sourceSha256=(Get-FileHash -LiteralPath $bootstrapSource).Hash.ToLowerInvariant();header="$projectRoot/native/openjdk/jni_bootstrap_probe.h";headerSha256=(Get-FileHash -LiteralPath "$projectRoot/native/openjdk/jni_bootstrap_probe.h").Hash.ToLowerInvariant();object=$bootstrapTarget;objectSha256=(Get-FileHash -LiteralPath $bootstrapTarget).Hash.ToLowerInvariant()}
    $bootstrapBuild = @{archive=$hotspotArchive.archive;sha256=$hotspotArchive.sha256;sourceCommit=$hotspot.sourceCommit;forcedIncludeInputs=$hotspot.forcedIncludeInputs;javaExecuted=$false;gate='production init_2 remains closed'}
    $productionInputs = @()
    foreach($record in $hotspot.hotspot | Where-Object { $_.compiled -and ($_.source -like 'native/openjdk/*' -or $_.source -eq 'src/hotspot/os_cpu/bsd_zero/os_bsd_zero.cpp') }) {
        $source = Join-Path $projectRoot $record.source
        if($record.source -notlike 'native/*') { $source = Join-Path "$projectRoot/.deps/openjdk17-bsd" $record.source }
        if((Get-FileHash -LiteralPath $source).Hash.ToLowerInvariant() -ne $record.sourceSha256) { throw "HotSpot source changed since compilation: $source" }
        $productionInputs += @{source=$source;sourceSha256=$record.sourceSha256;object=$record.object;objectSha256=(Get-FileHash -LiteralPath $record.object).Hash.ToLowerInvariant()}
    }
    $bootstrapBuild['productionInputs'] = $productionInputs

    foreach($notice in @('LICENSE','ASSEMBLY_EXCEPTION','ADDITIONAL_LICENSE_INFO')) {
        Copy-Item -LiteralPath "$projectRoot/.deps/openjdk17-bsd/$notice" -Destination (Join-Path $stage "OpenJDK-$notice.txt")
    }
}
if ($JvmEmbeddedPreflight) {
    $embeddedBuild = Get-Content -LiteralPath "$projectRoot/artifacts/openjdk-embedded-components.json" -Raw | ConvertFrom-Json
    $memoryAudit = Get-Content -LiteralPath "$projectRoot/artifacts/openjdk-memory-audit-build.json" -Raw | ConvertFrom-Json
    $zeroReceipt = Get-Content -LiteralPath "$projectRoot/artifacts/openjdk-zero-signals-build.json" -Raw | ConvertFrom-Json
    $zeroAudit=@{source=$zeroReceipt.inputs[0].path;sourceSha256=$zeroReceipt.inputs[0].sha256;header=$zeroReceipt.inputs[1].path;headerSha256=$zeroReceipt.inputs[1].sha256;object=$zeroReceipt.object.path;objectSha256=$zeroReceipt.object.sha256}
    $jumpReceipt=Get-Content -LiteralPath "$projectRoot/artifacts/openjdk-zero-signals-jump-reference.json" -Raw | ConvertFrom-Json
    foreach($item in @($zeroReceipt.inputs)+@($jumpReceipt.inputs)+@($jumpReceipt.objects)) {
        if((Get-FileHash -LiteralPath $item.path).Hash.ToLowerInvariant() -ne $item.sha256) { throw "Zero signal/jump input changed: $($item.path)" }
    }
    if($embeddedBuild.status -ne 'compiled_and_strict_linked') { throw 'Static JNI integration requires strict link validation' }
    $embeddedInputs=@($embeddedBuild.objects)+@($embeddedBuild.builtinTable,$memoryAudit,$zeroAudit)
    foreach($item in $embeddedInputs) {
        foreach($kind in @('source','header','object')) {
            $path=$item.$kind; $hash=$item.("${kind}Sha256")
            if($path -and (!$hash -or (Get-FileHash -LiteralPath $path).Hash.ToLowerInvariant() -ne $hash)) { throw "Embedded input hash mismatch: $path" }
        }
    }
    foreach($item in @(@{path=$embeddedBuild.archive;sha=$embeddedBuild.archiveSha256},@{path=$embeddedBuild.libjavaArchive.path;sha=$embeddedBuild.libjavaArchive.sha256})) {
        if((Get-FileHash -LiteralPath $item.path).Hash.ToLowerInvariant() -ne $item.sha) { throw 'Embedded archive changed' }
    }
    $preflightSource="$projectRoot/native/openjdk/embedded_preflight_probe.cpp"
    $preflightTarget=Join-Path $OutputDirectory 'embedded_preflight_probe.o'
    Run-Checked $clang @('--target=x86_64-pc-freebsd12-elf','-std=c++17','-O2','-g','-fPIC','-D_GNU_SOURCE=1','-fno-exceptions','-fno-rtti','-nostdinc++','-isysroot',$Toolchain,'-isystem',"$Toolchain/include",'-isystem',"$Toolchain/include/c++/v1",'-c',$preflightSource,'-o',$preflightTarget)
    $embeddedInputs+=@{source=$preflightSource;sourceSha256=(Get-FileHash -LiteralPath $preflightSource).Hash.ToLowerInvariant();header="$projectRoot/native/openjdk/embedded_preflight_probe.h";headerSha256=(Get-FileHash -LiteralPath "$projectRoot/native/openjdk/embedded_preflight_probe.h").Hash.ToLowerInvariant();object=$preflightTarget;objectSha256=(Get-FileHash -LiteralPath $preflightTarget).Hash.ToLowerInvariant()}
    $dependencyObjects+=@($preflightTarget,$memoryAudit.object,$zeroAudit.object,$embeddedBuild.builtinTable.object,$embeddedBuild.archive,$embeddedBuild.libjavaArchive.path,"$Toolchain/lib/libclang_rt.builtins-x86_64.a")
    $dependencyObjects+=@($jumpReceipt.objects | ForEach-Object { $_.path })
    $embeddedInputs+=@{jumpInputs=$jumpReceipt.inputs;jumpObjects=$jumpReceipt.objects;zeroInputs=$zeroReceipt.inputs}
    foreach($notice in @('LICENSE','ASSEMBLY_EXCEPTION','ADDITIONAL_LICENSE_INFO')) {
        Copy-Item -LiteralPath "$projectRoot/.deps/openjdk17-bsd/$notice" -Destination (Join-Path $stage "OpenJDK-$notice.txt")
    }
}
if ($JvmZeroBootstrap) {
    $zeroBuildPath="$projectRoot/artifacts/openjdk-zero-runtime-build.json"
    $zeroBuild=Get-Content -LiteralPath $zeroBuildPath -Raw | ConvertFrom-Json
    $zeroReference=Get-Content -LiteralPath "$projectRoot/artifacts/openjdk-zero-runtime-reference.json" -Raw | ConvertFrom-Json
    $jarReceipt=Get-Content -LiteralPath "$projectRoot/artifacts/openjdk-runtime-image-bootstrap-probe.json" -Raw | ConvertFrom-Json
    # The same local ZIP gate is enforced here and again immediately before staging.
    Run-Checked 'python' @("$projectRoot/scripts/stage-ps4-diagnostic.py",'--validate-zero-zip-inputs')
    $probeClasses=@($jarReceipt.classFiles)
    if($probeClasses.Count -ne 1 -or [IO.Path]::GetFileName($probeClasses[0].path) -ne 'Ps4JavaBootstrapProbe.class' -or $probeClasses[0].bytes -gt 65536) { throw 'Expected one bounded, source-built bootstrap probe class.' }
    $probeClass=$probeClasses[0]
    if($zeroBuild.status -ne 'compiled_and_strict_linked' -or $zeroReference.status -ne 'passed' -or $zeroReference.boundaryCasesPassed -lt 44 -or $zeroReference.buildReport.sha256 -ne (Get-FileHash -LiteralPath $zeroBuildPath).Hash.ToLowerInvariant()) { throw 'Current Zero build must pass metadata policy and runtime boundary checks.' }
    $startupReference=Get-Content -LiteralPath "$projectRoot/artifacts/openjdk-zero-startup-trace-reference.json" -Raw | ConvertFrom-Json
    if($startupReference.status -ne 'passed' -or $startupReference.buildReport.sha256 -ne (Get-FileHash -LiteralPath $zeroBuildPath).Hash.ToLowerInvariant() -or $startupReference.actualPhaseMarkersVerified -ne 365 -or $startupReference.actualPhaseMarkersVerified -ne @($zeroBuild.vmStartupTracePhases).Count -or $startupReference.recorderBoundaryChecksPassed -ne 6 -or @($startupReference.pinnedStartupSourcesPreserved).Count -ne 8 -or @($startupReference.pinnedStartupSourcesPreserved).Count -ne @($zeroBuild.vmStartupOverrides).Count) { throw 'Current startup trace must preserve pinned code and pass recorder checks.' }
    $zeroBuildHash=(Get-FileHash -LiteralPath $zeroBuildPath).Hash.ToLowerInvariant()
    $loaderReference=Get-Content -LiteralPath "$projectRoot/artifacts/openjdk-zero-class-loader-reference.json" -Raw | ConvertFrom-Json
    if($loaderReference.status -ne 'passed' -or $loaderReference.buildReport.sha256 -ne $zeroBuildHash -or $loaderReference.boundaryChecksPassed -lt 11 -or !$loaderReference.originalFailureReproduced -or !$loaderReference.loaderRelocationToActualExportVerified) { throw 'Current ClassLoader binding must pass the original-failure and real-export checks.' }
    $pathReference=Get-Content -LiteralPath "$projectRoot/artifacts/openjdk-zero-realpath-reference.json" -Raw | ConvertFrom-Json
    if($pathReference.status -ne 'passed' -or $pathReference.buildReport.sha256 -ne $zeroBuildHash -or $pathReference.boundaryChecksPassed -lt 82 -or !$pathReference.exactGeneratedSourceCompiledUnchanged -or !$pathReference.targetCanonicalizerRelocationToAdapterVerified -or !$pathReference.nullNativeResultIsUnsupportedDependencyVerified -or $pathReference.nativeErrnoAvailable -ne $false -or $pathReference.nativeErrnoAccessorCalled -ne $false) { throw 'Current native canonicalizer must pass guarded resolver checks without guessing an errno ABI.' }
    foreach($key in @('source','object')) {
        if($pathReference.canonicalizerBackend.($key+'Sha256') -ne $zeroBuild.canonicalizerBackend.($key+'Sha256') -or (Get-FileHash -LiteralPath $zeroBuild.canonicalizerBackend.$key).Hash.ToLowerInvariant() -ne $zeroBuild.canonicalizerBackend.($key+'Sha256')) { throw 'Native canonicalizer reference does not match the compiled backend.' }
    }
    $historyReference=Get-Content -LiteralPath "$projectRoot/artifacts/ps4-run-history-reference.json" -Raw | ConvertFrom-Json
    if($historyReference.status -ne 'passed' -or @($historyReference.cases).Count -lt 17 -or $historyReference.nativeSource.sha256 -ne $mainSourceHash) { throw 'Current diagnostic entry must pass retained-run reporting checks.' }
    foreach($item in @($historyReference.readerSource,$historyReference.testSource,$pathReference.testScript,$pathReference.builder,$loaderReference.builder)+@($pathReference.sdkHeaders)+@($pathReference.sourceInputsVerifiedBeforeAndAfter)) {
        if((Get-FileHash -LiteralPath $item.path).Hash.ToLowerInvariant() -ne $item.sha256) { throw "Canonicalizer/history test input changed: $($item.path)" }
    }
    $semaphoreReference=Get-Content -LiteralPath "$projectRoot/artifacts/openjdk-zero-semaphore-reference.json" -Raw | ConvertFrom-Json
    $semaphorePreflight=Get-Content -LiteralPath "$projectRoot/artifacts/openjdk-zero-semaphore-preflight-reference.json" -Raw | ConvertFrom-Json
    if($semaphoreReference.status -ne 'passed_pc_mock_real_sdk_and_production_integration' -or $semaphoreReference.caseGroups -lt 14 -or $semaphoreReference.buildReport.sha256 -ne (Get-FileHash -LiteralPath $zeroBuildPath).Hash.ToLowerInvariant() -or @($semaphoreReference.integrationChecks.PSObject.Properties | Where-Object { $_.Value -ne $true }).Count) { throw 'Current kernel semaphore adapter must pass production-bound ABI and control-flow checks.' }
    foreach($key in @('source','header','object','generatedSource','generatedObject','pinnedSource')) {
        if($semaphoreReference.productionAdapter.($key+'Sha256') -ne $zeroBuild.semaphoreAdapter.($key+'Sha256') -or (Get-FileHash -LiteralPath $zeroBuild.semaphoreAdapter.$key).Hash.ToLowerInvariant() -ne $zeroBuild.semaphoreAdapter.($key+'Sha256')) { throw 'Compiled semaphore adapter differs from tested production inputs.' }
    }
    if($semaphorePreflight.status -ne 'passed' -or $semaphorePreflight.completedCases -lt 13 -or !$semaphorePreflight.preJniFailureGateVerified -or $semaphorePreflight.successCaseMarkers -ne 8) { throw 'Native pre-JNI semaphore preflight must pass failure and cleanup checks.' }
    foreach($item in @($semaphoreReference.inputs)+@($semaphorePreflight.inputs)) {
        if((Get-FileHash -LiteralPath $item.path).Hash.ToLowerInvariant() -ne $item.sha256) { throw "Semaphore test input changed: $($item.path)" }
    }
    $helperReference=Get-Content -LiteralPath "$projectRoot/artifacts/openjdk-zero-helper-exports-reference.json" -Raw | ConvertFrom-Json
    if($helperReference.status -ne 'passed' -or $helperReference.buildReport.sha256 -ne (Get-FileHash -LiteralPath $zeroBuildPath).Hash.ToLowerInvariant() -or $helperReference.registryBoundaryChecksPassed -lt 256 -or $helperReference.oldMissingHelpersReproduced -ne 2 -or !$helperReference.fullPinnedJniUtilBodyPreserved -or !$helperReference.actualLibjavaAndCandidateDefineHelpers -or !$helperReference.auxiliaryExportsSeparatedFromJniTable -or !$helperReference.allBoundInputsVerifiedAfterTests -or @($helperReference.integrationChecks.PSObject.Properties | Where-Object { $_.Value -ne $true }).Count) { throw 'Typed platform-string helpers must pass production-bound lookup and pinned-implementation checks.' }
    foreach($key in @('source','object')) {
        if($helperReference.productionRegistry.($key+'Sha256') -ne $zeroBuild.builtinRegistry.($key+'Sha256') -or (Get-FileHash -LiteralPath $zeroBuild.builtinRegistry.$key).Hash.ToLowerInvariant() -ne $zeroBuild.builtinRegistry.($key+'Sha256')) { throw 'Tested helper registry differs from the linked production registry.' }
    }
    foreach($item in @($helperReference.inputs)) {
        if((Get-FileHash -LiteralPath $item.path).Hash.ToLowerInvariant() -ne $item.sha256) { throw "Helper export test input changed: $($item.path)" }
    }
    $stressReference=Get-Content -LiteralPath "$projectRoot/artifacts/openjdk-zero-java-stress-reference.json" -Raw | ConvertFrom-Json
    $stressFlags=@('baselineFourMethodResultsPreserved','manualFakeGcRejected','actualGcCollectionObservedOnDesktop','actualJniCallbacksFromFourJavaWorkersOnDesktop','actualProductionCallbackBodiesExecutedOnDesktop','actualPostCreateControlFlowExecutedOnDesktop','failureStopsLaterStagesAndDestroysVm','allStressWorkersJoinedOnSuccessAndFailure','rejectedStressJniSignatureVerified','partialNativeCallbackCoverageRejected','sourceBuiltProbeBytecodeExecutedOnDesktop','nativeStressCountersAtomic','allBoundInputsUnchangedAfterTests','coordinatorCancellationDuringNativeCallbackVerified','heldMonitorRegressionReproduced','noNonDaemonStressWorkersOnFailure','actualJavaZipChecksOnDesktop','zipFailureRejectedAndVmDestroyed')
    if($stressReference.status -ne 'passed' -or $stressReference.failureCasesPassed -lt 11 -or @($stressReference.cases.PSObject.Properties).Count -lt 12 -or $stressReference.expectedZipRoundTripReturn -ne 127 -or $stressReference.expectedGcProofReturn -ne 7 -or $stressReference.expectedStressReturn -ne 1108823318528 -or $stressReference.expectedStressCallbackCalls -ne 256 -or $stressReference.expectedStressCallbackThreadMask -ne 15 -or $stressReference.consoleTested -ne $false -or $stressReference.orbisRuntimeCompatible -ne $false -or @($stressFlags | Where-Object { $stressReference.$_ -ne $true }).Count) { throw 'Observed GC, worker JNI stress and ZIP must pass real desktop execution and failure/cleanup checks.' }
    if($stressReference.executedProbeBuildReport.sha256 -ne (Get-FileHash -LiteralPath "$projectRoot/artifacts/openjdk-runtime-image-bootstrap-probe.json").Hash.ToLowerInvariant() -or $stressReference.executedProbeArchive.sha256 -ne $jarReceipt.archive.sha256 -or $stressReference.executedProbeClass.sha256 -ne $probeClass.sha256 -or $stressReference.nativeProbeSource.sha256 -ne (Get-FileHash -LiteralPath "$projectRoot/native/openjdk/zero_bootstrap_probe.cpp").Hash.ToLowerInvariant() -or $stressReference.nativeProbeHeader.sha256 -ne (Get-FileHash -LiteralPath "$projectRoot/native/openjdk/zero_bootstrap_probe.h").Hash.ToLowerInvariant()) { throw 'Desktop GC/JNI tests must bind the exact packaged bytecode and native stage source.' }
    foreach($item in @($stressReference.inputs)) {
        if((Get-FileHash -LiteralPath $item.path).Hash.ToLowerInvariant() -ne $item.sha256) { throw "GC/JNI test input changed: $($item.path)" }
    }
    $formatterReference=Get-Content -LiteralPath "$projectRoot/artifacts/openjdk-zero-probe-report-reference.json" -Raw | ConvertFrom-Json
    if($formatterReference.status -ne 'passed' -or @($formatterReference.cases).Count -lt 34 -or $formatterReference.sourceSha256 -ne $stressReference.nativeProbeSource.sha256) { throw 'GC/stress/ZIP reporting must reject pending, stale or incomplete proof states.' }
    $zeroAddedReferences=@('openjdk-zero-class-loader-reference.json','openjdk-zero-realpath-reference.json','ps4-run-history-reference.json','openjdk-zero-semaphore-reference.json','openjdk-zero-semaphore-preflight-reference.json','openjdk-zero-helper-exports-reference.json','openjdk-zero-java-stress-reference.json','libzip-native-reference.json') | ForEach-Object { $receiptPath=Join-Path $projectRoot "artifacts/$_"; @{path=$receiptPath;sha256=(Get-FileHash -LiteralPath $receiptPath).Hash.ToLowerInvariant()} }
    foreach($item in @($zeroBuild.inputs)+@($zeroBuild.hotspotArchive,$zeroBuild.libjavaArchive,$zeroBuild.runtimeHost,$zeroBuild.configurationHeader,$zeroBuild.runtimeImage,$zeroBuild.jimageArchive,$zeroBuild.zipArchive,$zeroBuild.zipBuildReport,$zeroBuild.zipZlibArchive,$jarReceipt.archive,$probeClass)) {
        if(!$item.path -or !$item.sha256 -or (Get-FileHash -LiteralPath $item.path).Hash.ToLowerInvariant() -ne $item.sha256) { throw "Zero input changed: $($item.path)" }
    }
    foreach($unit in @($zeroBuild.builtinTable,$zeroBuild.builtinRegistry)) {
        foreach($key in @('source','object')) {
            if(!$unit.$key -or (Get-FileHash -LiteralPath $unit.$key).Hash.ToLowerInvariant() -ne $unit.($key+'Sha256')) { throw 'Zero JNI registry/table input changed.' }
        }
    }
    $probeBaseImage=$(if($zeroBuild.baseRuntimeImage){$zeroBuild.baseRuntimeImage}else{$zeroBuild.runtimeImage})
    if($jarReceipt.runtimeImage.sha256 -ne $probeBaseImage.sha256 -or $jarReceipt.candidateBytecodeExecuted) { throw 'Probe bytecode must match the source-built base image.' }
    $zeroHeader=Join-Path $OutputDirectory 'zero_probe_inputs.h'
    $zeroDefinitions=@("#define PS4JAVA_ZERO_IMAGE_BYTES $($zeroBuild.runtimeImage.bytes)ULL", "#define PS4JAVA_ZERO_IMAGE_SHA256 `"$($zeroBuild.runtimeImage.sha256)`"", "#define PS4JAVA_ZERO_JAR_BYTES $($jarReceipt.archive.bytes)ULL", "#define PS4JAVA_ZERO_JAR_SHA256 `"$($jarReceipt.archive.sha256)`"", "#define PS4JAVA_ZERO_CLASS_BYTES $($probeClass.bytes)", "#define PS4JAVA_ZERO_CLASS_SHA256 `"$($probeClass.sha256)`"") -join "`n"
    [IO.File]::WriteAllText($zeroHeader,$zeroDefinitions,[Text.UTF8Encoding]::new($false))
    $zeroSource="$projectRoot/native/openjdk/zero_bootstrap_probe.cpp"
    $zeroTarget=Join-Path $OutputDirectory 'zero_bootstrap_probe.o'
    $zeroSemHeader="$projectRoot/native/openjdk/orbis_semaphore.h"
    $zeroClockHeader="$projectRoot/native/openjdk/orbis_clock.hpp"
    $zeroSemHeaderHash=(Get-FileHash -LiteralPath $zeroSemHeader).Hash.ToLowerInvariant()
    $zeroClockHeaderHash=(Get-FileHash -LiteralPath $zeroClockHeader).Hash.ToLowerInvariant()
    Run-Checked $clang @('--target=x86_64-pc-freebsd12-elf','-std=c++17','-O2','-g','-fPIC','-Wformat','-Werror=format','-D_GNU_SOURCE=1','-fno-exceptions','-fno-rtti','-nostdinc++','-isysroot',$Toolchain,'-isystem',"$Toolchain/include",'-isystem',"$Toolchain/include/c++/v1",'-I',$OutputDirectory,'-I',$zeroBuild.directory,'-I',"$projectRoot/native/openjdk",'-I',"$projectRoot/native/libjava",'-I',"$projectRoot/.deps/openjdk17-bsd/src/java.base/share/native/include",'-I',"$projectRoot/.deps/openjdk17-bsd/src/java.base/unix/native/include",'-c',$zeroSource,'-o',$zeroTarget)
    # This mode uses the six-object jimage derivative and the real ZIP implementation.
    # Resolve cyclic static dependencies as a group, with one copy of the bound zlib.
    $hostObject=$zeroBuild.runtimeHost.path
    $replacedArchives=@($imageBuild.archive,$zeroBuild.zipZlibArchive.path) | ForEach-Object { [IO.Path]::GetFullPath($_) }
    $dependencyObjects=@($dependencyObjects | Where-Object { [IO.Path]::GetFullPath($_) -notin $replacedArchives })
    $dependencyObjects+=@($zeroTarget,$zeroBuild.builtinTable.object,'--start-group',$zeroBuild.hotspotArchive.path,$zeroBuild.libjavaArchive.path,$zeroBuild.jimageArchive.path,$zeroBuild.zipArchive.path,$zeroBuild.zipZlibArchive.path,"$Toolchain/lib/libclang_rt.builtins-x86_64.a",'--end-group')
    $zeroInputs=@{source=$zeroSource;sourceSha256=(Get-FileHash -LiteralPath $zeroSource).Hash.ToLowerInvariant();header="$projectRoot/native/openjdk/zero_bootstrap_probe.h";headerSha256=(Get-FileHash -LiteralPath "$projectRoot/native/openjdk/zero_bootstrap_probe.h").Hash.ToLowerInvariant();object=$zeroTarget;objectSha256=(Get-FileHash -LiteralPath $zeroTarget).Hash.ToLowerInvariant();generatedHeader=$zeroHeader;generatedHeaderSha256=(Get-FileHash -LiteralPath $zeroHeader).Hash.ToLowerInvariant();hashHeader="$projectRoot/native/openjdk/probe_sha256.h";hashHeaderSha256=(Get-FileHash -LiteralPath "$projectRoot/native/openjdk/probe_sha256.h").Hash.ToLowerInvariant()}
    if((Get-FileHash -LiteralPath $zeroSemHeader).Hash.ToLowerInvariant() -ne $zeroSemHeaderHash -or (Get-FileHash -LiteralPath $zeroClockHeader).Hash.ToLowerInvariant() -ne $zeroClockHeaderHash) { throw 'Semaphore probe headers changed during compilation.' }
    $zeroInputs['semaphoreHeader']=$zeroSemHeader;$zeroInputs['semaphoreHeaderSha256']=$zeroSemHeaderHash
    $zeroInputs['clockHeader']=$zeroClockHeader;$zeroInputs['clockHeaderSha256']=$zeroClockHeaderHash
    New-Item -ItemType Directory -Force -Path (Join-Path $stage 'runtime/lib') | Out-Null
    Copy-Item -LiteralPath $zeroBuild.runtimeImage.path -Destination (Join-Path $stage 'runtime/lib/modules')
    Copy-Item -LiteralPath $jarReceipt.archive.path -Destination (Join-Path $stage 'runtime/ps4-java-bootstrap-probe.jar')
    Copy-Item -LiteralPath $probeClass.path -Destination (Join-Path $stage 'runtime/Ps4JavaBootstrapProbe.class')
    foreach($notice in @('LICENSE','ASSEMBLY_EXCEPTION','ADDITIONAL_LICENSE_INFO')) { Copy-Item -LiteralPath "$projectRoot/.deps/openjdk17-bsd/$notice" -Destination (Join-Path $stage "OpenJDK-$notice.txt") }
}
if ($NioMetadataProbe) { $dependencyObjects += @($nioProbeObject,$nioBackend.object.path) }
$linkFlags = @('--eh-frame-hdr')
$linkScript = "$Toolchain/link.x"
if ($JvmBootstrapProbe -or $JvmEmbeddedPreflight -or $JvmZeroBootstrap) { $linkFlags += @('--no-undefined','-lc++abi') }
if ($MesaProbe) {
    $linkFlags += '--gc-sections'
    $linkScript = Join-Path $OutputDirectory 'mesa-link.x'
    Run-Checked 'python' @("$projectRoot/scripts/prepare-mesa-link.py",'--sdk-script',"$Toolchain/link.x",'--output',$linkScript)
}
Run-Checked $linker (@('-m','elf_x86_64','-pie','--script',$linkScript,'--script',"$projectRoot/native/ps4/crt-arrays.ld") + $linkFlags + @('-o',$elf,"$Toolchain/lib/crt1.o",$object,$hostObject) + $dependencyObjects + @("-L$Toolchain/lib",'-lc','-lkernel','-lc++','-lm','-lSceVideoOut','-lScePad','-lSceUserService','-lSceSysmodule','-lSceSystemService'))
$previousSdk=$env:OO_PS4_TOOLCHAIN; $previousRoll=$env:DOTNET_ROLL_FORWARD
try {
    $env:OO_PS4_TOOLCHAIN=$Toolchain
    # The pinned LibOrbisPkg CLI targets .NET Core 3.0; use an installed supported major runtime.
    $env:DOTNET_ROLL_FORWARD='Major'
    Run-Checked (Join-Path $tools 'create-fself.exe') @('-in',$elf,'-out',$oelf,'--eboot',$eboot,'--paid','0x3800000000000011','--authinfo',$authInfo)
    if ($NoPackage) { Write-Host "Diagnostic SELF: $eboot (console execution unverified)"; return }
    Copy-Item -LiteralPath (Join-Path $Toolchain 'samples/graphics/sce_sys/about/right.sprx') -Destination (Join-Path $stage 'sce_sys/about/right.sprx')
    # Canonical OpenOrbis packages include both shim PRXs, including on builds
    # whose ELF imports only libkernel and the platform service modules.
    foreach ($module in @('libc.prx','libSceFios2.prx')) {
        Copy-Item -LiteralPath (Join-Path $Toolchain "samples/graphics/sce_module/$module") -Destination (Join-Path $stage "sce_module/$module") -ErrorAction Stop
    }
    Run-Checked 'python' @("$projectRoot/native/ps4/package_icon.py",(Join-Path $stage 'sce_sys/icon0.png'))
    $pkgTool=Join-Path $tools 'PkgTool.Core.exe'
    $sfo=Join-Path $stage 'sce_sys/param.sfo'
    $content = if ($Probe -eq 'boot') {'IV0000-PSJV00002_00-PS4JAVABOOT00000'} else {'IV0000-PSJV00001_00-PS4JAVAPROBE0000'}
    $titleId = if ($Probe -eq 'boot') {'PSJV00002'} else {'PSJV00001'}
    $title = if ($Probe -eq 'boot') {'PS4 Java Boot Control'} else {'PS4 Java Runtime Diagnostics'}
    $appVersion = if ($JvmBootstrapProbe) {'1.18'} elseif ($FileMetadataProbe) {'1.17'} elseif ($JvmIdentityProbe) {'1.16'} elseif ($JvmProtectionProbe) {'1.15'} elseif ($LibjavaIoProbe) {'1.14'} elseif ($JvmModuleProbe) {'1.13'} elseif ($JvmContextProbe) {'1.12'} elseif ($JvmOsProbe) {'1.11'} elseif ($JvmFoundationProbe) {'1.10'} elseif ($LwjglCoreProbe) {'1.09'} elseif ($MesaProbe) {'1.08'} elseif ($RuntimeDependencies) {'1.07'} else {'1.06'}
    if($JvmEmbeddedPreflight) { $appVersion='1.19' }
    if($JvmZeroBootstrap) { $appVersion='1.28' }
    if($NioMetadataProbe) { $appVersion='1.29' }
    Run-Checked $pkgTool @('sfo_new',$sfo)
    $entries=@(
        @('APP_TYPE','Integer','4','1'),@('APP_VER','Utf8','8',$appVersion),@('ATTRIBUTE','Integer','4','0'),
        @('CATEGORY','Utf8','4','gd'),@('CONTENT_ID','Utf8','48',$content),@('DOWNLOAD_DATA_SIZE','Integer','4','0'),
        @('SYSTEM_VER','Integer','4','0'),@('TITLE','Utf8','128',$title),
        @('TITLE_ID','Utf8','12',$titleId),@('VERSION','Utf8','8',$appVersion)
    )
    foreach($entry in $entries) { Run-Checked $pkgTool @('sfo_setentry',$sfo,$entry[0],'--type',$entry[1],'--maxsize',$entry[2],'--value',$entry[3]) }
    $packageFiles = 'eboot.bin sce_sys/about/right.sprx sce_sys/param.sfo sce_sys/icon0.png sce_module/libc.prx sce_module/libSceFios2.prx'
    if ($JvmBootstrapProbe -or $JvmEmbeddedPreflight -or $JvmZeroBootstrap) { $packageFiles += ' OpenJDK-LICENSE.txt OpenJDK-ASSEMBLY_EXCEPTION.txt OpenJDK-ADDITIONAL_LICENSE_INFO.txt' }
    if ($JvmZeroBootstrap) { $packageFiles += ' runtime/lib/modules runtime/ps4-java-bootstrap-probe.jar runtime/Ps4JavaBootstrapProbe.class' }
    if ($LibjavaIoProbe) { $packageFiles += ' libjava-NOTICES.txt' }
    if ($JvmFoundationProbe) { $packageFiles += ' fixtures/java-base.modules fixtures/LICENSE.txt' }
    if ($RuntimeDependencies) {
        $noticePath = Join-Path $stage 'sce_sys/about/runtime-dependencies.txt'
        $notice = $(if($JvmZeroBootstrap){"Experimental source-built Java base runtime and probe; Minecraft is not included.`n"}else{"Native runtime dependency probe. Java/Minecraft are not included.`n"}) + "`nlibffi 3.4.8: MIT; source https://github.com/libffi/libffi/releases/tag/v3.4.8 ; license follows.`n"
        $notice += (Get-Content -LiteralPath "$projectRoot/.deps/libffi-3.4.8/LICENSE" -Raw)
        $notice += "`n`nzlib 1.3.2: zlib license; source https://zlib.net/zlib-1.3.2.tar.gz ; license follows.`n"
        $notice += (Get-Content -LiteralPath "$projectRoot/.deps/zlib-1.3.2/LICENSE" -Raw)
        $notice += "`n`nOpenJDK fdlibm: GPL v2 with Classpath exception; source https://github.com/battleblow/jdk17u/tree/4393b4c31a406bdf46aea1c092c1828846a5b962/src/java.base/share/native/libfdlibm ; license follows.`n"
        $notice += (Get-Content -LiteralPath "$projectRoot/.deps/openjdk17-bsd/LICENSE" -Raw)
        $notice += (Get-Content -LiteralPath "$projectRoot/.deps/openjdk17-bsd/ADDITIONAL_LICENSE_INFO" -Raw)
        if ($MesaProbe) {
            $notice += "`n`nMesa 25.0.7 OSMesa/softpipe: source https://archive.mesa3d.org/mesa-25.0.7.tar.xz ; licensing details follow.`n"
            $notice += (Get-Content -LiteralPath "$projectRoot/.deps/mesa-source/mesa-25.0.7/docs/license.rst" -Raw)
            if (!(Test-Path -LiteralPath "$projectRoot/artifacts/mesa-license-notices.txt")) { throw 'Run python scripts/write-mesa-notices.py for full Mesa license/copyright notices.' }
            $notice += (Get-Content -LiteralPath "$projectRoot/artifacts/mesa-license-notices.txt" -Raw)
        }
        if ($LwjglCoreProbe) {
            $notice += "`n`nLWJGL 3.3.1 core native wrapper probe: BSD license; source https://github.com/LWJGL/lwjgl3/tree/ad602750ad87939276d1889b28a757061e90715b ; license follows.`n"
            $notice += (Get-Content -LiteralPath "$projectRoot/build/lwjgl-ps4/LWJGL-LICENSE.txt" -Raw)
        }
        if ($JvmFoundationProbe) {
            if ((Get-FileHash -LiteralPath $imageBuild.notices).Hash.ToLowerInvariant() -ne $imageBuild.noticesSha256) { throw 'Jimage reader notices differ from build evidence.' }
            $notice += "`n`n" + (Get-Content -LiteralPath $imageBuild.notices -Raw)
        }
        [IO.File]::WriteAllText($noticePath,$notice,[Text.UTF8Encoding]::new($false))
        $packageFiles += ' sce_sys/about/runtime-dependencies.txt'
    }
    Push-Location -LiteralPath $stage
    try {
        Run-Checked (Join-Path $tools 'create-gp4.exe') @('-out','diagnostic.gp4',"--content-id=$content",'--files',$packageFiles)
        if ($JvmFoundationProbe) {
            # The SDK generator has a fixed directory list. Describe the real
            # fixture directory to the PKG builder rather than editing the SDK.
            [xml]$gp4 = Get-Content -LiteralPath 'diagnostic.gp4' -Raw
            $fixtureDir = $gp4.CreateElement('dir')
            $fixtureDir.SetAttribute('targ_name','fixtures')
            $null = $gp4.psproject.rootdir.AppendChild($fixtureDir)
            $gp4.Save((Join-Path $stage 'diagnostic.gp4'))
        }
        if ($JvmZeroBootstrap) {
            [xml]$gp4=Get-Content -LiteralPath 'diagnostic.gp4' -Raw
            $runtimeDir=$gp4.CreateElement('dir');$runtimeDir.SetAttribute('targ_name','runtime')
            $libDir=$gp4.CreateElement('dir');$libDir.SetAttribute('targ_name','lib');$null=$runtimeDir.AppendChild($libDir)
            $null=$gp4.psproject.rootdir.AppendChild($runtimeDir);$gp4.Save((Join-Path $stage 'diagnostic.gp4'))
        }
        Run-Checked $pkgTool @('pkg_build','diagnostic.gp4',$OutputDirectory)
    } finally { Pop-Location }
    $package=Join-Path $OutputDirectory "$content.pkg"
    if (!(Test-Path -LiteralPath $package)) { throw 'PKG tool returned success but no package was created.' }
    $validation=& $pkgTool pkg_validate $package 2>&1
    $validation | ForEach-Object { Write-Host $_ }
    if($LASTEXITCODE -ne 0 -or ($validation -join "`n") -match '\[(FAIL|ERROR|BAD)\]') { throw 'Built package failed hash/signature validation.' }
    $packageHash = (Get-FileHash -LiteralPath $package -Algorithm SHA256).Hash.ToLowerInvariant()
    $extracted = Join-Path $OutputDirectory "extracted-$appVersion-$($packageHash.Substring(0,12))"
    Run-Checked $pkgTool @('pkg_extract',$package,$extracted)
    Run-Checked 'python' @("$projectRoot/scripts/verify-ps4-artifacts.py",'--output',$OutputDirectory,'--extract-dir',$extracted)
    $report=[ordered]@{schema=1;target='ps4';probe=$Probe;appVersion=$appVersion;titleId=$titleId;firmwareTarget='11.00';openorbis='0.5.4';consoleTested=$false;nativeGameplay='unavailable';packageValidation='passed';runtimeModules=@('sce_module/libc.prx','sce_module/libSceFios2.prx');pkg=(Split-Path $package -Leaf);sha256=$packageHash;extractedDirectory=$extracted}
    $report['selfAuthInfo'] = 'OpenOrbis sample / Payload Guest 136-byte AUTHINFO; statically verified'
    $report['mainInputs'] = $mainInputs
    if($RuntimeDependencies) { $report['runtimeDependencies'] = @('libffi 3.4.8','zlib 1.3.2','OpenJDK17 fdlibm'); $report['runtimeDependenciesConsoleTested'] = $false }
    if($MesaProbe) { $report['mesaProbe'] = 'Mesa 25.0.7 OSMesa/softpipe core3.2, GLSL150, texture/depth/FBO/readback'; $report['mesaConsoleTested'] = $false; $report['mesaArtifacts'] = $mesaManifest.sha256; $report['jvmSynchronizationProbe'] = $syncEvidence.objectSha256 }
    if($LwjglCoreProbe) { $report['lwjglCoreVersion']='3.3.1'; $report['lwjglCoreArchiveSha256']=$lwjglBuild.archiveSha256; $report['lwjglCoreProbeSha256']=$lwjglBuild.probeObjectSha256; $report['lwjglCoreConsoleTested']=$false; $report['jniExecuted']=$false }
    if($JvmFoundationProbe) { $report['jvmFoundationProbe']=$true; $report['jimageReaderArchiveSha256']=$imageBuild.archiveSha256; $report['jimageProbeSha256']=$imageProbe.probe.sha256; $report['memoryQueryObjectSha256']=$imageProbe.memory.sha256; $report['jimageFixtureSha256']=$imageProbe.fixture.sha256; $report['jimageFixtureRuntimeCompatible']=$false }
    if($JvmOsProbe) { $report['jvmOsProbe']=$true; $report['jvmOsObjects']=$osProbes.objects; $report['signalDeliveryConsoleVerified']=$false }
    if($JvmContextProbe) { $report['jvmContextProbe']=$true; $report['contextOverlay']=$osProbes.overlay }
    if($JvmModuleProbe) { $report['jvmModuleProbe']=$true }
    if($JvmProtectionProbe) { $report['jvmProtectionProbe']=$true }
    if($JvmIdentityProbe) { $report['jvmIdentityProbe']=$true; $report['jvmIdentityInputs']=$identityInputs }
    if($JvmBootstrapProbe) { $report['jvmBootstrapProbe']=$true; $report['jvmBootstrapInputs']=$bootstrapInputs; $report['hotspotBootstrapBuild']=$bootstrapBuild }
    if($FileMetadataProbe) { $report['fileMetadataProbe']=$true; $report['fileMetadataInputs']=$metadataInputs }
    if($JvmEmbeddedPreflight) { $report['embeddedPreflight']=$true; $report['embeddedInputs']=$embeddedInputs; $report['embeddedBuild']=$embeddedBuild; $report['javaExecuted']=$false }
    if($JvmZeroBootstrap) { $report['zeroBootstrap']=$true; $report['zeroInputs']=$zeroInputs; $report['zeroBuild']=$zeroBuild; $report['zeroBuildReportSha256']=(Get-FileHash -LiteralPath $zeroBuildPath).Hash.ToLowerInvariant(); $report['zeroAddedReferences']=$zeroAddedReferences; $report['probeBytecode']=$jarReceipt; $report['javaExecuted']=$false }
    if($LibjavaIoProbe) { $report['libjavaIoProbe']=$true; $report['libjavaIoBuild']=$ioProbes }
    if($NioMetadataProbe) { $report['nioNativeMetadataProbe']=$true; $report['nioMetadataInputs']=$nioInputs }
    $report | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath (Join-Path $OutputDirectory 'build-evidence.json') -Encoding utf8
    Write-Host "Built diagnostic PKG: $package (console execution unverified)"
} finally { $env:OO_PS4_TOOLCHAIN=$previousSdk; $env:DOTNET_ROLL_FORWARD=$previousRoll }

