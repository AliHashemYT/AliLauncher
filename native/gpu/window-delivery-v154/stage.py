"""Validate, freeze, and optionally upload only Java/GPU1.54 with full readback.

No console control, remote deletion, retry, or overwrite. Package metadata and
every extraction proof are checked before the only permitted STOR.
"""
import argparse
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
REPORT=ROOT/'artifacts/gpu-java-package-1.54.json'
REMOTE='/data/pkg/PS4-Java-GPU-Probe-1.54.pkg'
VERSION='1.54'
PROBE='native-java-gpu-window-v154'


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


base=load('gpu_frozen_staging_helpers',ROOT/'native/gpu/stage.py')
packager=load('gpu_egl_package_helpers',HERE/'package.py')
require,binding,read=base.require,base.binding,base.read


def validate(out):
    print('Validating152 exact package and full source bindings',flush=True)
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
    def verify(row):
        require(type(row) is dict and type(row.get('bytes')) is int and row['bytes']>=0 and
                type(row.get('sha256')) is str and re.fullmatch('[a-f0-9]{64}',row['sha256']), 'Malformed file binding')
        path=Path(row['path']).resolve()
        if path in rows:
            require(rows[path]==row,'Conflicting previously verified input binding')
            return
        require(binding(path)==row, 'Changed EGL package input: '+str(path))
        require(path not in rows or rows[path]==row, 'Conflicting input binding')
        rows[path]=row
    require(len(report['inputs'])==len({r['path'] for r in report['inputs']}) and len(report['inputs'])>300,
            'Duplicate/missing recorded inputs')
    for row in report['inputs']:verify(row)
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
            report['workerDeadlineSeconds']==120 and report['staticBindings']==4424 and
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
    require(definitions['status']=='passed' and definitions['jniEntries']==len(jni_names)==len(set(jni_names))==4424 and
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
    require(len(runtime_targets)==61 and set(report['runtimePayloads'])==runtime_targets and {t for t in targets if t.startswith('runtime/')}==runtime_targets,
            'Exact sixty-one Java runtime payloads required')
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
              'eglArchiveSetSha256':report['eglArchiveSetSha256'],'traceFilename':'v154-N-trace.jsonl',
              'resultFilename':'v154-N-summary.json','faultFilename':'v154-N-fault.json','driverLogFilename':'v154-N-driver.log',
              'traceHeaderSchema':1,'returnedRecordStatus':'native_egl_worker_returned','nativePlatform':'EGL_PLATFORM_ORBIS_MESA',
              'pbufferSize':[640,360],'framebufferSize':[640,360],'openGLConformanceEstablished':False,'javaIntegrated':False,
              'faultCaptureDeferredToJvm':False,'faultFileExpectedEmpty':False,'faultRecordAppVersion':'1.54','nativeFaultCaptureBeforeJvm':True,'faultRestoredBeforeJvm':True,'nativeWindowBeforeJvm':True,'workerDeadlineSeconds':120,
              'javaThreadStackBytes':8388608,'staticBindings':4424,'javaExpectedGLResult':511,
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


def schema_gate(path,rows):
    schema=read(path)
    require(schema['status']=='passed_negative_only_java_gpu_window_receipt_schema' and type(schema['checks']) is int and
            schema['checks']>=50 and all(schema[k] is False for k in ('consoleTested','hardwarePositiveAccepted','realFtpUsed')),
            'Missing receiver/schema proof or excessive claims')
    require(schema['validator']==binding(HERE/'record.py'), 'Changed receiver/schema binding')
    for row in [binding(path),schema['validator'],*schema['inputs']]:
        require(binding(row['path'])==row, 'Changed receiver/schema input')
        rows[Path(row['path']).resolve()]=row
    print('Validating152 preserved component gates and EC delta',flush=True)
    stb_gates=load('gpu_stb_staging_gates',HERE/'phase_gates.py')
    stb_gates.validate(read(REPORT),rows,binding,require)
    for path in (HERE/'README.md',ROOT/'docs/native-gpu-stb-1.54.md'):
        row=binding(path)
        rows[Path(row['path']).resolve()]=row
    bridge_path=ROOT/'artifacts/gpu-java-bridge-reference.json'
    bridge=read(bridge_path)
    require(bridge['status']=='passed_typed_egl_jni_ownership_reference' and bridge['checks']>=100 and
            bridge['consoleTested'] is False and bridge['hardwareRenderingVerified'] is False and
            bridge['adapterSource']==binding(ROOT/'native/gpu/java/opengl_bridge.c'), 'Changed/missing real adapter ownership check')
    for row in [binding(bridge_path),bridge['executable'],*bridge['inputs']]:
        require(binding(row['path'])==row, 'Changed real bridge reference input')
        rows[Path(row['path']).resolve()]=row
    video_path=ROOT/'artifacts/gpu-window-video-reference-1.17.json'
    video=read(video_path)
    require(video['status']=='passed_typed_video_forwarding_reference' and video['checks']>=50 and
            video['consoleTested'] is False and video['hardwarePresentationVerified'] is False, 'Missing actual VideoOut forwarding reference')
    format_path=ROOT/'artifacts/gpu-window-format-reference-1.11.json'
    formatted=read(format_path)
    require(formatted['status']=='passed_actual_window_failure_formatter_reference' and formatted['consoleTested'] is False and
            formatted['hardwarePositiveAccepted'] is False and formatted['reader']==binding(ROOT/'native/gpu/window-delivery/record.py') and
            formatted['formatterSource']==binding(ROOT/'native/gpu/window/window.c'), 'Missing actual C window failure formatter proof')
    # The prior actual-source tests remain applicable only to unchanged functions.
    def function_tail(path,name):
        text=path.read_text()
        return text[text.index(name):]
    # Universal newline decoding permits the copied files' CRLF/LF difference;
    # all C source characters must otherwise match the tested implementation.
    require(binding(ROOT/'native/gpu/window-v117/video_trace.c') in video['inputs'] and
            (ROOT/'native/gpu/window-v117/video_trace.h').read_text()==(ROOT/'native/gpu/window/video_trace.h').read_text() and
            function_tail(ROOT/'native/gpu/window-v117/window.c','void ps4java_gpu_window_json(')==
            function_tail(ROOT/'native/gpu/window/window.c','void ps4java_gpu_window_json('),
            'Inherited actual observer/formatter source changed')
    for data,path in ((video,video_path),(formatted,format_path)):
        for row in [binding(path),data['executable'],*data['inputs']]:
            require(binding(row['path'])==row, 'Changed presentation reference input')
            rows[Path(row['path']).resolve()]=row
    fault_path=ROOT/'artifacts/gpu-window-fault-reference-1.17.json'
    fault=read(fault_path)
    require(fault['status']=='passed_native_fault_and_owned_signal_restore_reference' and fault['cases']==5 and fault['consoleTested'] is False, 'Missing owned signal restoration proof')
    for row in [binding(fault_path),fault['executable'],*fault['inputs']]:
        require(binding(row['path'])==row, 'Changed owned fault/restore input')
        rows[Path(row['path']).resolve()]=row
    # Reuse the completed typed endpoint tests only for identical source text.
    for name in ('dispatch_trace.c','wsi_guard.c','wsi_layout.h'):
        require((ROOT/'native/gpu/window-v117'/name).read_text()==(ROOT/'native/gpu/window-v114'/name).read_text(),
                'Inherited dispatch/guard implementation changed: '+name)
    dispatch_path=ROOT/'artifacts/gpu-window-dispatch-reference-1.14.json'
    dispatch=read(dispatch_path)
    require(dispatch['status']=='passed_actual_dispatch_forwarding_reference' and dispatch['checks']==162 and
            dispatch['calls']==18 and dispatch['traces']==38 and dispatch['consoleTested'] is False and dispatch['hardwarePositiveAccepted'] is False,
            'Missing actual dispatch forwarding reference')
    intercept_path=ROOT/'artifacts/gpu-window-dispatch-interception-1.54.json'
    intercept=read(intercept_path)
    require(intercept['status']=='passed_actual_native_dispatch_interception' and intercept['sourceExecutable']==read(REPORT)['sourceExecutable'] and
            intercept['contextBindDirectCallIntercepted'] is True and intercept['internalImageCallsIntercepted'] is True and intercept['consoleTested'] is False and intercept['faultCauseConfirmed'] is False and
            len(intercept['dispatchTableRelativeRelocations'])==6, 'Missing actual dispatch-table interception proof')
    require({x['target'] for x in intercept['dispatchTableRelativeRelocations']}=={
            '__wrap_wsi_CreateHeadlessSurfaceEXT','__wrap_wsi_GetPhysicalDeviceSurfaceSupportKHR',
            '__wrap_wsi_GetPhysicalDeviceSurfacePresentModesKHR','__wrap_wsi_GetPhysicalDeviceSurfaceCapabilitiesKHR',
            '__wrap_wsi_CreateSwapchainKHR','__wrap_wsi_GetSwapchainImagesKHR'}, 'Dispatch interception target set changed')
    for data,path in ((dispatch,dispatch_path),(intercept,intercept_path)):
        for row in [binding(path),*data['inputs'],*([data['executable']] if 'executable' in data else [])]:
            require(binding(row['path'])==row, 'Changed actual dispatch reference input')
            rows[Path(row['path']).resolve()]=row
    guard_path=ROOT/'artifacts/gpu-window-wsi-guard-reference-1.14.json';guard=read(guard_path)
    require(guard['status']=='passed_actual_wsi_preflight_reference' and guard['cases']==33 and guard['checks']==980 and
            guard['consoleTested'] is False and guard['hardwarePositiveAccepted'] is False, 'Missing actual WSI guard failure reference')
    layout_path=ROOT/'artifacts/gpu-window-layout-1.17.json';layout=read(layout_path)
    require(layout['status']=='passed_public_mesa_target_layout_derivation' and layout['consoleTested'] is False and
            len(layout['values'])==30 and layout['header']==binding(ROOT/'native/gpu/window-v117/wsi_layout.h'), 'Missing public native Mesa ABI derivation')
    for data,path in ((guard,guard_path),(layout,layout_path)):
        for row in [binding(path),*data['inputs'],*([data['executable']] if 'executable' in data else [])]:
            require(binding(row['path'])==row, 'Changed WSI guard/layout input')
            rows[Path(row['path']).resolve()]=row
    service_path=ROOT/'artifacts/gpu-video-service-reference-1.17.json';service=read(service_path)
    require(service['status']=='passed_actual_video_service_initialization_reference' and service['checks']==48 and
            service['cases']==4 and service['realFirmwareCalled'] is False and service['consoleTested'] is False and
            binding(ROOT/'native/gpu/window-v117/video_init.c') in service['inputs'], 'Missing actual VideoOut service reference')
    for data,path in ((service,service_path),
                      (read(ROOT/'artifacts/gpu-video-service-comparison-1.15.json'),ROOT/'artifacts/gpu-video-service-comparison-1.15.json'),
                      (read(ROOT/'artifacts/gpu-window-console-1.16-success.json'),ROOT/'artifacts/gpu-window-console-1.16-success.json')):
        for row in [binding(path),*data['inputs'],*([data['executable']] if 'executable' in data else [])]:
            require(binding(row['path'])==row, 'Changed VideoOut startup comparison/reference input')
            rows[Path(row['path']).resolve()]=row
    startup_path=ROOT/'artifacts/gpu-video-startup-link-1.54.json';startup=read(startup_path)
    require(startup['status']=='passed_actual_linked_video_service_startup_order' and
            startup['sourceExecutable']==read(REPORT)['sourceExecutable'] and startup['videoOutInitializedBeforeWorker'] is True and
            startup['rawVideoOpenReturnObservedBeforeMutex'] is True and startup['consoleTested'] is False,
            'Missing actual linked VideoOut startup proof')
    for row in [binding(startup_path),*startup['inputs']]:
        require(binding(row['path'])==row, 'Changed actual VideoOut startup proof')
        rows[Path(row['path']).resolve()]=row
    for name in ('gpu-glfw-v117-native-build.json','gpu-glfw-v117-reference.json'):
        path=ROOT/'artifacts'/name;data=read(path)
        require(data['consoleTested'] is False and data['nativePlay'] is False, 'GLFW build/reference overclaims scope')
        if name.endswith('-reference.json'):
            require(data['status']=='passed_actual_glfw_native_egl_routing_reference' and data['checks']>=100 and
                    data['partialCleanupFailure']['status']=='passed_actual_glfw_partial_cleanup_quarantine' and
                    data['normalCleanupFailure']['status']=='passed_actual_glfw_normal_cleanup_quarantine' and
                    data['hardwarePresentationVerified'] is False, 'Missing actual GLFW routing/cleanup reference')
        else:
            require(data['status']=='compiled_and_strict_linked_native_gpu_glfw_foundation' and data['requiredJavaFunctions']==117 and
                    data['softwareContextFallbackAllowed'] is False and data['upstreamPortableSourcesUnchanged'] is True and
                    data['archive']==read(ROOT/'artifacts/gpu-java-window-build-1.23.json')['glfwArchive'], 'Changed native GLFW ABI/layout proof')
        for row in [binding(path),*data['inputs'],*([data['executable']] if 'executable' in data else [])]:
            require(binding(row['path'])==row, 'Changed actual GLFW GPU foundation input')
            rows[Path(row['path']).resolve()]=row
    retention_path=ROOT/'artifacts/gpu-egl-entrypoint-retention-reference-1.09.json'
    retention=read(retention_path)
    require(retention['status']=='passed_native_dispatch_retention_static_comparison' and
            retention['retainedActualNativeEntrypoints']==602 and retention['console1_09Tested'] is False and
            retention['crashCauseHardwareConfirmed'] is False, 'Missing native retention comparison')
    for row in [binding(retention_path),*[r['linkReport'] for r in retention['versions']],*[r['sourceExecutable'] for r in retention['versions']]]:
        require(binding(row['path'])==row, 'Changed native retention comparison input')
        rows[Path(row['path']).resolve()]=row
    observer_path=ROOT/'artifacts/gpu-java-window-observer-reference-1.18.json'
    observer=read(observer_path)
    require(observer['status']=='passed_actual_java_window_observer_reference' and observer['checks']>=75 and observer['consoleTested'] is False and binding(ROOT/'native/gpu/java-window-v118/java_window.cpp') in observer['inputs'], 'Missing actual JNI window evidence guard reference')
    for row in [binding(observer_path),*observer['inputs']]:
        require(binding(row['path'])==row,'Changed JNI window observer reference')
        rows[Path(row['path']).resolve()]=row
    actual_session=read(read(REPORT)['sessionReport']['path'])
    actual_fault=Path(actual_session['outputDirectory'])/'fault.c'
    require(actual_fault.read_text().replace('1.54','1.17')==(ROOT/'native/gpu/window-v117/fault.c').read_text(),
            'Owned native signal handler changed beyond its new version identity')
    rows[actual_fault.resolve()]=binding(actual_fault)
    for name in ('gpu-audio-observer-reference-1.19.json','gpu-audio-link-reference-1.54.json','gpu-audio-tls-reference-1.54.json','openal-lwjgl-java-reference-1.19.json','openal-lwjgl-java-reference-1.20.json','openal-embedded-thread-destructor-reference.json'):
        p=ROOT/'artifacts'/name;data=read(p)
        require(data['consoleTested'] is False,'PC audio reference exceeds scope')
        if name.startswith('gpu-audio-observer'):require(data['status']=='passed_actual_audio_observer_reference' and len(data['cases'])==8,'Missing actual observer failure checks')
        if name.startswith('gpu-audio-link'):require(data['status']=='passed_actual_audio_mixer_pcm_interception' and data['sourceExecutable']==read(REPORT)['sourceExecutable'] and data['mixerOpenWriteCloseIntercepted'] and data['realPcmCallsPreserved'],'Missing actual OpenAL interception proof')
        if name.startswith('gpu-audio-tls'):require(data['status']=='passed_actual_audio_tls_conversion' and data['sourceExecutable']==read(REPORT)['sourceExecutable'] and data['originalActualMismatchRejected'] and data['loaderTlsAlignment']==32,'Missing actual converted TLS compatibility check')
        if name.startswith('openal-lwjgl-java'):require(data['status']=='passed_real_java_lwjgl_openal_audioout_reference' and len(data['cases'])==3,'Missing actual Java OpenAL reference')
        if name.startswith('openal-lwjgl-session'):require(data['status']=='passed_real_java_lwjgl_openal_audioout_reference' and len(data['cases'])==3,'Missing joined Java OpenAL worker reference')
        if name.startswith('openal-embedded-thread'):require(data['status']=='passed_real_thread_destructor_reference' and data['samePrivateProductionSourceExecuted'],'Missing real destructor checks')
        for row in [binding(p),*data['inputs']]:
            require(binding(row['path'])==row,'Changed audio reference input')
            rows[Path(row['path']).resolve()]=row
    session_archive=read(read(REPORT)['sessionReport']['path'])['audioOutArchive']
    for name in ('gpu-openal-semaphore-build-1.21.json','gpu-openal-semaphore-reference-1.21.json','gpu-elf-fast-reference-1.21.json','gpu-openal-shutdown-grammar-reference-1.54.json','gpu-openal-scoped-link-reference-1.54.json'):
        p=ROOT/'artifacts'/name;data=read(p)
        if name.startswith('gpu-openal-semaphore-build'):
            require(data['status']=='compiled_private_openal_native_semaphore_candidate' and data['audioOutArchive']==session_archive and data['globalSdkInterposition'] is False and len(data['changedMembers'])==3 and data['semAbiBytes']==32 and data['thisOpenalRoutingConsoleTested'] is False,'Scoped OpenAL native candidate changed')
            for output in ('audioOutArchive','traceManifest','patchManifest'):
                row=data[output];require(binding(row['path'])==row,'Changed scoped OpenAL output');rows[Path(row['path']).resolve()]=row
        elif name.startswith('gpu-openal-semaphore-reference'):
            require(data['status']=='passed_scoped_openal_callback_and_error_reference' and type(data['cases']) is int and data['cases']==10 and data['consoleTested'] is False and data['errnoSideEffectInjected']=='trace callback deliberately sets errno=EDOM; actual native entry and wrapper result errno remain correct' and data['nativeBuild']==binding(ROOT/'artifacts/gpu-openal-semaphore-build-1.21.json'),'Missing actual scoped semaphore failure reference')
        elif name.startswith('gpu-openal-shutdown'):
            require(data['status']=='passed_low_level_openal_shutdown_grammar_reference' and data['validator']==binding(HERE/'record.py') and data['consoleTested'] is False and data['completeHardwareReceiptConstructed'] is False,'Missing scheduler/error grammar checks')
        elif name.startswith('gpu-openal-scoped-link'):
            require(data['status']=='passed_actual_elf_openal_kernel_semaphore_routing' and data['sourceExecutable']==read(REPORT)['sourceExecutable'] and data['scopedOpenalFunctions']==5 and data['globalSdkSemaphoreInterposed'] is False,'Missing final scoped semaphore ELF routing')
        else:
            require(data['status']=='passed_bounded_elf_name_extraction_reference' and data['consoleTested'] is False,'Missing bounded ELF parser evidence')
        for row in [binding(p),*data['inputs']]:
            require(binding(row['path'])==row,'Changed1.54 reference input');rows[Path(row['path']).resolve()]=row
    return schema


def main():
    require(not (ROOT/'artifacts/gpu-management-1.54-held.json').exists(),
            'GPU1.54 is held: actual HotSpot JMM backend is disabled. Build and validate a new candidate with real backend support.')
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--validate-only',action='store_true')
    mode.add_argument('--prepare-only',action='store_true')
    mode.add_argument('--upload',action='store_true')
    parser.add_argument('--host',default='192.168.1.18')
    parser.add_argument('--port',type=int,default=2121)
    parser.add_argument('--schema-reference',type=Path,default=ROOT/'artifacts/gpu-window-schema-reference-1.54.json')
    args=parser.parse_args()
    out=Path('D:/PS4-Java-Builds/gpu-window-delivery-1.54')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    report,proof,rows=validate(out)
    schema=schema_gate(args.schema_reference,rows)
    proof.update(schemaReference=binding(args.schema_reference),receiptSchemaChecks=schema['checks'])
    path=out/'stage-validation.json';path.write_text(json.dumps(proof,indent=2)+'\n');rows[path.resolve()]=binding(path)
    if not args.prepare_only and not args.upload:
        target=ROOT/'artifacts/gpu-window-stage-reference-1.54.json';target.write_text(json.dumps(proof,indent=2)+'\n')
        print(json.dumps({'status':proof['status'],'report':str(target)}));return
    base.PACKAGE_SHA=report['package']['sha256'];base.PACKAGE_BYTES=report['package']['bytes']
    base.REPORT_SHA=binding(REPORT)['sha256'];base.REMOTE=REMOTE
    base.RECORD_NAME=re.compile(r'v154-[0-9]{1,20}-(?:trace\.jsonl|summary\.json|fault\.json|driver\.log)')
    base.MAX_RECORD_BYTES=2*1024*1024
    freezer=load('gpu123_immutable_preservation_reuse',HERE/'freeze_153.py')
    freeze_proof_path=ROOT/'artifacts/gpu-freeze-reference-1.54-ancestor153.json'
    freeze_proof=read(freeze_proof_path)
    require(freeze_proof['status']=='passed_immutable_preservation_reuse_reference' and freeze_proof['checks']==5 and freeze_proof['reusedCopyRehashed'] and freeze_proof['tamperedCopyRejected'],'New ancestor reuse reference missing')
    for row in [binding(freeze_proof_path),*freeze_proof['inputs']]:
        require(binding(row['path'])==row,'Changed latest-ancestor reference');rows[Path(row['path']).resolve()]=row
    print('Freezing152 verified inputs; transfer follows',flush=True)
    index,index_path=freezer.freeze(out,report,rows,base)
    source=Path(next(r['preservedPath'] for r in index['files'] if r['originalPath']==report['package']['path']))
    receipt={'schema':1,'status':'native_java_gpu_frozen_pending_upload','createdAtUtc':base.utc(),
        'titleId':report['titleId'],'contentId':report['contentId'],'appVersion':VERSION,'probe':PROBE,'buildId':report['buildId'],
        'driverArchive':report['driverArchive'],'eglArchives':report['eglArchives'],'eglArchiveSetSha256':report['eglArchiveSetSha256'],
        'faultRecordAppVersion':'1.54','nativeFaultCaptureBeforeJvm':True,'faultRestoredBeforeJvm':True,'nativeWindowBeforeJvm':True,'jvmOwnsSignalSetup':True,'workerDeadlineSeconds':120,
        'supportNoticesBuild':report['supportNoticesBuild'],'minecraftNoticesBuild':report['minecraftNoticesBuild'],'privateFixturePackage':True,'publicBinaryRedistributionReady':False,**{key:report[key] for key in packager.MINECRAFT_FIELDS},'nativeInitializationBuild':report['nativeInitializationBuild'],'nativeInitializationReference':report['nativeInitializationReference'],'nativeInitializationArchive':report['nativeInitializationArchive'],'nativeInitializationBindings':report['nativeInitializationBindings'],'managementImageBuild':report['managementImageBuild'],'classLoadLogPath':report['classLoadLogPath'],'classLoadLogOption':report['classLoadLogOption'],'classLoadLogCollectionLimit':report['classLoadLogCollectionLimit'],
        'package':report['package'],'packageReport':binding(REPORT),'preservedPackage':binding(source),
        'preservationIndex':binding(index_path),'stageValidation':proof,'remotePackage':REMOTE,'endpoint':args.host+':'+str(args.port),
        'schemaReference':binding(args.schema_reference),'sourceProvenanceStatus':report['sourceProvenanceStatus'],
        'reproducibleSourceBuildEstablished':False,'uploadStarted':False,'transferVerified':False,
        'consoleTested':False,'gpuAccelerated':False,'openGL32Verified':False,'openGLConformanceEstablished':False,
        'videoOutPresented':False,'javaIntegrated':False,'nativePlay':False,
        'remoteOverwriteGuard':'Successful listing and absent SIZE before STOR; FTP offers no atomic exclusive-create guarantee',
        'associationLimit':'Exact new build/run/archive identities plus frozen package full readback; installed executable, firmware and record origin remain unattested.'}
    target=ROOT/'artifacts/gpu-window-delivery-1.54.json'
    if args.upload:
        require(not target.exists(), 'Existing EGL delivery receipt; refusing retry or overwrite')
        try:
            with FTP(timeout=60) as ftp:
                ftp.connect(args.host,args.port);ftp.login();ftp.voidcmd('TYPE I')
                base.upload(ftp,source,out,receipt,index,index_path,time.monotonic()+900)
            receipt['status']='uploaded_native_java_gpu_probe_frozen_and_readback_verified'
        except (OSError,ValueError,error_perm) as error:
            receipt.update(status='native_java_gpu_upload_or_readback_failed',error=str(error),preservationIndex=binding(index_path))
            (out/'delivery-report.json').write_text(json.dumps(receipt,indent=2)+'\n');raise
        target.write_text(json.dumps(receipt,indent=2)+'\n')
    local=out/'delivery-report.json';local.write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({'status':receipt['status'],'report':str(target if args.upload else local),
                      'packageSha256':report['package']['sha256'],'packageBytes':report['package']['bytes']}))


if __name__=='__main__':
    main()
