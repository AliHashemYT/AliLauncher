"""Validate, freeze, and optionally upload only Java/GPU1.62 with full readback.

No console control, remote deletion, retry, or overwrite. Package metadata and
every extraction proof are checked before the only permitted STOR.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from ftplib import FTP,error_perm
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import time
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).parent
REPORT=ROOT/'artifacts/gpu-java-package-1.62.json'
REMOTE='/data/pkg/PS4-Java-GPU-Probe-1.62.pkg'
VERSION='1.62'
PROBE='native-java-gpu-window-v162'


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


base=load('gpu_frozen_staging_helpers',ROOT/'native/gpu/stage.py')
packager=load('gpu_egl_package_helpers',HERE/'package.py')
require,binding,read=base.require,base.binding,base.read


def validate(out):
    print('Validating162 full package extraction and complete source bindings',flush=True)
    report=read(REPORT)
    require(report['schema']==1 and report['status']=='native_java_gpu_experimental_package_structurally_validated' and
            report['appVersion']==VERSION and report['probe']==PROBE and report['titleId']=='PSJV00003' and
            report['contentId']=='IV0000-PSJV00003_00-PS4JAVAGPU000000' and report['jvmOwnsSignalSetup'] is True,
            'Unexpected EGL package identity/status')
    require(all(report[k] is False for k in ('consoleTested','gpuAccelerated','videoOutPresented','openGL32Verified',
            'openGLConformanceEstablished','javaIntegrated','nativePlay','softwareFallbackAllowed','sourceElfRebuiltOrPatched',
            'driverArchivesRebuiltOrPatched','reproducibleSourceBuildEstablished')),
            'Static package report exceeds its scope')
    require(report['sourceProvenanceStatus']=='partial_historical_builder_divergence', 'Unrecorded provenance change')
    differences=report['historicalInputDivergences']
    require(len(differences)==1 and Path(differences[0]['historicalBinding']['path']).resolve()==ROOT/'native/gpu/build.py' and
            differences[0]['historicalBinding']['sha256']=='bdd7bdaf9332971071897a11dcc9cc8951e75eb331ed918a959d2573803c08df' and
            differences[0]['currentBinding']['sha256']=='148a852452acafcc072b0f468d1a0001867e449ac79230d283c4588d4b6ccfdb',
            'Historical recipe divergence changed')
    rows={}
    def verify(row,actual=None):
        require(type(row) is dict and type(row.get('bytes')) is int and row['bytes']>=0 and
                type(row.get('sha256')) is str and re.fullmatch('[a-f0-9]{64}',row['sha256']), 'Malformed file binding')
        path=Path(row['path']).resolve()
        if path in rows:
            require(rows[path]==row,'Conflicting previously verified input binding')
            return
        require((binding(path) if actual is None else actual)==row, 'Changed EGL package input: '+str(path))
        require(path not in rows or rows[path]==row, 'Conflicting input binding')
        rows[path]=row
    require(len(report['inputs'])==len({r['path'] for r in report['inputs']}) and len(report['inputs'])>300,
            'Duplicate/missing recorded inputs')
    # Independent full-content reads only; validation remains on this thread.
    with ThreadPoolExecutor(max_workers=4) as readers:
        for number,(row,actual) in enumerate(zip(report['inputs'],readers.map(lambda row:binding(row['path']),report['inputs'])),1):
            verify(row,actual)
            if number%4096==0:print('Verified package source inputs '+str(number)+'/'+str(len(report['inputs'])),flush=True)
    print('All package source input hashes verified',flush=True)
    for key in ('package','sourceExecutable','convertedOelf','eboot','privateValidator','gp4','embeddedMetadata',
                'embeddedBuildManifest','gpuBuildReport','gpuLinkReport','gpuSourceFetchReport','traceIdentityHeader','sessionReport','jvmRuntimeBuild','javaRunnerBuild'):
        verify(report[key])
    for command in report['commands']:
        require(command['exitCode']==0, 'Package command did not pass')
        verify(command['log'])
    for path in (REPORT,Path(__file__),HERE/'package.py',ROOT/'native/gpu/stage.py',ROOT/'native/gpu/v107/package.py'):
        verify(binding(path))
    validator={'__name__':'gpu_egl_structural_readonly'}
    exec(compile(Path(report['privateValidator']['path']).read_text(),report['privateValidator']['path'],'exec'),validator)
    packager.elf_fast.install_validator(validator)
    original=object.__new__(packager.PackageBuild)
    original.elf=Path(report['sourceExecutable']['path'])
    original.validator=validator
    require(original.audit_lifecycle()==report['lifecycle'], 'Changed lifecycle proof')
    elf,oelf,eboot=[Path(report[k]['path']) for k in ('sourceExecutable','convertedOelf','eboot')]
    auth=bytes.fromhex((ROOT/'native/ps4/self-authinfo.hex').read_text().strip())
    require(validator['validate_oelf'](oelf)==report['oelfStructure'] and
            validator['validate_tls_layout'](elf,oelf)==report['tls'] and
            validator['validate_self'](eboot,oelf,True,auth)==report['selfStructure'], 'Changed SELF/OELF/TLS proof')
    imports=report['convertedImportAudit']
    require(imports['status']=='passed' and imports['strongImportCount']==report['originalImportAudit']['dynamicUndefinedCount']-1 and
            imports['optionalWeakImportCount']==1 and imports['independentNidHashesMatched']==report['originalImportAudit']['dynamicUndefinedCount'] and
            imports['allStrongAndOptionalWeakHavePublicSdkProvider'] is True and
            imports['symbolBindingAndAllImportRelocationsPreserved'] is True and
            imports['hardwareLoaderResolutionOrWeakNullBehaviorVerified'] is False, 'Import proof changed')
    session=read(report['sessionReport']['path'])
    # The new linker verified its actual inputs; recheck the entire inherited
    # source closure here before a delivery can be frozen or uploaded.
    require(session.get('completeSourceClosureReverificationRequiredBeforeDelivery') is True,
            'Missing explicit complete-source staging obligation')
    for item in session['inputs']:verify(item)
    for data in (report,session):
        require(data.get('explicitVideoOutModuleInitialization') is True and data.get('videoOutInternalModuleId')=='0x80000022' and
                data.get('videoOutInitializedBeforeWorker') is True, 'VideoOut service startup policy changed')
        require(data.get('nativeGlfwWindowCandidate') is True and data.get('initialWindowClearFlips')==1 and data.get('expectedVideoFlips')==5,
                'Native GLFW frame policy changed')
    require(session['status']=='strict_linked_native_java_gpu_session' and session['buildId']==report['buildId'] and
            session['appVersion']==VERSION and session['probe']==PROBE and session['driverArchive']==report['driverArchive'] and
            session['eglArchives']==report['eglArchives'] and session['eglArchiveSetSha256']==report['eglArchiveSetSha256'] and
            session['executable']==report['sourceExecutable'] and session['gpuBaseline']==report['gpuLinkReport'] and
            session['jvmRuntimeBuild']==report['jvmRuntimeBuild'] and session['javaRunnerBuild']==report['javaRunnerBuild'],
            'Strict Java GPU session/package binding mismatch')
    require(report['jvmOwnsSignalSetup'] is True and report['faultCaptureDeferredToJvm'] is False and
            report['faultFileExpectedEmpty'] is False and report['nativeFaultCaptureBeforeJvm'] is True and report['faultRestoredBeforeJvm'] is True and report['nativeWindowBeforeJvm'] is True and report['faultRecordAppVersion']==VERSION and report['javaThreadStackBytes']==report['requestedWorkerStackBytes']==8388608 and
            report['workerDeadlineSeconds']==900 and report['staticBindings']==4431 and
            report['softwareGlBridgeRemoved'] is True and report['softwareMesaArchivesRemoved'] is True,
            'Java GPU runtime/stack/signal policy changed')
    require(session['windowPresentationCandidate'] is True and session['windowSize']==[1280,720] and
            session['nativeFaultCaptureBeforeJvm'] is True and session['faultRestoredBeforeJvm'] is True and session['nativeWindowBeforeJvm'] is True and
            session['windowPatternFrames']==4 and session['immediateWsiPresentForCorrectness'] is True and
            set(session['firmwareObservationWrappers'])=={'sceVideoOutOpen','sceVideoOutClose','sceVideoOutRegisterBuffers','sceVideoOutSubmitFlip','sceVideoOutGetFlipStatus'},
            'Changed native window/observation policy')
    require(set(session['nativeDispatchObservationWrappers'])=={'driBindContext','wsi_CreateHeadlessSurfaceEXT',
            'wsi_GetPhysicalDeviceSurfaceSupportKHR','wsi_GetPhysicalDeviceSurfacePresentModesKHR',
            'wsi_GetPhysicalDeviceSurfaceCapabilitiesKHR','wsi_CreateSwapchainKHR','wsi_GetSwapchainImagesKHR',
            'wsi_swapchain_init','wsi_create_image'} and
            len(session['nativeDispatchObservationWrappers'])==9, 'Actual native dispatch observer set changed')
    # The Windows linker uses an exact bound response file rather than truncating
    # the long combined-JVM argument list. Verify logical/executed agreement.
    import shlex
    linked=next(c for c in session['commands'] if '-pie' in c['command'])
    # This builder records its response file in inputs and executionCommand.
    # Require that exact recorded input; do not infer unbound linker arguments.
    response=linked.get('responseFile')
    if response is None:
        require(len(linked['executionCommand'])==2 and linked['executionCommand'][1].startswith('@'),'Missing recorded linker response execution')
        candidates=[row for row in session['inputs'] if row['path']==linked['executionCommand'][1][1:]]
        require(len(candidates)==1,'Linker response is not an exact recorded input')
        response=candidates[0]
    verify(response)
    require(linked['executionCommand']==[linked['command'][0],'@'+response['path']] and
            shlex.split(Path(response['path']).read_text())==[a.replace('\\','/') for a in linked['command'][1:]],
            'Native window response-file arguments changed')
    expected_modules={'libkernel.prx','libSceGnmDriver.prx','libSceVideoOut.prx','libSceSystemService.prx',
                      'libSceSysmodule.prx','libScePad.prx','libSceUserService.prx','libSceAudioOut.prx','libSceKeyboard.prx','libSceMouse.prx','libSceNet.prx'}
    require(set(imports['libraries'])==expected_modules and len(imports['libraries'])==11 and
            set(report['oelfStructure']['needed_modules'])==expected_modules,
            'Actual Java GPU firmware module closure changed')
    native_link=read(report['gpuLinkReport']['path'])
    require(native_link['appVersion']=='1.09' and native_link['status']=='strict_linked_native_egl_core32_probe' and
            session['nativeEntrypointRetention']==native_link['nativeEntrypointRetention'], 'Frozen native GPU baseline changed')
    definitions=report['linkedJniAndGpuDefinitions']
    verify(definitions['tableSource'])
    jni_names=re.findall(r'\{"([^"]+)"',Path(definitions['tableSource']['path']).read_text())
    # audit_lifecycle already parsed this same hash-checked ELF. Reuse its
    # actual symbol table rather than reparsing a large immutable executable.
    symbols=original.elf_tables['symbols']
    require(definitions['status']=='passed' and definitions['jniEntries']==len(jni_names)==len(set(jni_names))==4431 and
            definitions['nativeGpuEntries']==602 and
            all(n in symbols and symbols[n]['section']!=0 for n in jni_names+session['nativeEntrypointRetention']['symbols']),
            'Actual JNI/native GPU definitions changed')
    stage=Path(report['outputDirectory'])/'package'
    metadata,entries=validator['package_metadata'](Path(report['package']['path']),report['contentId'],report['stagedSfo'],
                                                   (stage/'sce_sys/icon0.png').read_bytes())
    require(metadata==report['packageValidation']['packageMetadata'] and report['packageValidation']['status']=='passed',
            'Package metadata proof mismatch')
    extracted=Path(report['packageValidation']['extractedDirectory'])
    if (extracted/'uroot').is_dir():extracted=extracted/'uroot'
    targets=set();byte_matches=sfo_matches=0
    for item in report['packageValidation']['files']:
        target=item['target']
        require(type(target) is str and target not in targets and not target.startswith('/') and '\\' not in target and
                all(part not in ('','.','..') for part in target.split('/')), 'Unsafe/duplicate payload path')
        targets.add(target)
        verify(item['staged'])
        require(Path(item['staged']['path']).resolve()==(stage/target).resolve(), 'Wrong staged payload location')
        actual=extracted/target
        data=actual.read_bytes() if actual.is_file() else entries.get({'sce_sys/param.sfo':0x1000,'sce_sys/icon0.png':0x1200}.get(target))
        require(type(data) is bytes, 'Missing extracted payload')
        if target=='sce_sys/param.sfo':
            fields=validator['parse_sfo'](data)
            require(all(fields.get(k)==v for k,v in report['stagedSfo'].items()), 'SFO identity changed')
            sfo_matches+=1
        else:
            require(len(data)==item['staged']['bytes'] and hashlib.sha256(data).hexdigest()==item['staged']['sha256'],
                    'Extracted payload bytes changed: '+target)
            byte_matches+=1
        if actual.is_file():verify(binding(actual))
    gp4=[f.get('targ_path') for f in ET.parse(stage/'gpu-probe.gp4').getroot().findall('./files/file')]
    require(len(gp4)==len(targets)==report['packageValidation']['fileCount'] and set(gp4)==targets and
            byte_matches==len(targets)-1 and sfo_matches==1, 'Payload inventory/proof mismatch')
    runtime_targets={'runtime/lib/modules','runtime/Ps4JavaBootstrapProbe.class','runtime/ps4-java-bootstrap-probe.jar',
                     'runtime/ps4-java-archive-probe.jar','runtime/lwjgl-orbis-core-3.3.1.jar',
                     'runtime/lwjgl-opengl-3.3.1.jar','runtime/ps4-java-opengl-probe.jar','runtime/lwjgl-orbis-glfw-3.3.1.jar','runtime/ps4-java-gpu-window.jar','runtime/lwjgl-orbis-openal-3.3.1.jar','runtime/ps4-java-audio-session.jar','runtime/lwjgl-orbis-stb-3.3.1.jar','runtime/ps4-java-gpu-stb.jar','runtime/conf/security/java.security','runtime/ps4-java-management-probe.jar'}
    require(len(report['minecraftPayloads'])==17,'Exact Minecraft fixture/config payload set required')
    runtime_targets.update(report['minecraftPayloads'])
    require(len(report['supportPayloads'])==14 and not runtime_targets&set(report['supportPayloads']),'Support runtime payload overlap/count')
    runtime_targets.update(report['supportPayloads'])
    require(set(report['timezonePayloads'])=={'runtime/lib/tzdb.dat'} and not runtime_targets&set(report['timezonePayloads']),'Timezone payload set/overlap')
    runtime_targets.update(report['timezonePayloads'])
    require(len(report['nioPayloads'])==4 and not runtime_targets&set(report['nioPayloads']),'NIO runtime payload overlap/count')
    runtime_targets.update(report['nioPayloads'])
    require(set(report['xmlPayloads'])=={'runtime/ps4-xml-runtime-probe.jar'} and not runtime_targets&set(report['xmlPayloads']),'XML runtime payload set/overlap')
    runtime_targets.update(report['xmlPayloads'])
    require(set(report['selectorPayloads'])=={'runtime/ps4-selector-runtime-probe.jar'} and not runtime_targets&set(report['selectorPayloads']),'Selector payload set/overlap')
    runtime_targets.update(report['selectorPayloads'])
    require(set(report['tcpPayloads'])=={'runtime/ps4-tcp-runtime-probe.jar'} and not runtime_targets&set(report['tcpPayloads']),'TCP payload set/overlap')
    runtime_targets.update(report['tcpPayloads'])
    require(set(report['optionsPayloads'])=={'runtime/ps4-options-runtime-probe.jar'} and not runtime_targets&set(report['optionsPayloads']),'Option payload set/overlap')
    runtime_targets.update(report['optionsPayloads'])
    require(set(report['audioFormatPayloads'])=={'runtime/ps4-audio-format-runtime-probe.jar'} and not runtime_targets&set(report['audioFormatPayloads']),'Audio-format payload set/overlap')
    runtime_targets.update(report['audioFormatPayloads'])
    require(set(report['zipfsPayloads'])=={'runtime/ps4-zipfs-runtime-probe.jar'} and not runtime_targets&set(report['zipfsPayloads']),'ZIPFS payload set/overlap')
    runtime_targets.update(report['zipfsPayloads'])
    require(set(report['entryPayloads'])=={'runtime/ps4-minecraft-entry-probe.jar'} and not runtime_targets&set(report['entryPayloads']),'Entry payload set/overlap')
    runtime_targets.update(report['entryPayloads'])
    require(set(report['networkPrerequisitePayloads'])=={'runtime/ps4-network-prerequisites.jar'} and not runtime_targets&set(report['networkPrerequisitePayloads']),'Network prerequisite payload set/overlap')
    runtime_targets.update(report['networkPrerequisitePayloads'])
    require(set(report['ecPayloads'])=={'runtime/ps4-ec-runtime-probe.jar'} and not runtime_targets&set(report['ecPayloads']),'EC payload set/overlap')
    runtime_targets.update(report['ecPayloads'])
    require(set(report['tlsPayloads'])=={'runtime/ps4-tls-loopback-probe.jar'} and not runtime_targets&set(report['tlsPayloads']),'TLS payload set/overlap')
    runtime_targets.update(report['tlsPayloads'])
    require(not runtime_targets&set(report['minecraftLaunchPayloads']),'Launch payload overlap')
    runtime_targets.update(report['minecraftLaunchPayloads'])
    require(set(report['socketPayloads'])=={'runtime/ps4-socket-stream-probe.jar'} and not runtime_targets&set(report['socketPayloads']),'Socket stream payload set/overlap')
    runtime_targets.update(report['socketPayloads'])
    require(set(report['durabilityPayloads'])=={'runtime/ps4-durability-probe.jar'} and not runtime_targets&set(report['durabilityPayloads']),'Durability payload set/overlap')
    runtime_targets.update(report['durabilityPayloads'])
    require(len(runtime_targets)==65 and set(report['runtimePayloads'])==runtime_targets and {t for t in targets if t.startswith('runtime/')}==runtime_targets,
            'Exact sixty-five Java runtime payloads required')
    require(report['runtimeLayout']['runtimeFileCount']==len(runtime_targets)==len(report['runtimePayloads']),'Dynamic runtime inventory count differs')
    payload_rows={item['target']:item['staged'] for item in report['packageValidation']['files']}
    for target,payload in report['runtimePayloads'].items():
        for key in ('source','originalCompiledBinding','packaged'):verify(payload[key])
        require(payload['source']['sha256']==payload['originalCompiledBinding']['sha256']==payload['packaged']['sha256'] and
                payload['source']['bytes']==payload['originalCompiledBinding']['bytes']==payload['packaged']['bytes'] and
                payload['packaged']==payload_rows[target], 'Runtime payload SHA/length/provenance mismatch: '+target)
    helper=report['runtimePayloads']['runtime/ps4-java-opengl-probe.jar']['packaged']
    require(helper['bytes']==6409 and helper['sha256']=='29aa3e56b20bde531cbd38736bdb5c18ddc7330c12baf4749b2c33ff2ac91de5',
            'The joined real Java GL session helper changed')
    require({item['name'] for item in report['pinnedSourceBundles']}=={'openjdk17-bsd','lwjgl3','libffi3.4.8','zlib1.3.2','glfw3.4','openal-soft1.25.3'},
            'Complete pinned public JVM dependency sources missing')
    for item in report['pinnedSourceBundles']:verify(item['archive'])
    verify(report['javaSourceOverlayArchive']);verify(report['javaSourceOverlayIndex'])
    require(report['javaSourceOverlayFileCount']>=1000, 'Frozen private Java source overlays missing')
    embedded=read(report['embeddedMetadata']['path'])
    expected={'appVersion':VERSION,'probe':PROBE,'buildId':report['buildId'],'jvmOwnsSignalSetup':True,
              'eglArchiveSetSha256':report['eglArchiveSetSha256'],'traceFilename':'v162-N-trace.jsonl',
              'resultFilename':'v162-N-summary.json','faultFilename':'v162-N-fault.json','driverLogFilename':'v162-N-driver.log',
              'traceHeaderSchema':1,'returnedRecordStatus':'native_egl_worker_returned','nativePlatform':'EGL_PLATFORM_ORBIS_MESA',
              'pbufferSize':[640,360],'framebufferSize':[640,360],'openGLConformanceEstablished':False,'javaIntegrated':False,
              'faultCaptureDeferredToJvm':False,'faultFileExpectedEmpty':False,'faultRecordAppVersion':'1.62','nativeFaultCaptureBeforeJvm':True,'faultRestoredBeforeJvm':True,'nativeWindowBeforeJvm':True,'workerDeadlineSeconds':900,
              'javaThreadStackBytes':8388608,'staticBindings':4431,'javaExpectedGLResult':511,
              'windowPresentationCandidate':True,'windowSize':[1280,720],'windowPatternFrames':4,
              'immediateWsiPresentForCorrectness':True,'explicitVideoOutModuleInitialization':True,
              'videoOutInternalModuleId':'0x80000022','videoOutInitializedBeforeWorker':True}
    expected.update(nativeGlfwWindowCandidate=True,initialWindowClearFlips=1,expectedVideoFlips=5,javaWindowCandidate=True,javaWindowExpectedResult=511,javaWindowExpectedFlips=5,javaAudioCandidate=True,javaAudioExpectedChecks=30)
    expected.update(javaStbCandidate=True,javaStbExpectedResult=511,javaStbExpectedFrames=2,javaStbExpectedFlips=3,
                    stbRuntimeBuild=report['stbRuntimeBuild'],stbJavaBuild=report['stbJavaBuild'])
    expected.update(securityFile=report['securityFile'],securityReference=report['securityReference'],securityConfigPreflight=True)
    require(all(embedded.get(k)==v for k,v in expected.items()), 'Embedded EGL identity mismatch')
    proof={'schema':1,'status':'passed_native_java_gpu_package_validation','appVersion':VERSION,'buildId':report['buildId'],
        'package':report['package'],'packageReport':binding(REPORT),'validator':binding(__file__),
        'packageInputsVerified':len(report['inputs']),'payloadFilesVerified':len(targets),
        'payloadByteMatches':byte_matches,'payloadSfoFieldMatches':sfo_matches,'selfOelfTlsLifecycleVerified':True,
        'completeSessionSourceClosureReverified':True,'sessionSourceInputsVerified':len(session['inputs']),
        'sourceProvenanceStatus':report['sourceProvenanceStatus'],'reproducibleSourceBuildEstablished':False,
        'consoleTested':False,'gpuAccelerated':False,'openGL32Verified':False,'openGLConformanceEstablished':False,'nativePlay':False}
    path=out/'stage-validation.json';path.write_text(json.dumps(proof,indent=2)+'\n')
    verify(binding(path))
    return report,proof,rows


def launch_gate(report,proof,rows):
    def bind(row):
        p=Path(row['path']).resolve()
        if p in rows:
            require(rows[p]==row,'Conflicting launch binding');return
        require(binding(row['path'])==row,'Changed launch evidence/input: '+row['path'])
        rows[p]=row
    def evidence(name):
        p=ROOT/'artifacts'/name;bind(binding(p));return read(p)
    session=read(report['sessionReport']['path'])
    linked=evidence('minecraft-linked-session-1.62.json')
    require(linked['session']==report['sessionReport'] and linked['sourceExecutable']==report['sourceExecutable'] and linked['flagsMiB']==dict(heap=1024,ram=2048,classSpace=16,metaspace=128),'Game policy/final-link check differs')
    reference=evidence('minecraft-interactive-native-reference-v1.json')
    require(reference['exactProductionJniAdapterExecuted'] and reference['actualJniExitHookInvoked'] and reference['actualSignedClientReachedTitle'] and reference['targetVideoGateCorrectlyRejectedHost'] and not reference['consoleTested'],'Real JNI host reference missing or overclaimed')
    require(reference['source']==session['minecraftLaunchSource'],'Different JNI bridge tested')
    host=evidence('minecraft-interactive-java-reference-v2.json')
    require(host['bridgeJar']==session['minecraftLaunchPayloads']['runtime/ps4-real-minecraft-launch.jar'] and host['actualTitleObservedOnHost'] and host['signatureValidationEnabled'] and not host['certificateValidationBypassed'],'Game Java bridge/reference mismatch')
    policy=evidence('minecraft-observation-policy-v1.json')
    require(policy['source']==binding(ROOT/'native/minecraft-launch-v4/session.cpp') and policy['checks']==1000046 and policy['concurrentObservationCalls']==100000 and policy['observationsInjected'] and not policy['hardwareEvidence'],'Observation policy failure reference missing')
    heap=evidence('minecraft-direct-vm-policy-reference-v1.json')
    require(heap['build']==session['heapVmBuild'] and heap['checks']==82 and heap['separateAnonymousAuditMiB']==128 and heap['separateDirectAuditMiB']==1024 and heap['directFailureStopsBeforeImageAndSignals'],'Direct game memory gates differ')
    direct=evidence('hotspot-game-direct-v1.json')
    core=evidence('minecraft-live-direct-heap-reference-v1.json');glue=evidence('minecraft-live-direct-glue-reference-v1.json')
    require(direct['hotspotArchive']==session['activeJvmArchive'] and direct['preservedTargetMembers']==509 and direct['changedTargetMembers']==1,'Direct VM/archive binding differs')
    require(core['checks']==103 and sum(case['checks'] for case in glue['cases'])==29 and not core['consoleTested'] and not glue['consoleTested'],'Direct host references differ or overclaim hardware')
    require(session['gameDirectAuditMiB']==1024 and session['gameAnonymousAuditMiB']==128 and session['gameDirectRoutingThresholdMiB']==256 and session['gameDirectExecutableHeap'] is False and session['gameDirectTraceOverrideStrong'] is True,'Scoped direct policy changed')
    reader=evidence('minecraft-console-reader-reference-1.62-v2.json')
    require(reader['checks']==403 and reader['validator']==binding(HERE/'record-v2.py') and reader['actualHostTitleRejectedAsNative'] and not reader['hardwarePositiveAccepted'],'Console reader schema/failure tests missing')
    require(linked['gameDirectCallRoutesVerified'] and linked['strongDurableHeapTraceOverrideVerified'] and linked['directHeapIncludedInJoinedAndExitJson'],'Final target hooks not checked')
    filenames=evidence('minecraft-console-filename-reference-1.62-v2.json')
    require(filenames['checks']==7 and filenames['reader']==binding(HERE/'record-v2.py'),'Actual class-load filename regression missing')
    image=evidence('java-minecraft-text-image-v2.json')
    require(image['runtimeImage']==session['runtimeImage'] and image['fixtureChecks']==22 and image['newNativeBindings']==0 and not image['hostClassesCopied'] and image['independentlyLinkedImagesIdentical'],'Source image/text class proof differs')
    activated=evidence('minecraft-launch-content-delivery-v1.json')
    require(activated['status']=='all_official_game_inputs_staged_with_full_ftp_readback' and activated['allReadbacksVerified'] and activated['files']==3621 and activated['assetsComplete'] and activated['clientFullReadbackVerified'] and not activated['clientReuploaded'],'Complete external content is not verified')
    require(activated['contentManifest']==session['minecraftContentManifest'],'Different game activation manifest')
    manifest=read(activated['contentManifest']['path']);bind(activated['contentManifest']);bind(activated['transferJournal'])
    lines=Path(activated['transferJournal']['path']).read_text().splitlines();journal=[json.loads(line) for line in lines]
    require(len(journal)==len(manifest['files'])==3621,'Content journal count differs')
    for expected,actual in zip(manifest['files'],journal):
        require(actual['remote']==expected['remote'] and actual['local']==expected['local'] and actual['action'] in ('reused_verified','uploaded_full_readback_verified'),'Content journal/file identity differs')
        bind(expected['local'])
    reuse=evidence('minecraft-cardtable-reuse-reference-v1.json');observer=evidence('minecraft-memory-observer-reference-v1.json');crash=evidence('minecraft-console-1.56-crash.json')
    require(reuse['oldGuardCommitCode']==22 and reuse['newGuardCommitCode']==0 and reuse['checks']==27 and observer['checks']==26 and observer['eventClobberedErrnoPreserved'],'Live-map regression/observer tests missing')
    require(session['memoryReuseReference']==binding(ROOT/'artifacts/minecraft-cardtable-reuse-reference-v1.json') and session['memoryObserverReference']==binding(ROOT/'artifacts/minecraft-memory-observer-reference-v1.json') and session['previousCrash']==binding(ROOT/'artifacts/minecraft-console-1.56-crash.json'),'Repair evidence mismatch')
    require(session['all510VmMembersUnchangedFrom156'] and session['heapTrimmedPagesNoLongerClaimed'] and linked['scopedMemoryObserverRoutesVerified'],'Memory repair/final routes differ')
    for row in session['gameDirectBackendObjects']:
        expected=core['source'] if Path(row['source']['path']).name=='direct_heap.cpp' else glue['source']
        require(row['source']==expected,'Unverified replacement backend source')
        bind(row['object']);bind(row['source'])
    previous=evidence('gpu-java-window-build-1.61.json')
    accepted=evidence('gpu-window-console-1.54-success.json')
    require(accepted['selectedCombinedAssertions']==411 and accepted['tlsLoopbackVerifiedOnPs4'] and accepted['cleanExitUserConfirmed'],'Accepted baseline missing')
    oldpackage=evidence('gpu-java-package-1.61.json')
    oldruntime=oldpackage['runtimePayloads'];newruntime=report['runtimePayloads']
    require(set(newruntime)==set(oldruntime),'Unexpected runtime payload addition/removal')
    for name,old in oldruntime.items():
        if name=='runtime/ps4-real-minecraft-launch.jar':require(newruntime[name]['originalCompiledBinding']==host['bridgeJar'],'Unverified interactive bridge')
        else:require(newruntime[name]['originalCompiledBinding']==old['originalCompiledBinding'],'Existing Java workload payload changed: '+name)
    native=evidence('minecraft-socket-native-v1.json');nr=evidence('minecraft-socket-native-reference-v3.json');java=evidence('minecraft-socket-java-reference-v2.json');jni=evidence('minecraft-socket-session-reference-v1.json');blocked=evidence('minecraft-console-1.57-blocked.json')
    require(nr['checks']==73 and nr['build']==session['socketNativeBuild'] and java['expectedChecks']==35 and java['expectedMask']==31 and jni['caseCount']==8 and jni['source']==session['socketSessionSource'],'Socket source/reference contract differs')
    require(blocked['actualMainInvoked'] and blocked['directHeapAuditPassed'] and not blocked['consoleTitleVerified'],'Actual157 blocker proof missing')
    require(report['socketPayloads']=={'runtime/ps4-socket-stream-probe.jar':java['probeJar']} and session['socketNativeObject']==native['object'],'Socket payload/native source mismatch')
    require(linked['socketRegistryRowsPreserved']==4424 and linked['addedSocketBinding']=='Java_sun_nio_ch_Net_available' and linked['socketBeforeActualMain'],'Exact socket registry/call routes missing')
    oldlink=next(row['command'] for row in previous['commands'] if '-pie' in row['command']);newlink=next(row['command'] for row in session['commands'] if '-pie' in row['command'])
    replaced={previous['executable']['path']:session['executable']['path']}
    for filename in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
        def obj(data):
            c=next(row['command'] for row in data['commands'] if '-c' in row['command'] and Path(row['command'][row['command'].index('-c')+1]).name==filename)
            return c[c.index('-o')+1]
        replaced[obj(previous)]=obj(session)
    oldactual=read(previous['actualAudioRuntimeBuild']['path']);newactual=read(session['actualAudioRuntimeBuild']['path'])
    require(oldactual['tableObject']==newactual['tableObject'],'Registry changed from161')
    expected=[replaced.get(part,part) for part in oldlink]
    replaced[previous['minecraftLaunchObject']['path']]=session['minecraftLaunchObject']['path']
    expected=[replaced.get(part,part) for part in oldlink]
    added=[r['path'] for r in session['interactiveNewObjects']]+['--wrap=glfwSwapBuffers','--wrap=glfwPollEvents']
    expected[expected.index(session['activeJvmArchive']['path']):expected.index(session['activeJvmArchive']['path'])]=added
    require(previous['callbackScopeObject']==session['callbackScopeObject'],'Callback repair object changed')
    require(expected==newlink,'Unrecorded linked-object/archive/wrapper change')
    require(previous['activeJvmArchive']==session['activeJvmArchive'] and previous['gameDirectBackendObjects']==session['gameDirectBackendObjects'] and previous['memoryObserverObject']==session['memoryObserverObject'],'157 VM/memory repair changed')
    require(previous['staticBindings']==session['staticBindings']==4431,'Unexpected registry delta')
    for name in ('driverArchive','eglArchives','glfwArchive','audioOutArchive','compatArchive','nativeStbArchive','nativeEntrypointRetention','javaThreadStackBytes'):
        require(previous[name]==session[name],'Preserved native component changed: '+name)
    callback=evidence('minecraft-callback-reference-v2.json');crash158=evidence('minecraft-console-1.58-crash.json')
    require(callback['checks']==34 and callback['nativeCases']==12 and callback['source']==session['callbackScopeSource'] and linked['callbackPriorOwnerRestorationLinked'] and linked['pregameSnapshotBeforeMainLinked'] and linked['prior4425RegistryRowsPreserved'],'Callback scope/reference/pregame proof differs')
    require(crash158['nativePreviousCallbackAddress']=='0x414b70' and crash158['authenticationFailureNowCatchable'],'Actual158 crash identity differs')
    require(session['socketNativeObject']==previous['socketNativeObject'] and session['socketSessionObject']==previous['socketSessionObject'],'Working socket code changed')
    nativeforce=evidence('minecraft-file-force-native-v1.json');forcecheck=evidence('minecraft-file-force-native-reference-v1.json')
    durjava=evidence('minecraft-durability-java-reference-v1.json');durjni=evidence('minecraft-durability-session-reference-v1.json');blocked160=evidence('minecraft-console-1.60-blocked.json')
    require(session['durabilityNativeBuild']==binding(ROOT/'artifacts/minecraft-file-force-native-v1.json') and forcecheck['build']==session['durabilityNativeBuild'] and forcecheck['checks']==159 and forcecheck['nativeBindings']==nativeforce['nativeBindings'] and forcecheck['canaryFailuresRejected'] and forcecheck['actualDesktopJniExecuted'] and len(nativeforce['nativeBindings'])==6,'Native durability build/reference mismatch')
    require(durjava['expectedChecks']==39 and durjava['expectedMask']==31 and report['durabilityPayloads']=={'runtime/ps4-durability-probe.jar':durjava['probeJar']} and session['durabilitySessionSource']==durjni['source'] and durjni['caseCount']==8,'Durability Java/JNI fixture mismatch')
    require(blocked160['explicitGlProviderInstalled'] and blocked160['vanillaResourceReloadStarted'] and not blocked160['nativeTitleVerified'],'Actual160 blocker missing')
    require(linked['durabilityBeforeActualMain'] and linked['durabilityTargetCallRoutesVerified'],'Final durability routes unchecked')
    for data in (nativeforce,forcecheck,durjava,durjni,blocked160):
        for row in data.get('inputs',[]):bind(row)
        for key in ('source','builder','test','fixture','receipt','gameLog','nativeHeader'):
            if isinstance(data.get(key),dict) and 'path' in data[key]:bind(data[key])
    blocked159=evidence('minecraft-console-1.59-blocked.json')
    lifecycle=evidence('minecraft-gl-provider-lifecycle-v1.json')
    require(report['glProviderLifecycleReference']==binding(ROOT/'artifacts/minecraft-gl-provider-lifecycle-v1.json') and lifecycle['checks']==20 and lifecycle['productionSource']==session['glProviderSource'],'Provider lifecycle source/reference differs')
    for name in ('source','builder','productionSource','bridge'):bind(lifecycle[name])
    for command in lifecycle['commands']:require(command['exitCode']==0,'Provider reference failed');bind(command['log'])
    require(blocked159['nativeCallbackScopeVerified'] and blocked159['preflightFiles']==48 and blocked159['gameJvmExitCode']==-1,'159 actual game blocker differs')
    require(session['interactiveJavaReference']==binding(ROOT/'artifacts/minecraft-interactive-java-reference-v2.json') and host['source']==binding(ROOT/'native/minecraft-interactive-v1/v2/RealMinecraftStart.java'),'Interactive bridge/source mismatch')
    require('REAL_MINECRAFT real_glfw_opengl_provider_installed' in Path(host['gameLog']['path']).read_text(),'Host did not execute explicit provider path')
    for data in (native,nr,java,jni,blocked,callback,crash158):
        for row in data.get('inputs',[]):bind(row)
        for key in ('source','test','fixture','productionIoAdapter','preservedIoAdapter','preservedIoHeader','receipt'):
            if isinstance(data.get(key),dict) and 'path' in data[key]:bind(data[key])
    require(session['workerDeadlineSeconds']==900 and session['entryHeapMiB']==1024 and session['gameActualMainInvocation'] and session['gameMode']=='official-demo' and not session['gameJarPackaged'] and not session['gameAuthenticationComplete'],'Actual-game candidate mode changed')
    for data in (linked,reference,host,policy,heap,image,direct,core,glue,reader,filenames,reuse,observer,crash):
        for key in ('source','test','builder','wrapper','executable','log','gameLog','stageLog','exitReceipt','generatedHeader','imageHeader','targetDisassembly'):
            if isinstance(data.get(key),dict) and 'path' in data[key]:bind(data[key])
        for row in data.get('inputs',[]):bind(row)
    ipolicy=evidence('minecraft-interactive-policy-v2.json');ihost=evidence('minecraft-interactive-host-v1.json');milestone=evidence('minecraft-title-milestone-1.61.json')
    require(ipolicy['checks']==725 and ipolicy['renderLoopPermanentlyDisarmsForcedTimeout'] and ipolicy['responsiveStartupExtended'] and ihost['interactiveIdleMs']>=15000 and not ihost['launcherAutomaticStopRequested'],'Interactive no-auto-exit references missing')
    require(milestone['consoleTitleVisuallyConfirmed'] and not milestone['nativeGameplayVerified'],'Visual161 milestone missing or overclaimed')
    require(session['interactiveMode']=='interactive' and session['automaticMenuExit'] is False and session['gameplayDeadlineEnabled'] is False and session['startupRecoverySeconds']==900 and session['startupStaleSeconds']==120 and session['telemetryIntervalSeconds']==10 and session['performanceRewrite'] is False,'Interactive policy mismatch')
    oldsource=Path(policy['source']['path']).read_text();newsource=Path(session['minecraftLaunchSource']['path']).read_text()
    def tracebody(text):return text[text.index('extern "C" int ps4java_mc_trace_keep'):text.index('extern "C" void ps4java_mc_json')]
    require(tracebody(oldsource)==tracebody(newsource),'Prior trace-coalescing function changed')
    oldjava=Path(session['glProviderSource']['path']).read_text();newjava=Path(host['source']['path']).read_text()
    def providerbody(text):return text[text.index('    private static AutoCloseable openGlProvider'):text.index('    public static int run(')]
    require(providerbody(oldjava)==providerbody(newjava),'Working GLFW OpenGL provider changed')
    for data in (ipolicy,ihost,milestone):
        for key in ('source','header','test','fixture','receipt','gameLog','control','userCapture'):
            if isinstance(data.get(key),dict) and 'path' in data[key]:bind(data[key])
    # Reuse the exact tested immutable-copy algorithm with only its explicitly
    # named verified ancestor changed from153 to154. No previous bytes mutate.
    oldfreezer=ROOT/'native/gpu/window-delivery-v161/freeze_160.py';newfreezer=HERE/'freeze_161.py'
    expected=oldfreezer.read_text().replace('Reuse hash-verified immutable1.60 copies; freeze every new1.61 input.','Reuse hash-verified immutable1.61 copies; freeze every new1.62 input.').replace('gpu-window-delivery-1.60.json','gpu-window-delivery-1.61.json').replace("prior['appVersion']=='1.60'","prior['appVersion']=='1.61'")
    require(newfreezer.read_text()==expected,'Preservation implementation changed beyond selected ancestor')
    reuse=evidence('gpu-freeze-reference-1.54-ancestor153.json');require(reuse['checks']==5 and reuse['tamperedCopyRejected'] and reuse['reusedCopyRehashed'],'Immutable-copy tests missing')
    bind(binding(oldfreezer));bind(binding(newfreezer))
    proof.update(realGameLaunchContractVerified=True,previousRuntimePayloadsPreserved=64,changedGameBridgePayloads=0,changedInteractiveBridgePayloads=1,addedSocketPayloads=0,callbackScopeHostChecks=34,socketNativeChecks=73,socketJavaChecks=35,socketJniCases=8,sourceTextChecks=22,memoryGateChecks=82,directCoreChecks=103,directGlueChecks=29,observationPolicyChecks=1000046,
        gameContentActivation=binding(ROOT/'artifacts/minecraft-launch-content-delivery-v1.json'),consoleTested=False,nativeTitleVerified=False)



def validation_checkpoint(path,out):
    # Reuse only a completed, hash-bound full validation of this exact package.
    # The immutable freezer still rehashes every admitted byte range, including
    # prior snapshots, before upload. No mtime-only or assumed source match.
    path=Path(path).resolve();require(path.is_relative_to(Path('D:/PS4-Java-Builds/gpu-window-delivery-1.62').resolve()) and path.name=='stage-validation.json','Unscoped validation checkpoint')
    proof=read(path);require(proof['status']=='passed_native_java_gpu_package_validation' and proof['appVersion']==VERSION and proof['selfOelfTlsLifecycleVerified'] is True and proof['completeSessionSourceClosureReverified'] is True,'Incomplete validation checkpoint')
    require(proof['validator']==binding(HERE/'stage.py'),'Checkpoint validator source changed')
    report=read(REPORT);require(proof['packageReport']==binding(REPORT) and proof['package']==report['package'] and proof['buildId']==report['buildId'],'Checkpoint belongs to another package')
    require(binding(report['package']['path'])==report['package'],'Validated package bytes changed')
    session=read(report['sessionReport']['path']);require(binding(report['sessionReport']['path'])==report['sessionReport'],'Validated session changed')
    require(proof['packageInputsVerified']==len(report['inputs']) and proof['sessionSourceInputsVerified']==len(session['inputs']) and proof['payloadFilesVerified']==report['packageValidation']['fileCount'],'Checkpoint inventory mismatch')
    rows={}
    def admit(row):
        q=Path(row['path']).resolve();require(q not in rows or rows[q]==row,'Conflicting frozen input binding');rows[q]=row
    for row in report['inputs']+session['inputs']:admit(row)
    # Every row is later admitted through the full-byte immutable freezer.
    for k in ('package','sourceExecutable','convertedOelf','eboot','privateValidator','gp4','embeddedMetadata','embeddedBuildManifest','gpuBuildReport','gpuLinkReport','gpuSourceFetchReport','traceIdentityHeader','sessionReport','jvmRuntimeBuild','javaRunnerBuild'):admit(report[k])
    for item in report['packageValidation']['files']:admit(item['staged'])
    for q in (path,REPORT,Path(__file__),HERE/'stage.py',HERE/'package.py',ROOT/'native/gpu/stage.py',ROOT/'native/gpu/v107/package.py'):admit(binding(q))
    copy=dict(proof,validator=binding(__file__),fullValidationCheckpoint=binding(path),checkpointValidator=proof['validator'],immutableFullByteReverificationRequiredBeforeUpload=True)
    print('Reusing completed full-package validation; rehashing all immutable copies before upload',flush=True)
    return report,copy,rows

def main():
    require((ROOT/'artifacts/minecraft-direct-vm-policy-reference-v1.json').is_file(),'Scoped direct-memory gates must pass before156 delivery')
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--upload',action='store_true');parser.add_argument('--validated-checkpoint',type=Path);parser.add_argument('--host',default='192.168.1.18');parser.add_argument('--port',type=int,default=2121);args=parser.parse_args()
    target=ROOT/'artifacts/gpu-window-delivery-1.62.json';require(not target.exists(),'Existing delivery receipt; no overwrite/retry')
    out=Path('D:/PS4-Java-Builds/gpu-window-delivery-1.62')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    report,proof,rows=validation_checkpoint(args.validated_checkpoint,out) if args.validated_checkpoint else validate(out)
    print('Checking launch contract and repair evidence',flush=True)
    launch_gate(report,proof,rows)
    print('Launch contract and repair evidence passed',flush=True)
    proofpath=out/'stage-validation.json';proofpath.write_text(json.dumps(proof,indent=2)+'\n');rows[proofpath.resolve()]=binding(proofpath)
    for path in (Path(__file__),HERE/'record-v2.py',ROOT/'docs/native-minecraft-interactive-1.62-build.md'):
        rows[path.resolve()]=binding(path)
    base.PACKAGE_SHA=report['package']['sha256'];base.PACKAGE_BYTES=report['package']['bytes'];base.REPORT_SHA=binding(REPORT)['sha256'];base.REMOTE=REMOTE
    base.RECORD_NAME=re.compile(r'v162-[0-9]{1,20}-(?:trace\.jsonl|summary\.json|fault\.json|driver\.log|minecraft-exit\.json|pregame\.json|minecraft\.log|memory\.jsonl|telemetry\.jsonl)');base.MAX_RECORD_BYTES=8*1024*1024
    freezer=load('game162_immutable_copies',HERE/'freeze_161.py')
    print('Freezing162 verified inputs and external-content hashes',flush=True)
    index,indexpath=freezer.freeze(out,report,rows,base)
    print('Preserved '+str(index['preservedFileCount'])+' verified files; starting FTP upload/readback',flush=True)
    source=Path(next(row['preservedPath'] for row in index['files'] if row['originalPath']==report['package']['path']))
    receipt=dict(schema=1,status='actual_game_candidate_frozen_pending_upload',appVersion=VERSION,probe=PROBE,buildId=report['buildId'],titleId=report['titleId'],contentId=report['contentId'],
        package=report['package'],packageReport=binding(REPORT),sessionReport=report['sessionReport'],preservedPackage=binding(source),preservationIndex=binding(indexpath),
        driverArchive=report['driverArchive'],eglArchives=report['eglArchives'],eglArchiveSetSha256=report['eglArchiveSetSha256'],stageValidation=proof,
        receiver=binding(HERE/'record-v2.py'),gameContentActivation=binding(ROOT/'artifacts/minecraft-launch-content-delivery-v1.json'),
        remotePackage=REMOTE,endpoint=args.host+':'+str(args.port),uploadStarted=False,transferVerified=False,
        consoleTested=False,nativeTitleVerified=False,nativePlay=False,gameMode='official-demo',workerDeadlineSeconds=900,
        sourceProvenanceStatus=report['sourceProvenanceStatus'],publicBinaryRedistributionReady=False,reproducibleSourceBuildEstablished=False)
    if args.upload:
        try:
            with FTP(timeout=60) as ftp:
                ftp.connect(args.host,args.port);ftp.login();ftp.voidcmd('TYPE I');base.upload(ftp,source,out,receipt,index,indexpath,time.monotonic()+900)
        except Exception as problem:
            receipt.update(status='actual_game_candidate_upload_failed',error=str(problem));(out/'delivery-report.json').write_text(json.dumps(receipt,indent=2)+'\n');raise
        receipt['status']='actual_game_candidate_uploaded_and_full_readback_verified'
        target.write_text(json.dumps(receipt,indent=2)+'\n')
    (out/'delivery-report.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(dict(status=receipt['status'],report=str(target if args.upload else out/'delivery-report.json'))),flush=True)

if __name__=='__main__':main()

