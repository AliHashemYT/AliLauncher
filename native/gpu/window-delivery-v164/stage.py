"""Validate, freeze, and optionally upload only Java/GPU1.64 with full readback.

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
REPORT=ROOT/'artifacts/gpu-java-package-1.64.json'
REMOTE='/data/pkg/PS4-Java-GPU-Probe-1.64.pkg'
VERSION='1.64'
PROBE='native-java-gpu-window-v164'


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
            report['workerDeadlineSeconds']==900 and report['staticBindings']==4433 and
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
    require(definitions['status']=='passed' and definitions['jniEntries']==len(jni_names)==len(set(jni_names))==4433 and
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
    require(set(report['worldIoPayloads'])=={'runtime/ps4-world-storage-probe.jar'} and not runtime_targets&set(report['worldIoPayloads']),'World storage runtime overlap/count')
    runtime_targets.update(report['worldIoPayloads'])
    require(len(runtime_targets)==69 and set(report['runtimePayloads'])==runtime_targets and {t for t in targets if t.startswith('runtime/')}==runtime_targets,
            'Exact sixty-nine Java runtime payloads required')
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
              'eglArchiveSetSha256':report['eglArchiveSetSha256'],'traceFilename':'v164-N-trace.jsonl',
              'resultFilename':'v164-N-summary.json','faultFilename':'v164-N-fault.json','driverLogFilename':'v164-N-driver.log',
              'traceHeaderSchema':1,'returnedRecordStatus':'native_egl_worker_returned','nativePlatform':'EGL_PLATFORM_ORBIS_MESA',
              'pbufferSize':[640,360],'framebufferSize':[640,360],'openGLConformanceEstablished':False,'javaIntegrated':False,
              'faultCaptureDeferredToJvm':False,'faultFileExpectedEmpty':False,'faultRecordAppVersion':'1.64','nativeFaultCaptureBeforeJvm':True,'faultRestoredBeforeJvm':True,'nativeWindowBeforeJvm':True,'workerDeadlineSeconds':900,
              'javaThreadStackBytes':8388608,'staticBindings':4433,'javaExpectedGLResult':511,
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
    gate=load('world163_exact_delta_gate',HERE/'launch_gate.py')
    gate.check(report,proof,rows,base)


def validation_checkpoint(path,out):
    # Reuse only a completed, hash-bound full validation of this exact package.
    # The immutable freezer still rehashes every admitted byte range, including
    # prior snapshots, before upload. No mtime-only or assumed source match.
    path=Path(path).resolve();require(path.is_relative_to(Path('D:/PS4-Java-Builds/gpu-window-delivery-1.64').resolve()) and path.name=='stage-validation.json','Unscoped validation checkpoint')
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
    target=ROOT/'artifacts/gpu-window-delivery-1.64.json';require(not target.exists(),'Existing delivery receipt; no overwrite/retry')
    out=Path('D:/PS4-Java-Builds/gpu-window-delivery-1.64')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    report,proof,rows=validation_checkpoint(args.validated_checkpoint,out) if args.validated_checkpoint else validate(out)
    print('Checking launch contract and repair evidence',flush=True)
    launch_gate(report,proof,rows)
    print('Launch contract and repair evidence passed',flush=True)
    proofpath=out/'stage-validation.json';proofpath.write_text(json.dumps(proof,indent=2)+'\n');rows[proofpath.resolve()]=binding(proofpath)
    for path in (Path(__file__),HERE/'record-v2.py',ROOT/'docs/native-minecraft-world-1.64-build.md'):
        rows[path.resolve()]=binding(path)
    base.PACKAGE_SHA=report['package']['sha256'];base.PACKAGE_BYTES=report['package']['bytes'];base.REPORT_SHA=binding(REPORT)['sha256'];base.REMOTE=REMOTE
    base.RECORD_NAME=re.compile(r'v164-[0-9]{1,20}-(?:trace\.jsonl|summary\.json|fault\.json|driver\.log|minecraft-exit\.json|pregame\.json|minecraft\.log|memory\.jsonl|telemetry\.jsonl|cpu-benchmarks\.jsonl|diagnostic-recovery\.json)');base.MAX_RECORD_BYTES=8*1024*1024
    freezer=load('game162_immutable_copies',HERE/'freeze_163.py')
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

