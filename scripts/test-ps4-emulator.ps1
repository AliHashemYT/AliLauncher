[CmdletBinding()]
param(
    [ValidateSet('boot','diagnostic')] [string]$Probe = 'diagnostic',
    [ValidateSet('marked','absent','unmarked')] [string]$Usb = 'marked',
    [ValidateSet('global','sandbox')] [string]$MountLayout = 'global',
    [ValidateRange(0,7)] [int]$UsbSlot = 0,
    [ValidateRange(5,45)] [int]$Seconds = 15,
    [switch]$Production,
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
    [switch]$NioMetadataProbe,
    [string]$BuildDirectory='',
    [string]$RunDirectory=''
)
$ErrorActionPreference = 'Stop'
if ($NioMetadataProbe) { $JvmZeroBootstrap=$true }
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
$root = Split-Path $PSScriptRoot -Parent
& (Join-Path $PSScriptRoot 'bootstrap-emulator.ps1')
$emulator = Join-Path $root '.deps/shadps4-0.19.0/shadPS4.exe'
$normalBuild = Join-Path $root $(if($JvmBootstrapProbe) {'build/ps4-jni-bootstrap'} elseif($FileMetadataProbe) {'build/ps4-file-metadata'} elseif($JvmIdentityProbe) {'build/ps4-jvm-identity'} elseif($JvmProtectionProbe) {'build/ps4-jvm-protection'} elseif($LibjavaIoProbe) {'build/ps4-libjava-io'} elseif($JvmModuleProbe) {'build/ps4-jvm-module-context'} elseif($JvmContextProbe) {'build/ps4-jvm-context'} elseif($JvmOsProbe) {'build/ps4-jvm-os'} elseif($JvmFoundationProbe) {'build/ps4-jvm-foundation'} elseif($LwjglCoreProbe) {'build/ps4-lwjgl'} elseif($MesaProbe) {'build/ps4-mesa'} elseif($RuntimeDependencies) {'build/ps4-runtime'} elseif($Probe -eq 'boot') {'build/ps4-boot'} else {'build/ps4'})
$mode = if ($Production) {'production'} else {'smoke'}
if($BuildDirectory) { $normalBuild=[IO.Path]::GetFullPath($BuildDirectory) }
$run = Join-Path $root "build/emulator/$Probe-$mode-$Usb-$MountLayout-$UsbSlot-$(Get-Date -Format yyyyMMdd-HHmmss-fff)"
if($RunDirectory) { $run=[IO.Path]::GetFullPath($RunDirectory) }
$user = Join-Path $run 'user'
$usbDirectory = Join-Path $run 'usb0'
$consoleMount = if ($MountLayout -eq 'sandbox') {"/usb$UsbSlot"} else {"/mnt/usb$UsbSlot"}
New-Item -ItemType Directory -Force -Path $user,$usbDirectory | Out-Null
# Isolated, fresh home directories bypass an irrelevant first-run migration dialog.
foreach ($id in @(1000,1001,1002,1003)) {
    foreach ($name in @('savedata','trophy','inputs')) {
        New-Item -ItemType Directory -Force -Path (Join-Path $user "home/$id/$name") | Out-Null
    }
}
@{Log=@{type='msvc';filter='*:Info';sync=$true;flush_level='info';skip_duplicate=$true};General=@{discord_rpc_enabled=$false;enable_upnp=$false;shad_net_enabled=$false}} |
    ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $user 'config.json') -Encoding utf8NoBOM
if ($Usb -eq 'marked') {
    Set-Content -LiteralPath (Join-Path $usbDirectory 'PS4-Java-Readme.txt') -Value 'EMULATOR TEST FIXTURE - NOT CONSOLE EVIDENCE' -Encoding utf8NoBOM
}
$gameRoot = Join-Path $normalBuild 'package'
if (!$Production) {
    $testBuild = Join-Path $run 'target'
    Copy-Item -LiteralPath $gameRoot -Destination (Join-Path $testBuild 'package') -Recurse -Force
    & (Join-Path $PSScriptRoot 'build-ps4.ps1') -Probe $Probe -OutputDirectory $testBuild -NoPackage -EmulatorSmoke -RuntimeDependencies:$RuntimeDependencies -MesaProbe:$MesaProbe -LwjglCoreProbe:$LwjglCoreProbe -JvmFoundationProbe:$JvmFoundationProbe -JvmOsProbe:$JvmOsProbe -JvmContextProbe:$JvmContextProbe -JvmModuleProbe:$JvmModuleProbe -LibjavaIoProbe:$LibjavaIoProbe -JvmProtectionProbe:$JvmProtectionProbe -JvmIdentityProbe:$JvmIdentityProbe -FileMetadataProbe:$FileMetadataProbe -JvmBootstrapProbe:$JvmBootstrapProbe -JvmEmbeddedPreflight:$JvmEmbeddedPreflight -JvmZeroBootstrap:$JvmZeroBootstrap -NioMetadataProbe:$NioMetadataProbe
    $gameRoot = Join-Path $testBuild 'package'
}
$info = [Diagnostics.ProcessStartInfo]::new()
$info.FileName=$emulator
$info.WorkingDirectory=$run
$info.UseShellExecute=$false
$info.CreateNoWindow=$true
$info.WindowStyle='Hidden'
$info.RedirectStandardOutput=$true
$info.RedirectStandardError=$true
$info.RedirectStandardInput=$true
$info.Environment['SHADPS4_ENABLE_IPC']='true'
foreach ($argument in @('-g',(Join-Path $gameRoot 'eboot.bin'),'--fullscreen','false')) { $info.ArgumentList.Add($argument) }
if ($Usb -ne 'absent') {
    foreach ($argument in @('--mount',$usbDirectory,$consoleMount)) { $info.ArgumentList.Add($argument) }
}
$process = [Diagnostics.Process]::Start($info)
$stdout=$process.StandardOutput.ReadToEndAsync()
$stderr=$process.StandardError.ReadToEndAsync()
$process.StandardInput.WriteLine('RUN')
$process.StandardInput.WriteLine('START')
$process.StandardInput.Flush()
$naturalExit=$process.WaitForExit($Seconds * 1000)
if (!$naturalExit) {
    $process.StandardInput.WriteLine('STOP')
    $process.StandardInput.Flush()
    if (!$process.WaitForExit(3000)) { $process.Kill(); $process.WaitForExit() }
}
$stdout.Result | Set-Content -LiteralPath (Join-Path $run 'stdout.log') -Encoding utf8NoBOM
$stderr.Result | Set-Content -LiteralPath (Join-Path $run 'stderr.log') -Encoding utf8NoBOM
$report = [ordered]@{schema=1;evidence='emulator-only';emulator='shadPS4 0.19.0';probe=$Probe;mode=$mode;usbFixture=$Usb;runDirectory=$run;naturalExit=$naturalExit;exitCode=$process.ExitCode;targetSha256=(Get-FileHash -LiteralPath (Join-Path $gameRoot 'eboot.bin')).Hash.ToLowerInvariant();nativeGameplay='unavailable';consoleValidated=$false}
$report['productionTargetSha256'] = (Get-FileHash -LiteralPath (Join-Path $normalBuild 'package/eboot.bin')).Hash.ToLowerInvariant()
$report['mesaProbe'] = [bool]$MesaProbe
$report['lwjglCoreProbe'] = [bool]$LwjglCoreProbe
$report['jvmFoundationProbe'] = [bool]$JvmFoundationProbe
$report['jvmOsProbe'] = [bool]$JvmOsProbe
$report['jvmContextProbe'] = [bool]$JvmContextProbe
$report['jvmModuleProbe'] = [bool]$JvmModuleProbe
$report['libjavaIoProbe'] = [bool]$LibjavaIoProbe
$report['jvmProtectionProbe'] = [bool]$JvmProtectionProbe
$report['jvmIdentityProbe'] = [bool]$JvmIdentityProbe
$report['jvmBootstrapProbe'] = [bool]$JvmBootstrapProbe
$report['fileMetadataProbe'] = [bool]$FileMetadataProbe
$report['zeroBootstrap'] = [bool]$JvmZeroBootstrap
$checks = [ordered]@{}
$report['consoleMount'] = $consoleMount
$dataDirectory = Join-Path $user 'data/ps4java'
$appLog = Join-Path $dataDirectory $(if($Probe -eq 'boot') {'boot-probe.log'} else {'diagnostic.log'})
$logText = if(Test-Path -LiteralPath $appLog) { Get-Content -LiteralPath $appLog -Raw } else {''}
foreach ($service in @('videoout','user service','pad')) {
    $separator = if($Probe -eq 'boot') {' = '} else {': '}
    $loadedAt = $logText.IndexOf("$service module${separator}0")
    $callAt = $logText.IndexOf($(if($Probe -eq 'boot') {'CALL sceVideoOutOpen'} else {'stage=call sceVideoOutOpen'}))
    $checks["${service}_loaded_before_video"] = $loadedAt -ge 0 -and $callAt -gt $loadedAt
}
if($Probe -eq 'boot') {
    $checks['first_frame_presented'] = $logText.Contains('FIRST FRAME PRESENTED = 0')
} else {
    $capabilityPath = Join-Path $dataDirectory 'capabilities.json'
    $capabilities = if(Test-Path -LiteralPath $capabilityPath) { Get-Content -LiteralPath $capabilityPath -Raw | ConvertFrom-Json } else {$null}
    $checks['report_identity_matches_log'] = $null -ne $capabilities -and $capabilities.runId -and $logText.Contains("stage=run-id=$($capabilities.runId)") -and $logText.Contains("main-entry diagnostic $($capabilities.appVersion)")
    foreach ($name in @('display','pad','storage','heap','threads','clock')) {
        $checks[$name] = $null -ne $capabilities -and $capabilities.probes.$name.code -eq 0
    }
    if($RuntimeDependencies) {
        foreach($name in @('libffiCalls','zlibCompression','openjdkMath')) { $checks[$name] = $null -ne $capabilities -and $capabilities.probes.$name.status -eq 'passed' -and $capabilities.probes.$name.code -eq 0 }
        $checks['ffi_nine_cases_passed'] = $null -ne $capabilities -and $capabilities.probes.libffiDetails.completedCases -eq 9 -and $capabilities.probes.libffiDetails.failedCases -eq 0
        $checks['closures_remain_unavailable'] = $null -ne $capabilities -and $capabilities.probes.libffiDetails.closures -eq 'unavailable'
        $checks['java_remains_unavailable'] = $null -ne $capabilities -and $capabilities.probes.java17.status -eq 'unavailable' -and $capabilities.nativePlay -eq $false
    }
    if($MesaProbe) {
        $checks['jvm_synchronization_passed'] = $null -ne $capabilities -and $capabilities.probes.jvmSynchronization.status -eq 'passed' -and $capabilities.probes.jvmSynchronization.code -eq 0
        $checks['jvm_sync_eight_cases_passed'] = $null -ne $capabilities -and $capabilities.probes.jvmSynchronization.completedCases -eq 8 -and $capabilities.probes.jvmSynchronization.failedCases -eq 0
        $checks['jvm_sync_canaries_intact'] = $null -ne $capabilities -and $capabilities.probes.jvmSynchronization.canariesIntact -eq $true
        $checks['mesa_correct_version'] = $null -ne $capabilities -and $capabilities.appVersion -eq $(if($JvmBootstrapProbe){'1.18'}elseif($FileMetadataProbe){'1.17'}elseif($JvmIdentityProbe){'1.16'}elseif($JvmProtectionProbe){'1.15'}elseif($LibjavaIoProbe){'1.14'}elseif($JvmModuleProbe){'1.13'}elseif($JvmContextProbe){'1.12'}elseif($JvmOsProbe){'1.11'}elseif($JvmFoundationProbe){'1.10'}elseif($LwjglCoreProbe){'1.09'}else{'1.08'})
        $checks['mesa_opengl32_passed'] = $null -ne $capabilities -and $capabilities.probes.openGL32.status -eq 'passed' -and $capabilities.probes.openGL32.code -eq 0
        foreach($name in @('contextCreated','shader','texture','depth','framebuffer','blit')) { $checks["mesa_$name"] = $null -ne $capabilities -and $capabilities.probes.openGL32.$name -eq $true }
        $checks['mesa_image_saved'] = Test-Path -LiteralPath (Join-Path $dataDirectory 'mesa-probe.ppm')
        $checks['mesa_native_play_stays_locked'] = $null -ne $capabilities -and $capabilities.nativePlay -eq $false
        if($JvmEmbeddedPreflight) {
            $checks['mesa_correct_version']=$null -ne $capabilities -and $capabilities.appVersion -eq '1.19'
            $preflight=$capabilities.probes.jvmEmbeddedPreflight
            $checks['embedded_static_symbols_bound']=$preflight.builtinCode -eq 0 -and $preflight.symbolsChecked -eq 4
            $checks['embedded_mapping_contract']=$preflight.mappingCode -eq 0 -and $preflight.mapping[1].anonymousFlag -eq 4096 -and $preflight.mapping[1].verifiedBytes -eq 33554432 -and $preflight.mapping[1].resetVerifiedBytes -eq 33554432 -and $preflight.mapping[1].released -eq 1
            $checks['embedded_numeric_stub_rejected']=$preflight.numericCode -eq 34
            $checks['embedded_signal_context_stub_rejected']=$preflight.signalCode -eq 92 -and $preflight.signals.contextCode -eq 92 -and $preflight.signals.restoredCode -eq 0 -and $preflight.signals.handlerRetained -eq 0
            $checks['embedded_owned_jump_pair']=$preflight.jumpCode -eq 0 -and $preflight.jump.casesCompleted -eq 2 -and $preflight.jump.maskRestored -eq 1 -and $preflight.jump.canariesIntact -eq 1
            $checks['embedded_java_not_claimed']=$preflight.jniVmCreated -eq $false -and $preflight.javaExecuted -eq $false
            $report['embeddedPreflight']=$true
        }
        if($JvmZeroBootstrap) {
            if($NioMetadataProbe) {
                $nio=$capabilities.probes.nioNativeMetadata
                $checks['nio_native_probe_recorded']=$null -ne $nio -and $nio.completedCases -ge 0 -and $nio.completedCases -le 4 -and $nio.caseCodes.Count -eq 4
                $checks['nio_java_execution_not_claimed']=$null -ne $nio -and $nio.jniExecuted -eq $false -and $nio.javaNioMetadataVerified -eq $false -and $nio.jarClasspathVerified -eq $false
                $checks['nio_status_requires_all_cases']=$null -ne $nio -and (($nio.status -eq 'passed' -and $nio.code -eq 0 -and $nio.completedCases -eq 4 -and $nio.identityStableAndDistinct -eq $true) -or ($nio.status -eq 'failed' -and $nio.identityStableAndDistinct -eq $false))
            }
            $checks['mesa_correct_version']=$null -ne $capabilities -and $capabilities.appVersion -eq $(if($NioMetadataProbe){'1.29'}else{'1.28'})
            $zero=$capabilities.probes.jvmZeroBootstrap
            $buildEvidence=Get-Content -LiteralPath (Join-Path $normalBuild 'build-evidence.json') -Raw | ConvertFrom-Json
            $checks['zero_source_image_verified']=$null -ne $zero -and $zero.imageCode -eq 0 -and $zero.imageBytes -eq $buildEvidence.zeroBuild.runtimeImage.bytes -and $zero.imageSha256 -eq $buildEvidence.zeroBuild.runtimeImage.sha256
            $checks['zero_probe_jar_verified']=$null -ne $zero -and $zero.jarCode -eq 0 -and $zero.jarBytes -eq $buildEvidence.probeBytecode.archive.bytes -and $zero.jarSha256 -eq $buildEvidence.probeBytecode.archive.sha256
            $checks['zero_direct_class_verified']=$null -ne $zero -and $zero.classCode -eq 0 -and $zero.classBytes -eq $buildEvidence.probeBytecode.classFiles[0].bytes -and $zero.classSha256 -eq $buildEvidence.probeBytecode.classFiles[0].sha256 -and $zero.probeLoading -eq 'JNI_DefineClass'
            $checks['zero_native_bindings_registered']=$null -ne $zero -and $zero.builtinCode -eq 0
            $checks['zero_emulator_signal_gate_rejected']=$null -ne $zero -and $zero.attempted -eq $true -and $zero.createReturnCode -eq -1 -and $zero.runtimeStage -eq 5 -and $zero.signalCode -eq 92
            $checks['zero_no_false_java_claim']=$null -ne $zero -and $zero.jniVmCreated -eq $false -and $zero.javaExecuted -eq $false -and $zero.vmPresent -eq $false -and $zero.envPresent -eq $false -and $zero.callbackCalls -eq 0
            $checks['zero_no_false_gc_stress_claim']=$null -ne $zero -and $zero.gcAttempted -eq $false -and $zero.gcReturned -eq $false -and $zero.gcCollectionProven -eq $false -and $zero.gcReferenceDequeued -eq $false -and $zero.gcReferentCleared -eq $false -and $zero.gcStrongSentinelPreserved -eq $false -and $zero.stressAttempted -eq $false -and $zero.stressReturned -eq $false -and $zero.stressSynchronizationProven -eq $false -and $zero.stressCallbackCalls -eq 0 -and $zero.stressCallbackThreadMask -eq 0 -and $zero.stressCallbackErrors -eq 0
            $checks['zero_no_false_zip_claim']=$null -ne $zero -and $zero.zipAttempted -eq $false -and $zero.zipReturned -eq $false -and $zero.zipCompressionProven -eq $false -and $zero.zipResult -eq 0 -and $zero.javaJarClasspathVerified -eq $false -and $zero.javaNioMetadataVerified -eq $false
            $checks['zero_gate_breadcrumb_saved']=$logText.Contains('stage=Zero runtime gate 5') -and $logText.Contains('stage=Zero JNI_CreateJavaVM returned')
            $checks['zero_return_state_explicit']=$zero.createReturned -eq $true -and $zero.destroyAttempted -eq $false -and $zero.destroyReturned -eq $false -and $null -eq $zero.destroyCode -and $zero.vmPhase -eq 0
            $checks['zero_canonicalizer_not_run_in_emulator']=$zero.canonicalizerNativeCalls -eq 0 -and $zero.canonicalizerNativeReturned -eq $false -and $zero.canonicalizerNativeSucceeded -eq $false -and $zero.canonicalizerResolveCode -eq 78 -and $zero.canonicalizerAdapterCode -eq 78 -and $zero.canonicalizerNativeErrnoAvailable -eq $false -and $zero.canonicalizerNativeErrno -eq 78 -and $zero.canonicalizerBackendAddress -eq 0
            $history=$capabilities.runHistory
            $historyDirectory=Join-Path $dataDirectory "runs/$($capabilities.appVersion)-$($capabilities.runId)"
            $historySnapshot=Join-Path $historyDirectory 'capabilities.json'
            $historyLog=Join-Path $historyDirectory 'diagnostic.log'
            $checks['zero_retained_run_snapshot']=$history.code -eq 0 -and $history.directory -eq "/data/ps4java/runs/$($capabilities.appVersion)-$($capabilities.runId)" -and (Test-Path -LiteralPath $historySnapshot) -and (Get-FileHash -LiteralPath $historySnapshot).Hash -eq (Get-FileHash -LiteralPath $capabilityPath).Hash
            $checks['zero_retained_run_log']=(Test-Path -LiteralPath $historyLog) -and (Get-Content -LiteralPath $historyLog -Raw).Contains('stage=Zero JNI_CreateJavaVM returned') -and (Get-Content -LiteralPath $historyLog -Raw).Contains('stage=shell-exit-request')
            $zeroLog=Get-Content -LiteralPath $historyLog -Raw
            $checks['zero_native_semaphore_preflight']=$zeroLog.Contains('stage=Zero native semaphore preflight passed') -and !$zeroLog.Contains('stage=Zero native semaphore preflight failed')
            $checks['zero_native_semaphore_eight_cases']=@([regex]::Matches($zeroLog,'(?m)^stage=Zero native semaphore case [1-8] .+ passed\r?$')).Count -eq 8
            $report['zeroBootstrapScope']='Full source image and bytecode SHA verified; real JNI entry rejected emulator fake signal context before class startup. No VM/Java success claimed.'
        }
    }
    if($LwjglCoreProbe) {
        $checks['lwjgl_core_passed'] = $null -ne $capabilities -and $capabilities.probes.lwjglCore.status -eq 'passed' -and $capabilities.probes.lwjglCore.code -eq 0
        $checks['lwjgl_ten_cases_passed'] = $null -ne $capabilities -and $capabilities.probes.lwjglCore.completedCases -eq 10 -and $capabilities.probes.lwjglCore.pointerBytes -eq 8
        $checks['lwjgl_jni_and_callbacks_unverified'] = $null -ne $capabilities -and $capabilities.probes.lwjglCore.jniVmTested -eq $false -and $capabilities.probes.lwjglCore.callbacksTested -eq $false -and $capabilities.probes.lwjgl.status -eq 'unavailable'
    }
    if($JvmFoundationProbe) {
        $checks['jimage_reader_passed'] = $null -ne $capabilities -and $capabilities.probes.jimageReader.status -eq 'passed' -and $capabilities.probes.jimageReader.completedCases -eq 4 -and $capabilities.probes.jimageReader.bytesMatch -eq $true
        $checks['jimage_is_data_only'] = $null -ne $capabilities -and $capabilities.probes.jimageReader.javaExecuted -eq $false -and $capabilities.probes.jimageReader.fixtureOrbisRuntimeCompatible -eq $false
        # shadPS4's sysctlbyname returns stubbed outputs: record unavailable,
        # require unchanged canaries, and retain the production JVM gate.
        $checks['memory_query_no_emulator_estimates'] = $null -ne $capabilities -and $capabilities.probes.jvmMemoryQueries.status -eq 'unavailable' -and $capabilities.probes.jvmMemoryQueries.physicalBytes -eq 0 -and $capabilities.probes.jvmMemoryQueries.canariesIntact -eq $true
    }
    if($JvmOsProbe) {
        $checks['native_pool_queries_passed'] = $null -ne $capabilities -and $capabilities.probes.jvmNativePools.status -eq 'passed' -and $capabilities.probes.jvmNativePools.canariesIntact -eq $true -and $capabilities.probes.jvmNativePools.physicalRamMeasured -eq $false
        $checks['signal_stub_skipped_without_delivery'] = $null -ne $capabilities -and $capabilities.probes.jvmSelfSignal.status -eq 'unavailable' -and $capabilities.probes.jvmSelfSignal.delivered -eq 0 -and $capabilities.probes.jvmSelfSignal.handlerRetained -eq $false -and $capabilities.probes.jvmSelfSignal.canariesIntact -eq $true
    }
    if($JvmContextProbe) {
        $checks['context_stub_skipped_without_estimates'] = $null -ne $capabilities -and $capabilities.probes.jvmSignalContext.status -eq 'unavailable' -and $capabilities.probes.jvmSignalContext.contextBaseBytes -eq 64 -and $capabilities.probes.jvmSignalContext.pcExecutableMapping -eq $false -and $capabilities.probes.jvmSignalContext.mappingCanariesIntact -eq $true
    }
    if($JvmModuleProbe -and !$JvmProtectionProbe) {
        $checks['module_stub_skipped_without_estimates'] = $null -ne $capabilities -and $capabilities.probes.jvmModuleAddress.status -eq 'unavailable' -and $capabilities.probes.jvmModuleAddress.moduleCount -eq 0 -and $capabilities.probes.jvmModuleAddress.pcExecutable -eq $false -and $capabilities.probes.jvmModuleAddress.controlExecutable -eq $false -and $capabilities.probes.jvmModuleAddress.canariesIntact -eq $true
    }
    if(!$Production) {
        foreach ($name in @('networkLoopback','executableMapping')) {
            $checks["${name}_explicitly_unavailable"] = $null -ne $capabilities -and $capabilities.probes.$name.status -eq 'unavailable'
        }
        $checks['emulator_evidence_label'] = $null -ne $capabilities -and $capabilities.evidence -eq 'emulator-only'
    }
    if($LibjavaIoProbe) {
        $checks['libjava_file_io_passed'] = $null -ne $capabilities -and $capabilities.probes.libjavaFileIo.status -eq 'passed' -and $capabilities.probes.libjavaFileIo.completedCases -eq 7 -and $capabilities.probes.libjavaFileIo.bytesMatch -eq $true -and $capabilities.probes.libjavaFileIo.cleanupCode -eq 0 -and $capabilities.probes.libjavaFileIo.jniExecuted -eq $false
        $checks['address_audit_no_false_pc_success'] = $null -ne $capabilities -and $capabilities.probes.jvmAddressAudit.ranges[0].containsAddress -eq $false -and $capabilities.probes.jvmAddressAudit.javaExecuted -eq $false
    }
    if($JvmProtectionProbe) {
        $checks['module_stub_skipped_without_estimates'] = $null -ne $capabilities -and $capabilities.probes.jvmModuleAddress.status -eq 'failed' -and $capabilities.probes.jvmModuleAddress.pcExecutable -eq $false -and $capabilities.probes.jvmModuleAddress.savedPc -eq 0 -and $capabilities.probes.jvmModuleAddress.canariesIntact -eq $true -and $capabilities.probes.jvmModuleValidation.reason -eq 'address_membership'
        $checks['protection_no_false_pc_success'] = $null -ne $capabilities -and $capabilities.probes.jvmExecutableAddresses.pcExecutable -eq $false -and $capabilities.probes.jvmExecutableAddresses.javaExecuted -eq $false
        $checks['module_failure_reason_recorded'] = $null -ne $capabilities -and $capabilities.probes.jvmModuleValidation.reason -ne 'none' -and $capabilities.probes.jvmModuleValidation.javaExecuted -eq $false
    }
    if($JvmBootstrapProbe) {
        $bootstrap = $capabilities.probes.jvmBootstrap
        $checks['jni_entry_returned_blocked'] = $null -ne $bootstrap -and $bootstrap.status -eq 'blocked' -and $bootstrap.code -eq 0 -and $bootstrap.attempted -eq $true -and $bootstrap.createReturnCode -eq -1 -and $bootstrap.vmPresent -eq $false -and $bootstrap.envPresent -eq $false -and $bootstrap.jniVmCreated -eq $false
        $checks['jni_startup_phase_memory_unavailable'] = $null -ne $bootstrap -and $bootstrap.startupPhase -eq 2 -and $bootstrap.memoryCode -eq 34 -and $bootstrap.javaExecuted -eq $false
        $checks['jni_entry_stages_logged'] = $logText.Contains('stage=JNI_CreateJavaVM begin - production gate retained') -and $logText.Contains('JNI_CreateJavaVM returned: -1')
        $report['jniBootstrapScope'] = 'Actual JNI_CreateJavaVM returned JNI_ERR through production memory gate; no Java VM created or bytecode executed.'
    }
    if($FileMetadataProbe) {
        $metadata = $capabilities.probes.libjavaFileMetadata
        $checks['file_metadata_path_read_passed'] = $null -ne $metadata -and $metadata.caseCodes[0] -eq 0 -and $metadata.lengthBytes -eq 31 -and $metadata.fileMode -gt 0 -and $metadata.cleanupCode -eq 0
        # Pinned shadPS4 resolves sceKernelUtimes to CommonStub, returning zero
        # without changing the file. The real read-back must reject that result.
        $stubLog = Get-Content -LiteralPath (Join-Path $run 'stdout.log') -Raw
        $checks['file_metadata_timestamp_stub_rejected'] = $null -ne $metadata -and $metadata.status -eq 'failed' -and $metadata.code -eq 92 -and $metadata.completedCases -eq 1 -and $metadata.caseCodes[1] -eq 92 -and $stubLog.Contains('Stub: sceKernelUtimes')
        $checks['file_metadata_remaining_cases_not_faked'] = $null -ne $metadata -and $metadata.caseCodes[2] -eq 78 -and $metadata.caseCodes[3] -eq 78 -and $metadata.caseCodes[4] -eq 78 -and $metadata.caseCodes[5] -eq 78 -and $metadata.jniExecuted -eq $false
        $report['fileMetadataEmulatorLimitation'] = 'Path/descriptor metadata agrees; native timestamp setter is a shadPS4 0.19.0 CommonStub. Read-back rejects its false success; remaining four cases unexecuted.'
    }
    if($JvmIdentityProbe) {
        $bridge = $capabilities.probes.jvmProductionModuleBridge
        $checks['production_module_bridge_code'] = $null -ne $bridge -and $bridge.cases[0].code -eq 0 -and $bridge.cases[0].module -eq 0 -and $bridge.cases[0].base -gt 0
        # Pinned shadPS4 module.cpp assigns ELF p_flags to segment.prot (6 for
        # writable data), unlike hardware's native memory permission bits (3).
        # Keep production validation strict and prove rejection of this mismatch.
        $dataSegment = @($capabilities.probes.jvmAddressAudit.modules[0].segments | Where-Object { $_.start -le $bridge.cases[1].address -and $bridge.cases[1].address -lt ($_.start + $_.size) })
        $checks['production_module_bridge_expected_data_rejection'] = $null -ne $bridge -and $bridge.status -eq 'failed' -and $bridge.code -eq 92 -and $bridge.requestedCases -eq 2 -and $bridge.completedCases -eq 1 -and $bridge.cases[1].code -eq 92 -and $bridge.cases[1].module -eq -1 -and $bridge.cases[1].base -eq 0 -and $dataSegment.Count -eq 1 -and $dataSegment[0].protection -eq 6
        $report['moduleBridgeEmulatorLimitation'] = 'Code identity passed; data identity rejected EPROTO because shadPS4 0.19.0 returns ELF permission bits in module metadata. Hardware checks remain separate.'
        $checks['production_module_bridge_no_fake_saved_pc'] = $null -ne $bridge -and $bridge.javaExecuted -eq $false -and $bridge.cases[2].address -eq 0 -and $bridge.cases[2].module -eq -1 -and $bridge.cases[2].code -ne 0
    }
    if(!$Production -and $Usb -eq 'marked') {
        $usbCapabilities = Join-Path $usbDirectory 'ps4java/capabilities.json'
        $usbAppLog = Join-Path $usbDirectory 'ps4java/diagnostic.log'
        $checks['usb_export_reported_success'] = $logText.Contains('USB export: 0')
        $checks['expected_mount_selected'] = $logText.Contains("$consoleMount READY: 0")
        $checks['usb_log_present'] = Test-Path -LiteralPath $usbAppLog
        $checks['usb_capabilities_match'] = (Test-Path -LiteralPath $usbCapabilities) -and (Test-Path -LiteralPath $capabilityPath) -and ((Get-FileHash -LiteralPath $usbCapabilities).Hash -eq (Get-FileHash -LiteralPath $capabilityPath).Hash)
    } elseif(!$Production) {
        $checks['usb_export_reported_failure'] = $logText.Contains('USB export: -1')
    }
}
if($Usb -ne 'marked') {
    $checks['unmarked_or_absent_usb_untouched'] = @(Get-ChildItem -LiteralPath $usbDirectory -Recurse -File).Count -eq 0
}
if(!$Production -and $Probe -eq 'boot' -and $Usb -eq 'marked') {
    $checks['expected_mount_selected'] = $logText.Contains("$consoleMount READY = 0")
    $checks['usb_boot_log_present'] = Test-Path -LiteralPath (Join-Path $usbDirectory 'ps4java/boot-probe.log')
}
if(!$Production) {
    $checks['shell_exit_requested'] = $logText.Contains('SHELL EXIT REQUESTED') -or $logText.Contains('stage=shell-exit-request')
    $checks['emulator_closed_successfully'] = $naturalExit -and $process.ExitCode -eq 0
    $report['excludedProbes'] = if($Probe -eq 'diagnostic') {@('networkLoopback: getsockname stub aborts in shadPS4','executableMapping: shadPS4 Windows RX protection abort')} else {@()}
}
$report['checks'] = $checks
$report['status'] = if(@($checks.Values | Where-Object {$_ -ne $true}).Count -eq 0) {'passed'} else {'failed'}
$report | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $run 'run-report.json') -Encoding utf8NoBOM
$report | ConvertTo-Json -Depth 5
Write-Output "Diagnostic data: $(Join-Path $user 'data/ps4java')"
if($report.status -ne 'passed') { throw "Emulator checks failed; inspect $run" }

