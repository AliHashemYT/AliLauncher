"""Summarize genuine new evidence and verify the stable launcher stayed intact."""
from common import *
verify_sources()
oldPath=ROOT/'artifacts/alilauncher-build-2.31.json';old=json.loads(oldPath.read_text(encoding='utf8'))
for row in old['sourceTree']:assert bind(row['path'])==row,'Stable launcher source changed'
for key in ['activeJvmArchive','observerJar']:assert bind(old[key]['path'])==old[key]
assert bind(old['objects']['session']['path'])==old['objects']['session']
gpu=json.loads((ROOT/'artifacts/minecraft263-console-v1.json').read_text(encoding='utf8'))
assert gpu['nativeDrawAndReadbackVerified'] and not gpu['java25Executed'] and not gpu['videoOutPresented']
asm=json.loads((ROOT/'artifacts/java25-orbis-assembly-v1.json').read_text(encoding='utf8'))
assert asm['combined'] and all(x['exitCode']==0 for x in asm['commands'])
image=json.loads((ROOT/'artifacts/java25-source-image-v12.json').read_text(encoding='utf8'))
assert image['status']=='built_candidate' and not image['hostClassesCopied'] and bind(image['runtimeImage']['path'])==image['runtimeImage']
bootstrap=json.loads((ROOT/'artifacts/java25-bootstrap-link-v5.json').read_text(encoding='utf8'))
assert bootstrap['status']=='strict_linked' and bootstrap['java17VmObjectsReused']==0
success=json.loads((ROOT/'artifacts/java25-console-success-0.06.json').read_text(encoding='utf8'))
assert success['status']=='physical_PS4_Java25_JNI_interpreter_C1_selected_tests_passed'
assert len(success['runs'])==2 and {x['mode'] for x in success['runs']}=={'interpreter','c1'}
for x in success['consoleLogs']:assert bind(x['local']['path'])==x['local']
sdl=json.loads((ROOT/'artifacts/sdl3-orbis-present-build-v5.json').read_text(encoding='utf8'))
assert sdl['status']=='strict_linked_not_run' and sdl['selectedSdlArchiveWholeLinked'] and bind(sdl['executable']['path'])==sdl['executable']
delivery=json.loads((ROOT/'artifacts/sdl3-orbis-present-delivery-v5.json').read_text(encoding='utf8'))
assert delivery['status']=='uploaded_full_SHA256_readback_verified_not_installed' and not delivery['currentLauncherReplaced']
assert bind(delivery['package']['path'])==delivery['package']
result009=json.loads((ROOT/'artifacts/sdl3-console-result-0.09.json').read_text(encoding='utf8'))
assert len(result009['runs'])==2 and not result009['physicalPresentationPassed']
for row in result009['runs']:
    for x in row['logs']:assert bind(x['local']['path'])==x['local']
environment=json.loads((ROOT/'artifacts/sdl3-environment-reference-v2.json').read_text(encoding='utf8'))
assert environment['status']=='PC_actual_SDL_environment_hash_TLS_lock_snapshot_and_adapter_passed' and not environment['snapshotFaked']
assert environment['nativeMutexAbiAdapterTested'] and environment['kernelResponsesInjected']
result010=json.loads((ROOT/'artifacts/sdl3-console-result-0.10.json').read_text(encoding='utf8'));assert len(result010['runs'])==4
for row in result010['runs']:
    for x in row['logs']:assert bind(x['local']['path'])==x['local']
sdlSuccess=json.loads((ROOT/'artifacts/sdl3-console-success-0.11.json').read_text(encoding='utf8'))
assert sdlSuccess['status']=='physical_PS4_SDL3_direct_Vulkan_selected_presentation_passed'
assert sdlSuccess['summary']['presented']==sdlSuccess['summary']['video']['acknowledged']==718
for row in sdlSuccess['consoleLogs']:assert row['stable'] and bind(row['local']['path'])==row['local']
integration=json.loads((ROOT/'artifacts/java25-lwjgl343-build-v1.json').read_text(encoding='utf8'))
assert not integration['consoleExecuted'] and bind(integration['executable']['path'])==integration['executable']
delivery12=json.loads((ROOT/'artifacts/java25-lwjgl343-delivery-v1.json').read_text(encoding='utf8'))
assert delivery12['status']=='uploaded_full_SHA256_readback_verified_not_installed' and delivery12['buildId']==integration['buildId']
assert bind(delivery12['package']['path'])==delivery12['package']
combinedSuccess=json.loads((ROOT/'artifacts/java25-lwjgl343-console-success-0.12.json').read_text(encoding='utf8'))
assert combinedSuccess['status']=='physical_PS4_Java25_C1_LWJGL343_SDL3_Vulkan_selected_integration_passed'
assert combinedSuccess['recordedJava']['compiledStatus']==31 and combinedSuccess['recordedJava']['lwjglPhase']==307
assert combinedSuccess['recordedSdl']['presented']==combinedSuccess['recordedSdl']['video']['acknowledged']==717
for row in combinedSuccess['consoleLogs']:assert row['stable'] and bind(row['local']['path'])==row['local']
report('minecraft263-milestone-v12.json',dict(schema=1,status='physical_Java25_C1_LWJGL343_SDL_Vulkan_selected_integration_pass_not_Minecraft263_playable',
    latestStableVerified='26.3',target=bind(ROOT/'artifacts/minecraft263-target-v1.json'),sourceLock=bind(HERE/'source.lock.json'),
    stableLauncher=bind(oldPath),stableLauncherSourceTreeUnchanged=True,stableJava17ArchiveUnchanged=True,
    stableBridgeAndPreflightUnchanged=True,stableLauncherLaunchPhysicalEvidence=bind(ROOT/'artifacts/alilauncher-physical-2.31.json'),
    java25Core=bind(ROOT/'artifacts/java25-orbis-core-v3.json'),java25Assembly=bind(ROOT/'artifacts/java25-orbis-assembly-v1.json'),
    java25PcReference=bind(ROOT/'artifacts/java25-reference-v1.json'),sdlAdapters=bind(ROOT/'artifacts/sdl3-orbis-slice-v3.json'),
    java25SourceImage=bind(ROOT/'artifacts/java25-source-image-v12.json'),java25Libjava=bind(ROOT/'artifacts/java25-libjava-v2.json'),
    java25NativeBootstrap=bind(ROOT/'artifacts/java25-bootstrap-link-v5.json'),java25BootstrapSupport=bind(ROOT/'artifacts/java25-bootstrap-support-v4.json'),
    java25ConsoleBuild=bind(ROOT/'artifacts/java25-console-smoke-build-v5.json'),java25ConsolePackage=bind(ROOT/'artifacts/java25-console-smoke-package-v5.json'),
    java25ConsoleDelivery=bind(ROOT/'artifacts/java25-console-smoke-delivery-v5.json'),java25PortCheck002Failure=bind(ROOT/'artifacts/java25-console-failure-0.02.json'),
    java25PortCheck003Failure=bind(ROOT/'artifacts/java25-console-failure-0.03.json'),
    java25PortCheck004Failure=bind(ROOT/'artifacts/java25-console-failure-0.04.json'),
    nio25PcReference=bind(ROOT/'artifacts/java25-nio-reference-v1.json'),
    javaConsoleCapturePcReference=bind(ROOT/'artifacts/java25-console-output-reference-v1.json'),
    java25PortCheck005Result=bind(ROOT/'artifacts/java25-console-result-0.05.json'),
    nio25FsPcReference=bind(ROOT/'artifacts/java25-fs-reference-v1.json'),
    faultObserverPcReference=bind(ROOT/'artifacts/java25-fault-reference-v1.json'),
    realProbeInterface=bind(ROOT/'artifacts/java25-probe-interface-v3.json'),
    canonicalizerPcReference=bind(ROOT/'artifacts/java25-realpath-reference-v1.json'),
    directVulkanPhysicalEvidence=bind(ROOT/'artifacts/minecraft263-console-v1.json'),
    java25PhysicalTestedSubset=bind(ROOT/'artifacts/java25-console-success-0.06.json'),
    sdlLibrary=bind(ROOT/'artifacts/sdl3-orbis-library-v5.json'),sdlNativeBuild=bind(ROOT/'artifacts/sdl3-orbis-present-build-v5.json'),
    sdlPackage=bind(ROOT/'artifacts/sdl3-orbis-present-package-v5.json'),sdlDelivery=bind(ROOT/'artifacts/sdl3-orbis-present-delivery-v5.json'),
    sdlEvidenceValidatorPc=bind(ROOT/'artifacts/sdl3-console-validator-reference-v5.json'),
    sdlVideoObserverPc=bind(ROOT/'artifacts/sdl3-video-observer-reference-v1.json'),
    sdl007PhysicalFailure=bind(ROOT/'artifacts/sdl3-console-failure-0.07.json'),
    sdlBoundedFrameObserverPc=bind(ROOT/'artifacts/sdl3-stack-reference-v1.json'),
    sdl008PhysicalFailure=bind(ROOT/'artifacts/sdl3-console-failure-0.08.json'),
    sdlRwlockPc=bind(ROOT/'artifacts/sdl3-rwlock-reference-v2.json'),
    sdlRwlockFinalLink=bind(ROOT/'artifacts/sdl3-rwlock-link-v3.json'),
    sdl009PhysicalResult=bind(ROOT/'artifacts/sdl3-console-result-0.09.json'),
    sdlEnvironmentPc=bind(ROOT/'artifacts/sdl3-environment-reference-v2.json'),
    sdl010PhysicalResult=bind(ROOT/'artifacts/sdl3-console-result-0.10.json'),
    nativeAttributeWidthPhysicalReference=bind(ROOT/'artifacts/openjdk-native-sync-probe.json'),
    sdl011PhysicalSuccess=bind(ROOT/'artifacts/sdl3-console-success-0.11.json'),
    lwjgl343Source=bind(ROOT/'artifacts/lwjgl343-source-v1.json'),lwjgl343Native=bind(ROOT/'artifacts/lwjgl343-orbis-native-v1.json'),
    libffi38Native=bind(ROOT/'artifacts/libffi38-orbis-build-v1.json'),lwjgl343JavaPort=bind(ROOT/'artifacts/lwjgl343-java-port-v1.json'),
    lwjgl343PcJniReference=bind(ROOT/'artifacts/lwjgl343-java-reference-v1.json'),lwjgl343BuiltinPcReference=bind(ROOT/'artifacts/lwjgl343-builtin-reference-v1.json'),
    java25LwjglCandidate=bind(ROOT/'artifacts/java25-lwjgl343-build-v1.json'),java25LwjglPackage=bind(ROOT/'artifacts/java25-lwjgl343-package-v1.json'),
    java25LwjglDelivery=bind(ROOT/'artifacts/java25-lwjgl343-delivery-v1.json'),java25LwjglEvidenceParserPc=bind(ROOT/'artifacts/java25-lwjgl343-validator-reference-v1.json'),
    java25LwjglPhysicalSuccess=bind(ROOT/'artifacts/java25-lwjgl343-console-success-0.12.json'),
    consolePackage=bind(ROOT/'artifacts/minecraft263-portcheck-package-v1.json'),delivery=bind(ROOT/'artifacts/minecraft263-portcheck-delivery-v1.json'),
    java25RuntimeOnPs4=True,java25InterpreterAndC1TestedSubset=True,completeJava25Compatibility=False,
    selectedNativeSdlPresentationOnPs4=True,combinedJava25LwjglSdlOnPs4=True,fullSdlOnPs4=False,minecraft263TitleOnPs4=False,minecraft263GameplayOnPs4=False,
    proprietaryMinecraftContentDownloaded=False,existingWorldsModified=False,authenticationStorageRead=False,
    nextGates=['complete extra Java25 modules, net/NIO/crypto native ports and runtime data resources',
        'validate SDL input/resize/cursor and remaining LWJGL343 module native bindings',
        'implement Java Vulkan draw path and ShaderC/SPIRV-Cross/VMA','authenticated official 26.3 install and real title/world tests']))
