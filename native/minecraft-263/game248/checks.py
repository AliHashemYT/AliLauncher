"""AliLauncher by AliHashemYT. Runtime preservation and captured startup evidence."""
import argparse,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--source-only',action='store_true');args=parser.parse_args()
    out=output('minecraft263-game248-checks');commands=[]
    def checked(c,label):
        r=run(c,out,label,240);commands.append(r);assert not r['exitCode'],r['log']['path'];return Path(r['log']['path']).read_text(encoding='utf8')
    for old in [True,False]:
        exe=out/('reproduce235.exe' if old else 'transaction236.exe')
        c=[LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',HERE/'game236','-I',ROOT/'native/launcher-v231/core']
        if old:c+=['-DALI263_REPRODUCE_235']
        checked(c+[HERE/'game236/transaction_reference.cpp','-o',exe],'compile-'+exe.stem)
        text=checked([exe,out/('fixtures235' if old else 'fixtures236')],'execute-'+exe.stem)
        assert ('REPRODUCED235_NATIVE_LSTAT_GATE checks=11' if old else 'TRANSACTION236_REFERENCE_PASSED checks=113 rawLstatCalls=0') in text
    # The production account classes and input policy have not changed. Run
    # their existing real host references, rather than replacing them with mocks.
    classes=out/'classes'
    checked([JDK/'javac.exe','--release','25','-encoding','UTF-8','-d',classes,HERE/'game/java/LauncherAccount.java',HERE/'game/GameAccountReference.java',ROOT/'native/launcher-v231/auth/AuthLogGuard.java',ROOT/'native/launcher-v231/services/Json.java'],'compile-account-reference')
    fixture=out/'account-fixture.dll'
    checked([LLVM/'clang.exe','-std=gnu11','-shared','-static','-I',JDK.parent/'include','-I',JDK.parent/'include/win32',HERE/'game/account_fixture.c','-o',fixture],'compile-host-JNI-fixture')
    assert 'GAME_ACCOUNT_REFERENCE_PASSED' in checked([JDK/'java.exe','--enable-native-access=ALL-UNNAMED','-cp',classes,'org.ps4java.auth.GameAccountReference',fixture],'execute-account-capability-and-redaction')
    exe=out/'input-reference.exe'
    checked([LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',HERE/'game',HERE/'game/input_reference.cpp','-o',exe],'compile-controller-policy-reference')
    assert 'VANILLA_INPUT_REFERENCE_PASSED' in checked([exe],'execute-controller-policy-reference')
    result=dict(schema=1,status='PC_source_checks_passed_not_PS4_acceptance',outputDirectory=str(out),commands=commands,reproduced235Error22=True,transactionChecks=113,typedSymlinkAndUnknownEntryRejection=True,realNoFollowHelperExecuted=True,rawLstatNotAliasedToStat=True,physicalPS4Tested=False,titleScreenVerified=False)
    if not args.source_only:
        oldFront=json.loads((ROOT/'artifacts/alilauncher-dev235-build-v1.json').read_text(encoding='utf8'))
        oldGame=json.loads((ROOT/'artifacts/minecraft263-game-build-v1.json').read_text(encoding='utf8'))
        front=json.loads((ROOT/'artifacts/alilauncher-dev248-build-v1.json').read_text(encoding='utf8'))
        game=json.loads((ROOT/'artifacts/minecraft263-game-build-v248.json').read_text(encoding='utf8'))
        for b in [front,game]:
            for row in [b['executable'],*b['sources']]:assert bind(row['path'])==row
        assert front['preflightInputs']==oldFront['preflightInputs'] and len(front['preflightInputs'])==15
        assert front['observerJar']==oldFront['observerJar']
        assert game['image']==oldGame['image']
        bootstrap=json.loads((ROOT/'artifacts/minecraft263-bootstrap-v239.json').read_text(encoding='utf8'))
        vma=json.loads((ROOT/'artifacts/minecraft263-vma-components-v241.json').read_text(encoding='utf8'))
        provider=game['vmaProvider']
        expectedPreflight=[dict(r,target=provider['target'],file=vma['jar']) if r['target']==provider['originalTarget'] else r for r in bootstrap['preflight']]
        expectedPackaged=[*bootstrap['packaged'],dict(target=provider['target'].removeprefix('/app0/'),file=vma['jar'])]
        expectedClasspath=[provider['target'] if p==provider['originalTarget'] else p for p in bootstrap['classpath']]
        observation=json.loads((ROOT/'artifacts/minecraft263-observer-components-v247.json').read_text(encoding='utf8'))
        expectedPreflight=[dict(r,file=observation['jar']) if r['target']=='/app0/game263/boot.jar' else r for r in expectedPreflight]
        expectedPackaged=[dict(r,file=observation['jar']) if r['target']=='game263/boot.jar' else r for r in expectedPackaged]
        assert game['preflight']==expectedPreflight and game['packaged']==expectedPackaged and game['classpath']==expectedClasspath

        oldObjects={Path(r['path']).name:r for r in oldGame['objects']}
        changed={Path(r['path']).name for r in game['objects'] if r!=oldObjects[Path(r['path']).name]}
        assert changed=={'game-main.o','transaction.o','handoff.o','orbis_zero_builtin_java.o','builtin-table.o'}
        assert {k for k in front['objects'] if front['objects'][k]!=oldFront['objects'][k]}=={'launcher_platform','launcher_auth_handoff'}
        transaction=next(r for r in game['objects'] if Path(r['path']).name=='transaction.o')
        symbols=checked([LLVM/'llvm-nm.exe','--undefined-only',transaction['path']],'verify-native-transaction-imports')
        assert 'lstat' not in symbols and all(s in symbols for s in ['opendir','readdir','closedir','stat'])
        main=Path(next(r['path'] for r in game['sources'] if Path(r['path']).name=='game_main.cpp')).read_text(encoding='utf8')
        assert 'experimental-instance-validation-phase' in main and 'if(!release){int c=orbiscraft_handoff_exec()' not in main
        assert 'while(!__atomic_load_n(&completed' in main and 'for(unsigned i=0;i<1800' not in main
        platform=Path(next(r['path'] for r in front['sources'] if Path(r['path']).name=='launcher_platform.cpp')).read_text(encoding='utf8')
        assert platform.index('if(orbiscraft_frontend_only())')<platform.index('if(lc_init(&store,ROOT))')
        verifier=json.loads((ROOT/'artifacts/minecraft263-verifier-v237.json').read_text(encoding='utf8'))
        host=json.loads((ROOT/'artifacts/minecraft263-verifier-host-v237.json').read_text(encoding='utf8'))
        assert host['genuineNativeVerifierCalls']==20 and host['invalidLegacyClassRejected'] and not host['verificationDisabled']
        for row in [verifier['archive'],*verifier['objects'],*verifier['sources']]:assert bind(row['path'])==row
        assert bootstrap['archive']['path'] in game['linkCommand'] and bootstrap['glArchive']['path'] in game['linkCommand']
        exports=checked([LLVM/'llvm-nm.exe','--defined-only','--extern-only',game['executable']['path']],'verify-genuine-inference-verifier-linked')
        assert ' VerifyClassForMajorVersion' in exports and ' ali237_verify' in exports
        assert all(s not in main for s in ['-Xverify:none','-noverify','BytecodeVerificationRemote=false','-XX:-BytecodeVerification'])
        extra=json.loads((ROOT/'artifacts/minecraft263-host-checks-v238.json').read_text(encoding='utf8'))
        assert extra['totalFilesystemChecks']==425 and extra['missingGlContextRejected'] and extra['unknownGlSymbolReturnedZero']
        for row in [bootstrap['archive'],bootstrap['glArchive'],*bootstrap['sources'],*bootstrap['mesaArchives']]:assert bind(row['path'])==row
        assert all(symbol in exports for symbol in ['JNI_OnLoad_lwjgl_opengl','Java_sun_nio_fs_UnixNativeDispatcher_mkdir0','Java_sun_nio_fs_UnixNativeDispatcher_rename0','Java_sun_nio_fs_UnixNativeDispatcher_lstat0','eglGetProcAddress'])
        newHost=json.loads((ROOT/'artifacts/minecraft263-host-checks-v239.json').read_text(encoding='utf8'))
        assert newHost['actualJava25JniByteArrays'] and newHost['sourceBuiltBsdZipfs'] and newHost['archiveHashesUnchanged'] and newHost['shaderFilesRead']>0
        assert 'Java_sun_nio_fs_UnixNativeDispatcher_realpath0' in exports
        baseline=json.loads((ROOT/'artifacts/minecraft263-game-build-v238.json').read_text(encoding='utf8'))
        assert game['preflight']==expectedPreflight and game['packaged']==expectedPackaged and game['classpath']==expectedClasspath
        current=json.loads((ROOT/'artifacts/minecraft263-host-checks-v240.json').read_text(encoding='utf8'))
        assert current['actualClientPrivateLayerMethodExecuted'] and current['originalLayerFailureReproduced'] and current['patchedTruthfulEmptyList'] and current['unsupportedRequestedLayerStillRejected']
        assert current['normalNativeZeroExitPreserved'] and current['normalPresentedQuitDoesNotShowStartupFailure']
        assert game['preflight']==expectedPreflight
        loader=game['loaderProvider']
        for row in [loader['source'],loader['header'],loader['originalSource'],loader['originalHeader'],loader['object']]:assert bind(row['path'])==row
        assert loader['object']['path'] in game['linkCommand'] and loader['baselineObject']['path'] not in game['linkCommand']
        assert ' ali240_vulkan_marker' in exports and ' ali240_presentation_counts' in exports
        assert 'presentation-acknowledged-at-exit' in main and 'outcome.code=result' in main
        assert 'ali240_read_notice' in platform and 'ali240_notice_text' in platform
        vmaHost=json.loads((ROOT/'artifacts/minecraft263-host-checks-v241.json').read_text(encoding='utf8'))
        assert vmaHost['actualClientAllocatorMethodExecuted'] and vmaHost['actualHostVulkanDevice'] and not vmaHost['gpuOrIcdSimulated'] and vmaHost['buffersAllocatedMappedFreed']==3
        assert vmaHost['all28TargetNativeJavaFunctionOffsetsMatched'] and not vmaHost['nativeAssertionsDisabled']
        for row in [vma['jar'],vma['patchedSource'],vma['nativeHeader']]:assert bind(row['path'])==row
        native=json.loads((ROOT/'artifacts/minecraft263-native-modules-v1.json').read_text(encoding='utf8'))
        originalVma=next(r['archive'] for r in native['modules'] if r['module']=='vma');assert bind(originalVma['path'])==originalVma and originalVma['path'] in game['linkCommand']
        identity=Path(game['outputDirectory'])/'java25_identity.h';body=identity.read_text(encoding='utf8')
        assert vma['jar']['sha256'] in body and provider['target'] in body and provider['target'] in main and provider['originalTarget'] not in main
        assert len(game['preflight'])==61
        from verify_hooks import verify
        hooks=verify(game['executable']['path'])
        observerHost=json.loads((ROOT/'artifacts/minecraft263-host-checks-v242.json').read_text(encoding='utf8'))
        assert observerHost['actualJvmThreadDumpExecuted'] and observerHost['nativeArgsReturnsAndOutputUnchanged'] and not observerHost['gameDeadlineAdded']
        for row in [observation['jar'],observation['source'],observation['boundarySource'],game['startupObserver']['hookObject']]:assert bind(row['path'])==row
        assert len(game['preflight'])==61
        assert 'startup-observer-start-result' in main and 'startup-observer-stop-result' in main
        from contract import verify
        early=verify(Path(game['outputDirectory'])/'java25_identity.h',game)
        extraHost=json.loads((ROOT/'artifacts/minecraft263-host-checks-v244.json').read_text())
        assert extraHost['capturedSinkSurvivesSystemOutReplacement'] and extraHost['newTypedWrappers']==14 and not extraHost['gameDeadlineAdded']
        prior243=json.loads((ROOT/'artifacts/minecraft263-game-build-v244.json').read_text())
        expected243Inputs=[dict(r,file=observation['jar']) if r['target']=='/app0/game263/boot.jar' else r for r in prior243['preflight']]
        expected243Packaged=[dict(r,file=observation['jar']) if r['target']=='game263/boot.jar' else r for r in prior243['packaged']]
        assert game['preflight']==expected243Inputs and game['packaged']==expected243Packaged and game['classpath']==prior243['classpath']
        assert 'StartupObserver244' in main and 'NetworkStartup247' in main and 'StartupObserver242' not in main
        assert 'calls[24][2]' in main and 'stage>23' in main and 'wsi-create-swapchain-enter' in main
        assert re.search(r'"-Djava.class.path=([^"\n]+)"',main)[1].split(':')==game['classpath']
        assert hooks['all23NativeFunctionTablesReferenceWrappers'] and len(hooks['relativeReferenceCounts'])==23
        assert game['startupObserver']['jar']['sha256'].encode() in Path(game['executable']['path']).read_bytes()
        net=json.loads((ROOT/'artifacts/minecraft263-network-components-v246.json').read_text())
        realHost=json.loads((ROOT/'artifacts/minecraft263-host-checks-v245.json').read_text())
        assert realHost['scheduledLinkageErrorReadinessHangReproduced'] and realHost['realPublicDiscoveryHttps'] and realHost['defaultCertificateValidation']
        assert net['allUpstreamBodiesMatchedPinnedArchive'] and not net['java17VmObjectsReused'] and not net['tlsValidationDisabled']
        for row in [net['archive'],game['networkProvider']['archive'],game['networkProvider']['dnsObject'],*[u['source'] for u in net['units']],*[u['object'] for u in net['units']]]:assert bind(row['path'])==row
        oldNames=set(re.findall(r'__asm__\("([^"]+)"\)',Path(next(r['path'] for r in prior243['sources'] if Path(r['path']).name=='builtin-table.cpp')).read_text()))
        table=Path(next(r['path'] for r in game['sources'] if Path(r['path']).name=='builtin-table.cpp')).read_text();newNames=set(re.findall(r'__asm__\("([^"]+)"\)',table))
        assert oldNames<=newNames and set(net['symbols'])<=newNames
        assert 'Java_java_net_InetAddress_init' not in oldNames and 'Java_sun_nio_ch_Net_socket0' not in oldNames
        for name in net['symbols']:assert ' '+name in exports
        assert 'native-network-acquire' in main and 'application-dns-configure' in main and 'public-discovery-failed' in main and 'ps4java_net_release' in main
        assert '-Djava.net.preferIPv4Stack=true' in main and 'stage>23' in main and 'VM option capacity' in main
        assert game['networkProvider']['baselineChannels']['path'] not in game['linkCommand'] and game['networkProvider']['archive']['path'] in game['linkCommand']
        assert '-lSceNet' in game['linkCommand'] and '--wrap=sceNetGetDnsInfo' in game['linkCommand']
        production=json.loads((ROOT/'artifacts/minecraft263-host-checks-v246.json').read_text(encoding='utf8'))
        assert production['physical245Code22Reproduced'] and production['corrected2685EntryRegistryAccepted'] and not production['productionValidatorModified']
        registry=next(r for r in game['sources'] if Path(r['path']).name=='orbis_zero_builtin_java.cpp')
        assert registry==production['productionRegistrySource'] and bind(registry['path'])==registry
        previous=json.loads((ROOT/'artifacts/minecraft263-game-build-v245.json').read_text(encoding='utf8'))
        assert game['preflight']==[dict(r,file=observation['jar']) if r['target']=='/app0/game263/boot.jar' else r for r in previous['preflight']] and game['packaged']==[dict(r,file=observation['jar']) if r['target']=='game263/boot.jar' else r for r in previous['packaged']] and game['classpath']==previous['classpath']
        assert all(game['networkProvider'][k]==previous['networkProvider'][k] for k in ['dnsObject','baselineChannels'])
        assert game['networkProvider']['baseline245Channels']==previous['networkProvider']['archive']
        assert previous['networkProvider']['archive']['path'] not in game['linkCommand']
        assert len(newNames)==2685 and 'JNI_OnLoad_dynamic_net' not in newNames and 'JNI_OnLoad_net' in newNames
        assert len(net['symbols'])==64 and net['excludedStaticBuildHelpers']==['JNI_OnLoad_dynamic_net']
        priorNet=json.loads((ROOT/'artifacts/minecraft263-network-components-v245.json').read_text(encoding='utf8'))
        assert len(net['units'])==len(priorNet['units'])==11
        changedUnits=[Path(a['source']['path']).name for a,b in zip(net['units'],priorNet['units']) if a!=b]
        assert changedUnits==['net_util.c'] and net['onlyNetUtilObjectReplaced']
        onload=json.loads((ROOT/'artifacts/minecraft263-onload-host-v246.json').read_text(encoding='utf8'))
        assert onload['oldVersionMismatchReproduced'] and onload['realUpstreamBodyExecuted'] and onload['successAndFailureCasesPreserved']
        assert bind(net['onloadAdapter']['path'])==net['onloadAdapter']==onload['correctedAdapter']
        checked([sys.executable,ROOT/'scripts/verify-native-jni-registry.py',game['executable']['path'],ROOT/'artifacts/minecraft263-network-components-v246.json','--output',ROOT/'artifacts/minecraft263-network-registrations-v246.json'],'verify-actual-ELF-network-registry-pairs')
        result.update(strictProductionRegistryRegression=bind(ROOT/'artifacts/minecraft263-host-checks-v246.json'),code24522Reproduced=True,onlyInternalOnloadHelperRemovedFromRegistry=True,allOriginalBootClassesRetained=True,networkInitializer246Retained=True,onloadHostProof=bind(ROOT/'artifacts/minecraft263-onload-host-v246.json'),all64ActualElfNetworkPairsVerified=True)
        currentHost=json.loads((ROOT/'artifacts/minecraft263-host-checks-v247.json').read_text(encoding='utf8'))
        assert currentHost['pendingJavaExceptionActuallyThrownThroughJni'] and currentHost['productionExceptionBoundaryExecuted']
        assert currentHost['realPublicDiscoveryHttps'] and currentHost['defaultCertificateValidation'] and currentHost['saveCanaryPreserved']
        assert currentHost['privateMessagesPathsAndArgumentsOmitted'] and currentHost['errorsRemainFailures']
        previous246=json.loads((ROOT/'artifacts/minecraft263-game-build-v246.json').read_text(encoding='utf8'))
        assert game['networkProvider']==previous246['networkProvider']
        for name in ['builtin-table.o','orbis_zero_builtin_java.o']:
            assert next(r for r in game['objects'] if Path(r['path']).name==name)==next(r for r in previous246['objects'] if Path(r['path']).name==name)
        assert 'ali248_startup_paths(ali263_game_directory(),event)' in main and 'ali247_failure_prepare(env)' in main and 'ali247_check_exception(env,label)' in main
        assert main.index('ali248_startup_paths(ali263_game_directory(),event)')<main.index('JNI_CreateJavaVM(&vm')
        assert main.index('ali247_failure_prepare(env)')<main.index('orbiscraft_handoff_register(env)')
        assert 'ali247_failure_release(env)' in main
        result.update(startupFailureHost=bind(ROOT/'artifacts/minecraft263-host-checks-v247.json'),boundedFailureMetadataOnly=True,selectedInstanceVirtualAnchorAndLogSetup=True,networkAndRegistry246Unchanged=True,exactPhysical246ThrowableKnown=False)
        anchorHost=json.loads((ROOT/'artifacts/minecraft263-host-checks-v248.json').read_text(encoding='utf8'))
        for key in ['upstreamSource','upstreamHeader','upstreamLicense','productionHelper']:assert bind(anchorHost[key]['path'])==anchorHost[key]
        assert anchorHost['actualUpstreamSetterAndAnchorExecuted'] and anchorHost['old247GetcwdFailureReproduced'] and anchorHost['old247ChdirFailureReproduced']
        assert not anchorHost['newHelperCallsOsChdirOrGetcwd'] and not anchorHost['osCwdFabricated'] and anchorHost['lateAnchorSetterRejected']
        previous247=json.loads((ROOT/'artifacts/minecraft263-game-build-v247.json').read_text(encoding='utf8'))
        assert game['preflight']==previous247['preflight'] and game['packaged']==previous247['packaged'] and game['classpath']==previous247['classpath']
        assert game['networkProvider']==previous247['networkProvider'] and game['startupObserver']==previous247['startupObserver']
        obj=next(r for r in game['objects'] if Path(r['path']).name=='game-main.o')
        imports=checked([LLVM/'llvm-nm.exe','--undefined-only',obj['path']],'verify-anchor-main-has-no-unsupported-cwd-imports')
        names={l.split()[-1] for l in imports.splitlines() if l.split()}
        assert 'getcwd' not in names and 'chdir' not in names and 'lstat' not in names
        assert 'orbis_set_anchor_root' in names and '_ZN5orbis10anchorPathEPKcPcm' in names
        assert ' orbis_set_anchor_root' in exports and ' _ZN5orbis10anchorPathEPKcPcm' in exports
        result.update(virtualAnchorHostReceipt=bind(ROOT/'artifacts/minecraft263-host-checks-v248.json'),old247UnsupportedCwdReproduced=True,actualNativeAnchorFunctionsLinked=True,startupMainImportsNoChdirGetcwdOrRawLstat=True,all61InputsUnchangedFrom247=True,osCwdFabricated=False)
        result.update(networkComponentReceipt=bind(ROOT/'artifacts/minecraft263-network-components-v246.json'),actualAuthlibHostReceipt=bind(ROOT/'artifacts/minecraft263-host-checks-v245.json'),missingNetworkBindingsInOldRegistryConfirmed=True,allNewNetworkJniBindingsRegistered=True,java17VmObjectsReused=False,tlsValidationDisabled=False)
        result.update(earlyPreflightContract=early,capturedOutputHostReceipt=bind(ROOT/'artifacts/minecraft263-host-checks-v244.json'),nativeWindowAndWsiBoundaryCount=14,gameplayDeadlineAdded=False)
        result.update(startupObserverHostReceipt=bind(ROOT/'artifacts/minecraft263-host-checks-v242.json'),nativeFunctionRegistrations=hooks,gameDeadlineAdded=False,hangCauseConfirmed=False)
        result.update(vma241HostReceipt=bind(ROOT/'artifacts/minecraft263-host-checks-v241.json'),vmaNativeArchiveUnchanged=True,vmaFunctionTableFieldFixed=True,vma61InputPreflightRebuilt=True,nativeAssertionsDisabled=False)
        result.update(loader240HostReceipt=bind(ROOT/'artifacts/minecraft263-host-checks-v240.json'),loaderGlobalDispatchRecompiled=True,nativeZeroExitPreserved=True,zeroFrameNoticeInFrontend=True)
        result.update(realpath239HostReceipt=bind(ROOT/'artifacts/minecraft263-host-checks-v239.json'),realpath239NativeBindingLinked=True,all59OtherGameInputsUnchangedWithVmaAndObserverContractsRebuilt=True)
        result.update(host238Receipt=bind(ROOT/'artifacts/minecraft263-host-checks-v238.json'),realOpenGLJniLinked=True,allSixMutationBindingsLinked=True,game263PreflightRebuilt=True)
        result.update(genuineVerifierHostReceipt=bind(ROOT/'artifacts/minecraft263-verifier-host-v237.json'),verificationDisabled=False)
        result.update(status='PC_checks_passed_not_PS4_acceptance',all15PreflightInputsUnchanged=True,observerJarUnchanged=True,java25ImageAndExistingNonNetworkProvidersUnchanged=True,java17GameSessionUnchanged=True,transactionNativeLstatImportAbsent=True,frontendOnlyFlagStopsAutomaticGameTicketProcessing=True,frontendBuild=bind(ROOT/'artifacts/alilauncher-dev248-build-v1.json'),gameBuild=bind(ROOT/'artifacts/minecraft263-game-build-v248.json'))
    result['checkerSource']=bind(Path(__file__))
    result['hookVerifierSource']=bind(HERE/'game248/verify_hooks.py')
    report('minecraft263-game248-source-checks-v1.json' if args.source_only else 'minecraft263-game-checks-v248.json',result)
if __name__=='__main__':main()
