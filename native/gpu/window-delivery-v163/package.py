"""Build and independently check the native Java/GPU 1.63 package.

All output is private to a new D: run. Frozen source, runtime and package
receipts remain read-only. This script neither uploads nor runs the package.
"""
import ast
from datetime import datetime, timezone
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).parent
BASE = ROOT/'native/gpu/v107/package.py'
BASE_SHA = '725b1cf886c909257d8d6851632ad7a75efa3b60583d5e41a701a3e9da9f04a8'
spec = importlib.util.spec_from_file_location('gpu_java_package_algorithms', BASE)
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
base.VERSION = VERSION = '1.63'
ELF_FAST_PATH=ROOT/'native/gpu/elf-fast-v163/elf_fast.py'
_fast_spec=importlib.util.spec_from_file_location('elf_fast_122',ELF_FAST_PATH)
elf_fast=importlib.util.module_from_spec(_fast_spec);_fast_spec.loader.exec_module(elf_fast)
PROBE = 'native-java-gpu-window-v163'
MINECRAFT_FIELDS=('runtimeImageBuild','minecraftLibraryReference','minecraftSessionReference','minecraftSessionSource','minecraftSessionObject','minecraftPayloads','minecraftLibraryJar','minecraftLibraryCount','minecraftExpectedMask','minecraftExpectedChecks','supportReference','supportSessionReference','supportObjectBuild','supportSource','supportObject','supportPayloads','supportProbeJar','supportLibraryCount','supportAddedLibraryCount','supportExpectedMask','supportExpectedChecks','nettyAllocationPolicy','timezoneBuild','timezoneReference','timezoneData','timezonePayloads','timezonePreflight','sourcePatch','vmOrJavaProbeChanged','timezonePropertyOverrideAdded','nioRuntimeBuild','nioJavaReference','nioSessionReference','nioSessionSource','nioSessionObject','nioPayloads','nioProbeJar','nioExpectedMask','nioExpectedCounts','previousFailedSession','firstInitFailureReference','bsdProviderReference','xmlImageBuild','xmlVmBuild','xmlSessionReference','xmlSessionSource','xmlSessionObject','xmlPayloads','xmlExpectedChecks','xmlPreviousSession','xmlPatch','inetRuntimeBuild','inetPreviousSession','inetPatch','selectorRuntimeBuild','selectorProbeBuild','selectorWakeupReference','selectorSessionReference','selectorSessionSource','selectorSessionObject','selectorPayloads','selectorExpectedChecks','selectorPreviousSession','selectorPatch','tcpRuntimeBuild','tcpProbeBuild','tcpSessionReference','tcpSessionSource','tcpSessionObject','tcpPayloads','tcpExpectedChecks','tcpPreviousSession','tcpPatch','optionsRuntimeBuild','optionsProbeBuild','optionsSessionReference','optionsSessionSource','optionsSessionObject','optionsPayloads','optionsExpectedChecks','optionsPreviousSession','optionsPatch','audioFormatImageBuild','audioFormatVmBuild','audioFormatSessionReference','audioFormatSessionSource','audioFormatSessionObject','audioFormatPayloads','audioFormatExpectedChecks','audioFormatPreviousSession','audioFormatPatch','zipfsImageBuild','zipfsVmBuild','zipfsSessionReference','zipfsSessionSource','zipfsSessionObject','zipfsPayloads','zipfsExpectedChecks','zipfsPreviousSession','zipfsPatch','mutationRuntimeBuild','mutationPreviousSession','mutationPatch','realpathRuntimeBuild','realpathPreviousSession','realpathPatch')+ ('heapVmBuild', 'heapPolicyReference', 'heapPreviousSession', 'heapPatch')+ ('entryHashReference', 'entryHashPreviousSession', 'entryHashPatch')+ ('networkPrerequisiteReference', 'networkPrerequisiteSource', 'networkPrerequisiteObject', 'networkPrerequisitePayloads', 'networkPrerequisitePreviousSession', 'networkPrerequisitePatch', 'networkDnsExpectedChecks', 'networkNativePrngExpectedChecks')+ ('entryProbeReference', 'entrySessionReference', 'entrySessionSource', 'entrySessionObject', 'entryPayloads', 'entryClient', 'entryClientTarget', 'entryExpectedChecks', 'entryHeapMiB', 'entryPreviousSession', 'entryPatch')
MINECRAFT_FIELDS += ('ecImageBuild', 'ecVmBuild', 'ecImageGateReference', 'ecSessionReference', 'ecSessionSource', 'ecSessionObject', 'ecPayloads', 'ecExpectedChecks', 'ecPreviousSession', 'ecPreviousAccepted', 'ecPatch')
MINECRAFT_FIELDS += ('tlsReference', 'tlsSessionReference', 'tlsSessionSource', 'tlsSessionObject', 'tlsPayloads', 'tlsExpectedMask', 'tlsExpectedChecks', 'tlsExpectedCheckpoints', 'tlsPreviousSession', 'tlsPreviousAccepted', 'tlsPatch')
MINECRAFT_FIELDS += ('minecraftLaunchPayloads','minecraftLaunchReference','minecraftLaunchSource','minecraftLaunchObject','minecraftContentManifest','minecraftPreflightFiles','minecraftExpectedPreflightFiles','minecraftLaunchPatch','gameActualMainInvocation','gameMode','gameAuthenticationComplete','gameJarPackaged','gameInputsExternal','normalGameShutdownUsesJniExitHook','gameTitleVerified','previousAcceptedConsole')
MINECRAFT_FIELDS += ('gameDirectBackendObjects','gameDirectCoreReference','gameDirectGlueReference','gameDirectPreviousSession','gameDirectSessionPatch','gameDirectAuditMiB','gameAnonymousAuditMiB','gameDirectRoutingThresholdMiB','gameDirectExecutableHeap','gameDirectTraceOverrideStrong')
MINECRAFT_FIELDS += ('memoryReuseReference','memoryObserverReference','memoryObserverSource','memoryObserverObject','memoryObservationWrappers','previousCrash','all510VmMembersUnchangedFrom156','heapTrimmedPagesNoLongerClaimed','gameDirectHeapSnapshotBeforeAndAfterAudit')
MINECRAFT_FIELDS += ('phaseTraceReference', 'phaseTraceSource', 'phaseTraceObject', 'phaseTracePreviousSession', 'phaseTracePreviousCapture', 'phaseTracePatch', 'phaseTracePolicy')
MINECRAFT_FIELDS += ('socketNativeBuild','socketNativeReference','socketJavaReference','socketSessionSource','socketSessionObject','socketNativeObject','socketPayloads','socketExpectedChecks','socketExpectedMask','socketPreviousSession','socketPreviousBlocked','socketSourcePatches','socketTableSource','socketTableObject','previousRegistry')
MINECRAFT_FIELDS += ('callbackScopeSource','callbackScopeObject','callbackScopeReference','callbackPreviousSession','callbackPreviousCrash','callbackObservationWrap','pregameSnapshotRequired','callbackSourcePatches')
MINECRAFT_FIELDS += ('glProviderHostReference','glProviderPreviousSession','glProviderPreviousBlocked','glProviderSource','glProviderSourcePatches')
MINECRAFT_FIELDS += ('durabilityNativeBuild','durabilityNativeReference','durabilityJavaReference','durabilitySessionReference','durabilitySessionSource','durabilitySessionObject','durabilityNativeObjects','durabilityPayloads','durabilityExpectedChecks','durabilityPreviousSession','durabilityPreviousBlocked','durabilitySourcePatches','durabilityTableSource','durabilityTableObject')
MINECRAFT_FIELDS += ('interactiveJavaReference','interactiveHostReference','interactivePolicyReference','interactiveMilestone','interactivePreviousSession','interactiveNewObjects','interactiveMode','automaticMenuExit','gameplayDeadlineEnabled','startupRecoverySeconds','startupStaleSeconds','gameplayHangRecovery','telemetryIntervalSeconds','telemetryMaxRecords','performanceRewrite','interactiveSourcePatches')
MINECRAFT_FIELDS += ('worldImageBuild', 'worldVmBuild', 'worldJavaReference', 'worldHostReference', 'worldReloadReference', 'worldBlockedEvidence', 'cursorReference', 'profilerReference', 'permissionReference', 'worldAddedObjects', 'worldSourcePatches', 'cursorVisibleCandidate', 'profileCpuWallCalls', 'executionPermissionCandidateOnly', 'generatedCodeExecuted', 'jitEnabled', 'performanceImprovementMeasured', 'vmPreservedMembers', 'vmChangedMembers', 'priorRegistryRowsPreserved', 'previousRuntimePayloadsPreserved', 'changedRuntimePayloads', 'worldIoNativeBuild', 'worldIoNativeReference', 'worldIoJavaReference', 'worldIoSessionSource', 'worldIoSessionObject', 'worldIoObject', 'worldIoTableSource', 'worldIoTableObject', 'worldIoPayloads', 'worldIoExpectedChecks', 'worldIoPreviousDraft', 'worldIoSourcePatches', 'addedRegistryRows', 'addedRuntimePayloads')
require, binding = base.require, base.binding
FROZEN = Path('D:/PS4-Java-Builds/diagnostics-1.34')
OPENJDK_REV = '4393b4c31a406bdf46aea1c092c1828846a5b962'
LWJGL_REV = 'ad602750ad87939276d1889b28a757061e90715b'
TEXT_SUFFIXES = {'.c','.h','.cpp','.hpp','.cc','.cxx','.hxx','.s','.asm','.py','.java',
                 '.ld','.ini','.def','.x','.json','.ps1','.sh','.bat','.md','.txt','.xml',
                 '.cmake','.mako','.in','.properties','.jsonl','.su','.rsp'}


def method_source(name):
    text = BASE.read_text(encoding='utf-8')
    cls = next(n for n in ast.parse(text).body if isinstance(n,ast.ClassDef) and n.name=='PackageBuild')
    node = next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name==name)
    lines = ast.get_source_segment(text,node).splitlines()
    return lines[0]+'\n'+'\n'.join(line[4:] if line.startswith('    ') else line for line in lines[1:])+'\n'


def adapted_method(name, replacements):
    text = method_source(name)
    for old,new in replacements.items():
        require(text.count(old)==1,'Changed frozen packaging algorithm anchor: '+old)
        text=text.replace(old,new)
    context=dict(vars(base),HERE=HERE,PROBE=PROBE)
    exec(compile(text,str(HERE/'package.py')+'::'+name,'exec'),context)
    return context[name]


class PackageBuild(base.PackageBuild):
    def __init__(self):
        self.out=Path('D:/PS4-Java-Builds/gpu-java-package-1.63')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
        self.out.mkdir(parents=True)
        self.stage=self.out/'package';self.stage.mkdir()
        self.inputs,self.commands={},[]
        self.phase='bind-java-gpu-session'
        self.report={'schema':1,'status':'native_java_gpu_package_blocked','outputDirectory':str(self.out),
            'titleId':base.TITLE_ID,'contentId':base.CONTENT_ID,'title':base.TITLE,'appVersion':VERSION,'probe':PROBE,
            'openorbis':'0.5.4','targetFirmware':'11.00','experimentalSeparateApplication':True,
            'sourceElfRebuiltOrPatched':False,'softwareFallbackAllowed':False,'consoleTested':False,
            'gpuAccelerated':False,'videoOutPresented':False,'openGL32Verified':False,
            'openGLConformanceEstablished':False,'javaIntegrated':False,'nativePlay':False,
            'originalDriverArchivesPreserved':True,'driverArchivesRebuiltOrPatched':False,
            'faultCaptureDeferredToJvm':False,'faultFileExpectedEmpty':False,'faultRecordAppVersion':'1.63','nativeFaultCaptureBeforeJvm':True,'faultRestoredBeforeJvm':True,'nativeWindowBeforeJvm':True,
            'workerDeadlineSeconds':900,'javaThreadStackBytes':8388608,'jvmOwnsSignalSetup':True,
            'scope':'Static packaging of an embedded Zero Java17/LWJGL session using the native Orbis Zink/EGL GPU backend. No console Java GPU execution, presentation, performance, conformance or gameplay result.',
            'packagingAlgorithmSource':binding(BASE)}
        self.bind(__file__);self.bind(BASE,BASE_SHA);self.bind(ELF_FAST_PATH)

    def private_validator(self):
        source=ROOT/'scripts/verify-ps4-artifacts.py'
        self.report['validatorAlgorithmSource']=self.bind(source)
        text=source.read_text();tree=ast.parse(text)
        functions=('require','region','unpack','parse_elf','validate_lifecycle','validate_tls_layout',
                   'validate_self','validate_oelf','parse_sfo','package_metadata')
        parts=['"""Private Java/GPU validator using the bound public project structural algorithms."""',
               'import hashlib,json,re,struct','from pathlib import Path',
               "ELF_HEADER='<16sHHIQQQIHHHHHH'", "PROGRAM_HEADER='<IIQQQQQQ'", "SELF_ENTRY='<4Q'"]
        for name in functions:
            nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name]
            require(len(nodes)==1,'Missing structural algorithm '+name)
            body=ast.get_source_segment(text,nodes[0])
            if name=='validate_lifecycle':
                old="require(index != 0 and value != 0, 'Undefined lifecycle boundary: ' + text)"
                new="require(index != 0 and (value != 0 or text in ('__fini_array_start', '__fini_array_end')), 'Undefined lifecycle boundary: ' + text)"
                require(body.count(old)==1,'Changed lifecycle validator anchor');body=body.replace(old,new)
            if name=='validate_oelf':
                old="    expected = {'libkernel.prx', 'libSceVideoOut.prx', 'libScePad.prx', 'libSceUserService.prx'}\n    shell_exit_modules = expected | {'libSceSysmodule.prx', 'libSceSystemService.prx'}\n    require(set(needed) in (expected, shell_exit_modules), 'Unexpected/missing diagnostic native import module')"
                new='    expected = '+repr(set(base.MODULES))+"\n    require(set(needed) == expected and len(needed) == "+str(len(base.MODULES))+", 'Unexpected/missing Java GPU native import module')"
                require(body.count(old)==1,'Changed import validator anchor');body=body.replace(old,new)
            parts.append(body)
        generated=self.out/'verify_java_gpu_artifacts.py';generated.write_text('\n\n'.join(parts)+'\n')
        self.report['privateValidator']=self.bind(generated)
        context={};exec(compile(generated.read_text(),str(generated),'exec'),context)
        return context

    def query_imports(self):
        self.phase='query-actual-linked-native-imports'
        result=self.run([base.LLVM/'llvm-readelf.exe','-d',self.elf],'query-source-needed-libraries')
        libraries=re.findall(r'\(NEEDED\)\s+Shared library: \[([^\]]+)\]',result)
        require(libraries and len(libraries)==len(set(libraries)),'Invalid actual DT_NEEDED inventory')
        require(all(re.fullmatch(r'lib[A-Za-z0-9_]+\.so',x) for x in libraries),'Unexpected DT_NEEDED name')
        base.LIBRARIES=libraries;base.MODULES=[x[:-3]+'.prx' for x in libraries]
        self.validator=self.private_validator()
        tables=self.source_elf_tables()
        imports=[r for r in tables['dynamic'].values() if r['name'] and r['section']==0]
        require(imports and all(r['info']>>4 in (1,2) for r in imports),'Unknown undefined symbol binding')
        weak=sorted(r['name'] for r in imports if r['info']>>4==2)
        self.link=dict(self.session,importAudit={'neededLibraries':libraries,'dynamicUndefinedCount':len(imports),
            'optionalWeakUndefined':weak,'missingStrongProviders':None},requestedWorkerStackBytes=self.session['nativeWorkerStackBytes'])
        self.report['originalImportAudit']=dict(self.link['importAudit'],scope='DT_NEEDED and actual dynamic symbol table; exact public SDK providers are independently checked after conversion.')

    def prepare(self):
        lifecycle,lifecycle_row=self.read_report('minecraft-gl-provider-lifecycle-v1.json')
        require(lifecycle['checks']==20 and lifecycle['actualGlfwAndOpenGl'] and lifecycle['ownedProviderReleased'] and lifecycle['existingProviderPreserved'] and lifecycle['replacedProviderPreserved'],'OpenGL provider lifecycle regression')
        self.report['glProviderLifecycleReference']=lifecycle_row
        self.bind(lifecycle['productionSource']['path'],lifecycle['productionSource']['sha256'])
        self.bind(lifecycle['source']['path'],lifecycle['source']['sha256'])
        self.bind(lifecycle['builder']['path'],lifecycle['builder']['sha256'])
        session,row=self.read_report('gpu-java-window-build-1.63-worldio.json');self.session=session
        self.report.update(nativeInitializationBuild=session['nativeInitializationBuild'],nativeInitializationReference=session['nativeInitializationReference'],nativeInitializationArchive=session['nativeInitializationArchive'],nativeInitializationBindings=session['nativeInitializationBindings'],managementImageBuild=session['managementImageBuild'],classLoadLogPath=session['classLoadLogPath'],classLoadLogOption=session['classLoadLogOption'],classLoadLogCollectionLimit=session['classLoadLogCollectionLimit'])
        self.report.update(**{key:session[key] for key in MINECRAFT_FIELDS})
        require(session['status']=='strict_linked_native_java_gpu_session' and session['appVersion']==VERSION and session['probe']==PROBE,
                'Require strict linked Java GPU1.63 identity')
        require(session['staticBindings']==4433 and session['softwareGlBridgeRemoved'] is True and session['softwareMesaArchivesRemoved'] is True,
                'Require preserved real JVM bindings with software renderer removed')
        require(session['nativeWorkerStackBytes']==session['javaThreadStackBytes']==8388608 and session['workerDeadlineSeconds']==900 and session['jvmOwnsSignalSetup'] is True,
                'Changed Java/native stack/deadline/signal policy')
        require(session['nativeFaultCaptureBeforeJvm'] is True and session['faultRestoredBeforeJvm'] is True and
                session['nativeWindowBeforeJvm'] is True, 'Require native presentation/fault capture before JVM')
        require(session['explicitVideoOutModuleInitialization'] is True and session['videoOutInternalModuleId']=='0x80000022' and
                session['videoOutInitializedBeforeWorker'] is True, 'Require explicit VideoOut service initialization before worker')
        require(session['nativeGlfwWindowCandidate'] is True and session['initialWindowClearFlips']==1 and session['expectedVideoFlips']==5,
                'Require genuine GLFW initialization plus four sampled frames')
        require(all(session[k] is False for k in ('consoleTested','javaGpuIntegrationVerified','videoOutPresented','nativePlay')),'Session receipt claims runtime evidence')
        runner,runner_row=self.read_report('lwjgl-opengl-runner-build-1.34.json')
        runtime,runtime_row=self.read_report('openjdk-zero-opengl-candidate.json')
        require(session['javaRunnerBuild']==runner_row and session['jvmRuntimeBuild']==runtime_row and
                runner['runtimeCandidateBuild']['sha256']==runtime_row['sha256'],'Java baseline receipt mismatch')
        require(runner['expectedResult']==511 and runner['workerJoinedBeforeDestroy'] is True and runtime['staticBindings']==4050,
                'Wrong genuine same-VM GL runner')
        actual_row=self.bind(session['actualAudioRuntimeBuild']['path'],session['actualAudioRuntimeBuild']['sha256']);actual=json.loads(Path(actual_row['path']).read_text())
        self.bind(session['nativeStbArchive']['path'],session['nativeStbArchive']['sha256'])
        require(actual['staticBindings']==4433 and actual['baselineBindingsPreserved']==4431 and session['actualGlfwRuntimeBuild']==actual_row and session['activeJvmArchive']==actual['hotspotArchive'],'Actual GLFW/STB JVM binding changed')
        require(actual['baselineCoreJar']==runner['coreJar'] and session['coreJar']==actual['coreJar'], 'STB library allowlist replacement differs from the original core JAR')
        require(session['runtimeImage']==actual['runtimeImage'],'Management image differs from actual VM module build')
        for field in ('glJar','probeJar'):
            require(session[field]==runner[field],'Wrong Java session runtime payload '+field)
        retention=session['nativeEntrypointRetention']
        require(retention['count']==len(retention['symbols'])==602 and retention['missingAfterLink']==[] and
                retention['archiveChanged'] is False and retention['duplicateDefinitionsSuppressed'] is False,
                'Native RADV/common/WSI dispatch retention mismatch')
        archive_set=hashlib.sha256(''.join(r['sha256'] for r in session['eglArchives']).encode('ascii')).hexdigest()
        require(len(session['eglArchives'])==4 and session['eglArchiveSetSha256']==archive_set,'Wrong EGL archive set')
        commands=[r for r in session['commands'] if '-pie' in r['command']]
        require(len(commands)==1 and commands[0]['exitCode']==0,'Missing successful actual PIE link')
        command=commands[0]['command']
        require('--no-undefined' in command and '--allow-multiple-definition' not in command and '--no-inhibit-exec' not in command,
                'Permissive Java GPU link command')
        require(all(command.count(r['path'])==1 for r in session['eglArchives']) and
                command.count(actual['hotspotArchive']['path'])==1 and runtime['bridgeObject']['path'] not in command,
                'Wrong real GPU/JVM archive inclusion or old OSMesa bridge')
        require(not any('softpipe' in x.lower() or 'osmesa_bridge' in x.lower() or 'libosmesa' in x.lower() for x in command),
                'Software renderer is linked')
        self.elf=Path(session['executable']['path']);self.report['sourceExecutable']=self.bind(self.elf,session['executable']['sha256'])
        gpu_link_row=self.bind(session['gpuBaseline']['path'],session['gpuBaseline']['sha256'])
        self.report.update(buildId=session['buildId'],sessionReport=row,gpuLinkReport=gpu_link_row,jvmRuntimeBuild=runtime_row,javaRunnerBuild=runner_row,
            traceIdentityHeader=self.bind(session['identityHeader']['path'],session['identityHeader']['sha256']),
            driverArchive=self.bind(session['driverArchive']['path'],session['driverArchive']['sha256']),
            eglArchives=[self.bind(r['path'],r['sha256']) for r in session['eglArchives']],eglArchiveSetSha256=archive_set,
            nativeEntrypointRetention=retention,requestedWorkerStackBytes=8388608,staticBindings=4433,
            softwareGlBridgeRemoved=True,softwareMesaArchivesRemoved=True)
        self.runner,self.runtime=runner,runtime
        header=Path(session['identityHeader']['path']).read_text()
        for key,value in [('PS4JAVA_GPU_BUILD_ID',session['buildId']),('PS4JAVA_GPU_DRIVER_SHA',session['driverArchive']['sha256']),('PS4JAVA_EGL_ARCHIVE_SET_SHA',archive_set)]:
            require('#define '+key+' "'+value+'"' in header,'Compiled identity header mismatch')
        self.query_imports()
        defined=self.elf_tables['symbols']
        table=Path(actual['tableSource']['path']).read_text()
        jni_names=re.findall(r'\{"([^"]+)"',table)
        require(len(jni_names)==len(set(jni_names))==4433 and all(n in defined and defined[n]['section']!=0 for n in jni_names),
                'Original4050 JNI bindings missing from actual session executable')
        require(all(n in defined and defined[n]['section']!=0 for n in retention['symbols']),'Retained native GPU endpoint missing from session ELF')
        self.report['linkedJniAndGpuDefinitions']={'status':'passed','jniEntries':len(jni_names),'nativeGpuEntries':len(retention['symbols']),
            'tableSource':self.bind(actual['tableSource']['path'],actual['tableSource']['sha256'])}
        self.report['lifecycle']=self.audit_lifecycle()
        self.phase='convert-public-java-gpu-self'
        self.oelf,self.eboot=self.out/'gpu-java-session.oelf',self.stage/'eboot.bin'
        auth_path=ROOT/'native/ps4/self-authinfo.hex';self.bind(auth_path)
        auth_text=auth_path.read_text().strip();require(re.fullmatch(r'[0-9A-Fa-f]{272}',auth_text),'Invalid public AUTHINFO')
        lock_path=ROOT/'native/ps4/dependencies.lock.json';self.bind(lock_path)
        auth_lock=json.loads(lock_path.read_text())['selfAuthentication'];self.auth=bytes.fromhex(auth_text)
        require(hashlib.sha256(self.auth).hexdigest()==auth_lock['sha256'],'Changed public AUTHINFO')
        self.report['selfAuthentication']=auth_lock
        self.run([base.SDK/'bin/windows/create-fself.exe','-in',self.elf,'-out',self.oelf,'--eboot',self.eboot,
                  '--paid','0x3800000000000011','--authinfo',auth_text],'convert-public-java-gpu-fself')
        self.report.update(convertedOelf=self.bind(self.oelf),eboot=self.bind(self.eboot))
        self.report['oelfStructure']=self.validator['validate_oelf'](self.oelf)
        self.report['tls']=self.validator['validate_tls_layout'](self.elf,self.oelf)
        self.report['selfStructure']=self.validator['validate_self'](self.eboot,self.oelf,True,self.auth)
        self.audit_converted_imports()
        self.report['originalImportAudit']['missingStrongProviders']=[]
        self.report['originalImportAudit']['providerVerification']='Every original import was matched to its public SDK provider by the converted-import audit.'

    def checked_source_archive(self, name, repo, revision, upstream):
        self.phase='archive-pinned-public-'+name
        repo=Path(repo).resolve();git=Path(shutil.which('git'))
        prefix=[git,'-c','safe.directory='+repo.as_posix(),'-C',repo]
        head=self.run(prefix+['rev-parse','HEAD'],name+'-source-revision').strip()
        require(head==revision,'Wrong pinned public source revision '+name)
        # No global Git settings and no source-tree mutation are needed.
        clean=self.run(prefix+['status','--porcelain','--untracked-files=no'],name+'-source-clean',timeout=180)
        require(not clean.strip(),'Public checkout has tracked changes '+name)
        previous_path=ROOT/'artifacts/gpu-java-package-1.24.json';self.bind(previous_path)
        previous=json.loads(previous_path.read_text())
        require(previous['status']=='native_java_gpu_experimental_package_structurally_validated','Unvalidated source-archive ancestor')
        cached=[x for x in previous['pinnedSourceBundles'] if x.get('name')==name and x.get('revision')==revision and x.get('repository')==upstream]
        require(len(cached)==1,'Missing exact pinned public source archive '+name)
        prior=cached[0]
        row=self.stage_copy(prior['archive']['path'],'sources/java/'+Path(prior['archive']['path']).name,prior['archive']['sha256'])
        self.report.setdefault('publicSourceArchiveReuse',[]).append(dict(name=name,revision=revision,ancestorReceipt=binding(previous_path),ancestorArchive=prior['archive'],currentCheckoutClean=True))
        return dict(prior,archive=row,trackedWorkingTreeClean=True)

    def source_overlay_archive(self):
        self.phase='preserve-exact-frozen-java-and-session-source-inputs'
        idx_path=FROZEN/'preserved-inputs/index.json';idx_row=self.bind(idx_path)
        idx=json.loads(idx_path.read_text());rows=[]
        candidates=[]
        for row in idx['files']:
            src=Path(row['preservedPath']);original=Path(row['originalPath'])
            if original.suffix.lower() in TEXT_SUFFIXES or original.name in ('Makefile','CMakeLists.txt','LICENSE','ASSEMBLY_EXCEPTION','ADDITIONAL_LICENSE_INFO'):
                candidates.append((src,'frozen-1.63/'+src.name,row['originalPath'],row['preservedSha256']))
        for row in self.session['inputs']:
            src=Path(row['path'])
            if src.suffix.lower() in TEXT_SUFFIXES:
                candidates.append((src,'session-1.63/'+row['sha256'][:16]+'-'+src.name,row['path'],row['sha256']))
        for src in [HERE/'package.py',Path(self.session['bootstrapSource']['path']),Path(self.session['identityHeader']['path'])]:
            row=self.bind(src);candidates.append((src,'session-1.63/'+row['sha256'][:16]+'-'+src.name,str(src),row['sha256']))
        # In addition to exact recorded compiler inputs, include the project
        # generators and complete private adapters needed to understand/apply
        # those inputs. These are supplemental recipes, not frozen build proof.
        for folder in ('native/minecraft-world-v1','native/minecraft-interactive-v1','native/minecraft-file-force-v1','native/minecraft-durability-probe-v1','native/minecraft-durability-session-v1','native/minecraft-gl-provider-v1','native/minecraft-callback-v1','native/minecraft-socket-v1','native/minecraft-memory-reuse-v1','native/minecraft-memory-observer-v1','native/minecraft-direct-memory-v1','native/minecraft-launch-v4','native/minecraft-launch-v1','native/minecraft-text-v2','native/minecraft-heap-v1','native/phase-trace-v1','native/tls-loopback-v1','native/ec-runtime-v1','native/ec-source-v1','native/ec-image-v1','native/network-prerequisites-v4','native/dns-policy-v1','native/network-prerequisites-v3','native/network-prerequisites-v2','native/network-prerequisites-v1','native/minecraft-entry-probe-v2','native/heap128-v1','native/heap128-diagnostics-v163','native/minecraft-entry-probe-v1','native/minecraft-entry-diagnostics-v163','native/nio-realpath-v1','native/realpath-diagnostics-v163','native/nio-mutation-v2','native/mutation-diagnostics-v163','native/zipfs-source-v1','native/zipfs-image-v1','native/zipfs-diagnostics-v163','native/audio-format-subset-v1','native/audio-format-image-v1','native/audio-format-diagnostics-v163','native/nio-socket-options-v1','native/nio-options-probe-v1','native/options-diagnostics-v163','native/nio-tcp-v1','native/nio-tcp-probe-v1','native/tcp-diagnostics-v163','native/nio-selector-v1','native/nio-selector-probe-v2','native/selector-diagnostics-v163','native/inet-address-v1','native/inet-diagnostics-v163','native/xml-image-v1','native/xml-diagnostics-v163','native/nio-diagnostics-v135','native/nio-provider-reference-v1','native/nio-link-checks-v163','native/nio-fs-v1','native/nio-stream-v1','native/nio-probe-v1','native/runtime-data-audit-v1','native/tzdb-v1','native/minecraft-support-tzdb-v1','native/tzdb-integration-v163','native/minecraft-support-v1','native/gpu/stb-receipt-v131','native/legacy-verifier-v1','native/logging-image-v1','native/minecraft-libraries-v1','native/minecraft-libraries-v2','native/nio-init-v1','native/management-v1','native/openjdk','native/libjava','native/jimage','native/libzip','native/libnio','native/libjar','native/libffi','native/zlib','native/lwjgl/core','native/lwjgl/opengl','native/lwjgl/stb','native/gpu/stb-v123','native/gpu/stb-runtime-v125','native/jni'):
            directory=ROOT/folder
            if not directory.is_dir():continue
            for src in sorted(directory.rglob('*')):
                if src.is_file() and '__pycache__' not in src.parts and src.suffix.lower() in TEXT_SUFFIXES:
                    row=self.bind(src);candidates.append((src,'supplemental-project/'+src.relative_to(ROOT).as_posix(),str(src),row['sha256']))
        archive=self.out/'frozen-java-source-overlays.tar.gz';seen=set()
        with archive.open('wb') as dst,gzip.GzipFile(filename='',mode='wb',fileobj=dst,mtime=0) as compressed,tarfile.open(fileobj=compressed,mode='w|') as stream:
            for src,target,original,digest in candidates:
                if target in seen:continue
                seen.add(target);row=self.bind(src,digest)
                info=stream.gettarinfo(str(src),arcname=target);info.mtime=0;info.uid=info.gid=0;info.uname=info.gname='';info.mode=0o644
                with src.open('rb') as content:stream.addfile(info,content)
                rows.append({'originalPath':original,'archivePath':target,'bytes':row['bytes'],'sha256':digest})
        self.report['javaSourceOverlayArchive']=self.stage_copy(archive,'sources/java/'+archive.name)
        index={'schema':1,'frozenInputIndex':idx_row,'files':rows,
            'scope':'Exact hash-bound frozen1.63 compiler sources/headers/generated files and Java/GPU1.63 sources, plus clearly separated supplemental project recipes. No reproducible whole-binary rebuild is claimed.'}
        self.report['javaSourceOverlayIndex']=self.stage_text('sources/java/frozen-java-source-overlays-index.json',json.dumps(index,indent=2)+'\n')
        self.report['javaSourceOverlayFileCount']=len(rows)

    def stage_runtime(self):
        evidence_path=FROZEN/'build-evidence.json';self.bind(evidence_path)
        evidence=json.loads(evidence_path.read_text())
        probes=evidence['probeBytecode']
        files={'runtime/lib/modules':self.session['runtimeImage'],'runtime/lwjgl-orbis-core-3.3.1.jar':self.session['coreJar'],
            'runtime/lwjgl-opengl-3.3.1.jar':self.runner['glJar'],'runtime/ps4-java-opengl-probe.jar':self.runner['probeJar'],
            'runtime/ps4-java-bootstrap-probe.jar':probes['archive'],
            'runtime/Ps4JavaBootstrapProbe.class':probes['classFiles'][0],
            'runtime/ps4-java-archive-probe.jar':evidence['archiveFixture']}
        files.update({'runtime/lwjgl-orbis-glfw-3.3.1.jar':self.session['javaGlfwJar'],'runtime/ps4-java-gpu-window.jar':self.session['javaWindowJar'],'runtime/lwjgl-orbis-openal-3.3.1.jar':self.session['javaAudioJar'],'runtime/ps4-java-audio-session.jar':self.session['javaAudioSessionJar']})
        files.update({'runtime/lwjgl-orbis-stb-3.3.1.jar':self.session['javaStbJar'],'runtime/ps4-java-gpu-stb.jar':self.session['javaStbSessionJar']})
        files['runtime/conf/security/java.security']=self.session['securityFile']
        files['runtime/ps4-java-management-probe.jar']=self.session['managementJar']
        require(len(self.session['minecraftPayloads'])==17,'Minecraft fixture/config payload count')
        files.update(self.session['minecraftPayloads'])
        require(len(self.session['supportPayloads'])==14 and not set(files)&set(self.session['supportPayloads']),'Support fixture payload set/overlap')
        files.update(self.session['supportPayloads'])
        require(set(self.session['timezonePayloads'])=={'runtime/lib/tzdb.dat'} and not set(files)&set(self.session['timezonePayloads']),'Timezone runtime payload set')
        files.update(self.session['timezonePayloads'])
        require(len(self.session['nioPayloads'])==4 and not set(files)&set(self.session['nioPayloads']),'NIO payload overlap/count')
        files.update(self.session['nioPayloads'])
        require(len(self.session['xmlPayloads'])==1 and not set(files)&set(self.session['xmlPayloads']),'XML payload overlap/count')
        files.update(self.session['xmlPayloads'])
        require(set(self.session['selectorPayloads'])=={'runtime/ps4-selector-runtime-probe.jar'} and not set(files)&set(self.session['selectorPayloads']),'Selector payload overlap/count')
        files.update(self.session['selectorPayloads'])
        require(set(self.session['tcpPayloads'])=={'runtime/ps4-tcp-runtime-probe.jar'} and not set(files)&set(self.session['tcpPayloads']),'TCP payload overlap/count')
        files.update(self.session['tcpPayloads'])
        require(set(self.session['optionsPayloads'])=={'runtime/ps4-options-runtime-probe.jar'} and not set(files)&set(self.session['optionsPayloads']),'Option payload overlap/count')
        files.update(self.session['optionsPayloads'])
        require(set(self.session['audioFormatPayloads'])=={'runtime/ps4-audio-format-runtime-probe.jar'} and not set(files)&set(self.session['audioFormatPayloads']),'Audio-format payload overlap/count')
        files.update(self.session['audioFormatPayloads'])
        require(set(self.session['zipfsPayloads'])=={'runtime/ps4-zipfs-runtime-probe.jar'} and not set(files)&set(self.session['zipfsPayloads']),'ZIPFS payload overlap/count')
        files.update(self.session['zipfsPayloads'])
        require(set(self.session['entryPayloads'])=={'runtime/ps4-minecraft-entry-probe.jar'} and not set(files)&set(self.session['entryPayloads']),'Entry payload overlap')
        files.update(self.session['entryPayloads'])
        require(set(self.session['networkPrerequisitePayloads'])=={'runtime/ps4-network-prerequisites.jar'} and not set(files)&set(self.session['networkPrerequisitePayloads']),'Network prerequisite payload overlap')
        files.update(self.session['networkPrerequisitePayloads'])
        require(set(self.session['ecPayloads'])=={'runtime/ps4-ec-runtime-probe.jar'} and not set(files)&set(self.session['ecPayloads']),'EC payload overlap')
        files.update(self.session['ecPayloads'])
        require(set(self.session['tlsPayloads'])=={'runtime/ps4-tls-loopback-probe.jar'} and not set(files)&set(self.session['tlsPayloads']),'TLS payload overlap')
        files.update(self.session['tlsPayloads'])
        require(set(self.session['socketPayloads'])=={'runtime/ps4-socket-stream-probe.jar'} and not set(files)&set(self.session['socketPayloads']),'Socket stream payload set/overlap')
        files.update(self.session['socketPayloads'])
        require(not set(files)&set(self.session['durabilityPayloads']),'Durability probe payload overlap')
        files.update(self.session['durabilityPayloads'])
        require(not set(files)&set(self.session['worldIoPayloads']),'World storage payload overlap')
        files.update(self.session['worldIoPayloads'])
        require(not set(files)&set(self.session['minecraftLaunchPayloads']),'Minecraft launch payload overlap')
        files.update(self.session['minecraftLaunchPayloads'])
        require(files['runtime/ps4-java-opengl-probe.jar']['bytes']==6409,'Wrong pre-worker GL helper JAR')
        inventory={}
        for target,expected in files.items():
            frozen=Path(expected['path'])
            require(binding(frozen)['sha256']==expected['sha256'],'Frozen staged runtime changed '+target)
            row=self.stage_copy(frozen,target,expected['sha256'])
            require(row['bytes']==expected['bytes'],'Frozen runtime size mismatch '+target)
            inventory[target]={'source':row,'originalCompiledBinding':expected,'packaged':binding(self.stage/target)}
        actual=sorted(p.relative_to(self.stage).as_posix() for p in (self.stage/'runtime').rglob('*') if p.is_file())
        require(actual==sorted(files),'Unexpected runtime file or native placeholder')
        bootstrap=Path(self.session['bootstrapSource']['path']).read_text()
        require('"/app0/runtime"' in bootstrap and '"-Xss8m"' in bootstrap,'Java home/stack not bound by bootstrap')
        self.report['runtimePayloads']=inventory
        self.report['runtimeLayout']={'javaHome':'/app0/runtime','runtimeFileCount':len(inventory),'releaseFileRequiredByThisBootstrap':False,
            'javaNativeLibraryPlaceholdersRequired':False,'nativeLibraryResolution':'actual4433-entry statically linked built-in registry',
            'scope':'The verified narrow bootstrap/GL fixture layout; not a complete Minecraft installation.'}

    def stage_notices_and_sources(self):
        notices,row=self.read_report('minecraft-libraries-notices-v1.json')
        require(notices['status']=='preserved_official_library_notices_with_unresolved_mojang_logging' and notices['libraryCount']==15 and notices['identifiedLicenseCount']==14 and notices['unresolved']==['com.mojang:logging:1.1.1'] and notices['publicBinaryRedistributionReady'] is False,'Wrong Minecraft fixture notice inventory')
        self.report.update(minecraftNoticesBuild=row,privateFixturePackage=True,publicBinaryRedistributionReady=False)
        support,support_row=self.read_report('minecraft-support-notices-v1.json')
        require(support['libraryCount']==13 and support['publicBinaryRedistributionReady'] is False,'Support fixture notice scope')
        self.report['supportNoticesBuild']=support_row
        timezone,timezone_row=self.read_report('java-tzdb-build-v1.json')
        require(timezone_row==self.session['timezoneBuild'] and timezone['runtimeTzdb']==self.session['timezoneData'],'Timezone source data identity')
        for index,item in enumerate(timezone['legalFiles']):
            self.stage_copy(item['path'],'notices/java-tzdb/'+str(index)+'-'+Path(item['path']).name,item['sha256'])
        self.stage_copy(timezone_row['path'],'sources/provenance/java-tzdb-build-v1.json',timezone_row['sha256'])
        for relative,item in support['payloads'].items():
            require(relative.startswith('notices/minecraft-support/') and '..' not in Path(relative).parts,'Support notice path')
            self.stage_copy(item['path'],relative,item['sha256'])
        for relative,expected in notices['payloads'].items():
            require(relative.startswith('notices/minecraft-libs/') and '..' not in Path(relative).parts,'Minecraft notice path')
            self.stage_copy(expected['path'],relative,expected['sha256'])
        self.phase='reuse-authenticated-gpu109-source-and-notice-payloads'
        prior_path=ROOT/'artifacts/gpu-egl-package-1.09.json'
        self.report['gpu109SourceBundleReceipt']=self.bind(prior_path)
        prior=json.loads(prior_path.read_text());stage=Path(prior['outputDirectory'])/'package'
        require(prior['status']=='native_egl_experimental_package_structurally_validated','Unvalidated native GPU source bundle')
        manifest_path=Path(prior['embeddedBuildManifest']['path']);self.bind(manifest_path,prior['embeddedBuildManifest']['sha256'])
        manifest=json.loads(manifest_path.read_text())
        paths={key:row for key,row in manifest['payloadFilesBeforeManifest'].items() if key.startswith(('sources/','notices/'))}
        require(paths and 'notices/Mesa-source-header-notices.txt' in paths,'Complete native Mesa notices missing')
        for target,row in paths.items():self.stage_copy(stage/target,target,row['sha256'])
        self.report.update(sourceProvenanceStatus=prior['sourceProvenanceStatus'],historicalInputDivergences=prior.get('historicalInputDivergences',[]),
            reproducibleSourceBuildEstablished=False,converterProvenance=prior['converterProvenance'],
            mesaNoticeCoverage=prior['mesaNoticeCoverage'],gpuBuildReport=prior['gpuBuildReport'],gpuSourceFetchReport=prior['gpuSourceFetchReport'])
        self.report['gpu109SourcePayloadReuse']={'fileCount':len(paths),'allCopiedHashesMatch':True,'receipt':self.bind(prior_path)}
        self.phase='retain-public-jvm-and-lwjgl-licenses'
        for name in ('OpenJDK-LICENSE.txt','OpenJDK-ASSEMBLY_EXCEPTION.txt','OpenJDK-ADDITIONAL_LICENSE_INFO.txt','libjava-NOTICES.txt'):
            self.stage_copy(FROZEN/'package'/name,'notices/java/'+name)
        for name in ('bcel.md','dom.md','jcup.md','xalan.md','xerces.md'):
            self.stage_copy(ROOT/'.deps/openjdk17-bsd/src/java.xml/share/legal'/name,'notices/java-xml/'+name)
        self.stage_copy(ROOT/'.deps/lwjgl3-3.3.1/LICENSE.md','notices/java/LWJGL-3.3.1-BSD-3-Clause.txt')
        # The historical software-Mesa notice set is retained as a baseline
        # record, not substituted for the native Mesa26 source notices above.
        self.stage_copy(FROZEN/'package/sce_sys/about/runtime-dependencies.txt','notices/java/frozen1.63-runtime-dependencies.txt')
        self.report['javaPublicSourceArchives']=[
            self.checked_source_archive('openjdk17-bsd',ROOT/'.deps/openjdk17-bsd',OPENJDK_REV,'https://github.com/battleblow/jdk17u'),
            self.checked_source_archive('lwjgl3',ROOT/'.deps/lwjgl3-3.3.1',LWJGL_REV,'https://github.com/LWJGL/lwjgl3')]
        self.report['javaPublicSourceArchives'].extend([
            {'name':'libffi3.4.8','archive':self.stage_copy(ROOT/'.deps/downloads/libffi-3.4.8.tar.gz','sources/java/libffi-3.4.8.tar.gz',
                'bc9842a18898bfacb0ed1252c4febcc7e78fa139fd27fdc7a3e30d9d9356119b')},
            {'name':'zlib1.3.2','archive':self.stage_copy(ROOT/'.deps/downloads/zlib-1.3.2.tar.gz','sources/java/zlib-1.3.2.tar.gz',
                'bb329a0a2cd0274d05519d61c667c062e06990d72e125ee2dfa8de64f0119d16')}])
        self.report['pinnedSourceBundles']=self.report['javaPublicSourceArchives']
        self.source_overlay_archive()
        self.stage_copy(self.session['bootstrapSource']['path'],'sources/java-session-1.63/zero_bootstrap_gpu.cpp',self.session['bootstrapSource']['sha256'])
        for row in self.session['inputs']:
            src=Path(row['path'])
            if src.parent==ROOT/'native/gpu/java':self.stage_copy(src,'sources/java-session-1.63/'+src.name,row['sha256'])
        self.stage_copy(HERE/'package.py','sources/java-session-1.63/package.py')
        self.stage_copy(self.session['identityHeader']['path'],'sources/java-session-1.63/identity.h',self.session['identityHeader']['sha256'])
        for name in ('gpu-java-window-build-1.63.json','gpu-java-combined-jvm-link.json','gpu-java-opengl-bridge-build.json','lwjgl-opengl-runner-build-1.34.json','openjdk-zero-opengl-candidate.json'):
            self.stage_copy(ROOT/'artifacts'/name,'sources/provenance/'+name)
        for name in ('gpu-stb-runtime-build-1.22.json','gpu-stb-runtime-reference-1.22.json','gpu-stb-java-build-1.25.json','gpu-stb-java-reference-1.22.json'):
            self.stage_copy(ROOT/'artifacts'/name,'sources/provenance/'+name)
        for name in ('main.c','window.c','window.h','video_trace.c','video_trace.h','video_init.c','video_init_reference.c','test-video-init.py','test-startup-link.py','fault.c','fault.h','dispatch_trace.c','dispatch_reference.c','test-dispatch.py','test-dispatch-link.py','wsi_guard.c','wsi_guard_reference.c','test-wsi-guard.py','wsi_layout.c','wsi_layout.h','build-layout.py','build.py','README.md'):
            self.stage_copy(ROOT/'native/gpu/window-v117'/name,'sources/window-probe-1.63/'+name)
        self.report.update(nativeFaultCaptureBeforeJvm=True,faultRestoredBeforeJvm=True,nativeWindowBeforeJvm=True,faultRecordAppVersion='1.63',windowPresentationCandidate=True,windowSize=[1280,720],windowPatternFrames=4,
            immediateWsiPresentForCorrectness=True,firmwareObservationWrappers=self.session['firmwareObservationWrappers'],
            explicitVideoOutModuleInitialization=True,videoOutInternalModuleId='0x80000022',videoOutInitializedBeforeWorker=True)
        glfw_path=ROOT/'artifacts/gpu-input-reference-1.24.json';glfw_row=self.bind(glfw_path);glfw=json.loads(glfw_path.read_text())
        require(glfw_row==self.session['gpuInputBuild'] and glfw['archive']==self.session['glfwArchive'],'Native GLFW build identity changed')
        for name in ('platform.c','static_egl.c','reference.c','test.py','build.py','README.md'):
            self.stage_copy(ROOT/'native/gpu/glfw-v117'/name,'sources/glfw-gpu-1.63/'+name)
        self.stage_copy(glfw_path,'sources/provenance/'+glfw_path.name)
        self.report.update(nativeGlfwWindowCandidate=True,initialWindowClearFlips=1,expectedVideoFlips=5,glfwBackendBuild=glfw_row,glfwArchive=self.bind(glfw['archive']['path'],glfw['archive']['sha256']))
        glfw_sources=self.checked_source_archive('glfw3.4',ROOT/'.deps/glfw-3.4','7b6aead9fb88b3623e3b3725ebb42670cbe4c579','https://github.com/glfw/glfw')
        self.report['javaPublicSourceArchives'].append(glfw_sources);self.report['pinnedSourceBundles']=list(self.report['javaPublicSourceArchives'])
        self.stage_copy(ROOT/'.deps/glfw-3.4/LICENSE.md','notices/GLFW-LICENSE.md')
        lock_path=ROOT/'native/audio/openal-loopback/sources.lock.json';self.bind(lock_path);lock=json.loads(lock_path.read_text())
        public_source=self.stage_copy(lock['archive'],'sources/audio/openal-soft-'+lock['revision']+'.tar.gz',lock['sha256'])
        self.report['javaPublicSourceArchives'].append({'name':'openal-soft1.25.3','repository':lock['repository'],'revision':lock['revision'],'archive':public_source,'scope':'Complete pinned public source; exact backend patches and compiler inputs also preserved in the source overlay.'})
        self.report['pinnedSourceBundles']=list(self.report['javaPublicSourceArchives'])
        for name in ('COPYING','LICENSE-pffft'):
            self.stage_copy(Path(lock['source'])/name,'notices/audio/'+name)
        for folder in ('native/gpu/audio-v125','native/gpu/input-v124','native/gpu/input-v125','native/gpu/stb-v123','native/gpu/stb-runtime-v125','native/gpu/openal-v121','native/gpu/elf-fast-v125','native/audio/v163','native/audio/openal-loopback/orbis-backend','native/lwjgl/openal'):
            for source in sorted((ROOT/folder).rglob('*')):
                if source.is_file() and '__pycache__' not in source.parts and source.suffix.lower() in TEXT_SUFFIXES:
                    self.stage_copy(source,'sources/audio/'+source.relative_to(ROOT).as_posix())
        self.report.update(javaAudioCandidate=True,javaAudioExpectedChecks=30,actualAudioRuntimeBuild=self.session['actualAudioRuntimeBuild'],audioOutArchive=self.session['audioOutArchive'],pcmObject=self.session['pcmObject'],compatArchive=self.session['compatArchive'],compatArchiveOriginal=self.session['compatArchiveOriginal'],compatOnlyChangedMember=self.session['compatOnlyChangedMember'])
        self.report.update(javaStbCandidate=True,javaStbExpectedResult=511,javaStbExpectedFrames=2,javaStbExpectedFlips=3,stbRuntimeBuild=self.session['stbRuntimeBuild'],stbJavaBuild=self.session['stbJavaBuild'])
        self.report.update(securityFile=self.session['securityFile'],securityReference=self.session['securityReference'],securityConfigPreflight=True)
        # The fixtures contain the pinned Abel font and original font notices.
        # The complete pinned LWJGL source bundle includes the STB C sources.
        stb_java=json.loads(Path(self.session['stbJavaBuild']['path']).read_text())
        for row in stb_java['notices']:
            self.stage_copy(row['path'],'notices/stb/'+Path(row['path']).name,row['sha256'])
        for source in sorted((ROOT/'native/gpu/security-v123').rglob('*')):
            if source.is_file() and '__pycache__' not in source.parts:
                self.stage_copy(source,'sources/security/'+source.name)
        self.stage_runtime()
        self.report.update(javaWindowCandidate=True,javaWindowExpectedResult=511,javaWindowExpectedFlips=5,actualGlfwRuntimeBuild=self.session['actualGlfwRuntimeBuild'])
        for source in sorted((ROOT/'native/gpu/java-window-v118').iterdir()):
            if source.is_file():self.stage_copy(source,'sources/java-window-1.63/'+source.name)
        self.stage_text('notices/Java-GPU-probe-1.63.txt',
            'World-entry163: pinned image/type batch, checked unavailable optional server-icon ImageIO codec, pwrite/readv native closure and57-check storage probe. Application pointer and measured native-call timing. Successful GNM boolean traces sampled, normal gameplay logs avoid per-submit fsync, driver/class verbosity reduced. Same Zero interpreter source compiled O3; no JIT or measured target FPS improvement claimed. Original signed demo/auth restrictions preserved.\n\n'
            'Current mode: INTERACTIVE original Minecraft demo. The title observer never requests a menu-triggered stop in this mode. Startup recovery only applies before a responsive render loop; active gameplay has no forced deadline. A stalled responsive-game session is logged for manual PS4 system-close recovery. Native frame/input and Java heap/FPS metrics are sampled every10s, with bounded native records. This revision preserves161 native fixes, changes only the session lifecycle/observability and game bridge, and does not claim gameplay/save/performance success before real console testing.\n\n'
            'Revision1.63 bundles six missing file durability/locking/file-identity JNI methods required by actual Minecraft DirectoryLock, plus39 real-file probe checks before Main. Existing64 runtime payloads and native VM/GPU/socket/callback implementations are preserved; new durability probe is payload65 and static registry is4433 entries. No native title, world, performance, power-loss durability or JIT success is claimed.\n\n'
            'PS4 Java GPU Probe1.63 - embedded OpenJDK17 Zero / LWJGL3.3.1 / native Orbis Zink-EGL\n\n'
            'This candidate attempts the original signed Minecraft1.20.1 demo after all prior probes. It adds an explicit real GLFW OpenGL function provider before Main, retaining certificate validation and existing native repairs. Hardware title/gameplay remains unverified. Historical baseline: the1.21 GPU/OpenAL fixtures added Java STB PNG decode,95-glyph Abel TrueType packing and two GPU image/font frames with guarded native readback. The licensed Abel fixture and SIL OFL1.1 are embedded in the workerJAR; original STB and LWJGL notices are retained. The original4347 native bindings are preserved and24 filesystem/channel/thread implementations are added. The fixture retains source-built java.logging and15 official Minecraft dependency JARs, requiring eight groups and41 assertions before the unchanged graphics/input/audio sessions. This revision repairs missing runtime timezone data through source-generated tzdb.dat and an exact hash preflight. It retains the working static legacy verifier and all28 official libraries with76 bounded assertions unchanged. Authlib profile values, DataFixerUpper codecs, ICU text, in-memory compression, embedded Netty channels and URI/options utilities are tested; no authentication, sockets, HTTP, filesystem extraction or Minecraft startup is attempted. Netty uses explicit heap-only diagnostic allocation. Production verification stays enabled and original JARs are unchanged. This is a private fixture package; its notice inventory records unresolved Mojang logging1.1.1 licensing and public binary redistribution readiness is false. This revision additionally tests7 directory checks,20 stream/channel checks and8 fixed-vector AES/CFB8/default-policy checks after audio, before JVM destruction. Source security policies are hash-preflighted. Secure entropy, external networking/TLS and gameplay remain unverified. This revision adds a separate32-check IPv4 loopback SocketChannel fixture after the preserved40-check BSD selector fixture. It exercises connection/accept, addresses, data transfer, scatter/gather, EOF and cleanup. The preserved TCP fixture passed separately in1.39. This revision adds41 option/validation/cleanup assertions on unconnected IPv4 sockets. The preserved socket-option fixture passed separately in1.40. This candidate adds2 source-built AudioFormat types and32 metadata checks. Target AudioFormat remains unverified until a separate hardware receipt passes. This candidate has no recorded console run until its separate hardware receipt passes.\n\n'
            'The complete pinned public OpenJDK BSD and LWJGL source trees, libffi3.4.8/zlib1.3.2 sources, exact frozen private input overlays, current session sources and build receipts are included under sources/java and sources/java-session-1.63.\n'
            'OpenJDK is GPLv2 with the preserved per-file Classpath and Assembly exceptions where specified; the original LICENSE, ASSEMBLY_EXCEPTION, ADDITIONAL_LICENSE_INFO and bundled libjava third-party notices are retained. LWJGL is BSD-3-Clause. libffi is MIT; zlib retains its own license. Individual upstream source notices remain authoritative.\n'
            'The native GPU1.09 source, Mesa26 notices and public SDK/compat/porting-kit source bundle are retained unchanged. The historical frozen1.63 notice superset also mentions software Mesa25.0.7; that software renderer and its bridge are not linked by this package.\n'
            'The original GPU builder divergence and converter/runtime source provenance qualifications remain explicit. Supplying source does not establish a reproducible clean rebuild or settle all combined-binary license questions. No proprietary Sony SDK source, Minecraft game JAR/assets, credentials or PSN secrets are included. Complete legitimate game inputs remain external under this project data directory. This revision invokes the original Main in built-in demo mode after the preserved probes; native menu/startup is unverified until console evidence. No token, entitlement or TLS validation bypass is used.\n\n'
            'This application runs the existing narrow Java17 bootstrap and GL fixture on the actual GPU adapter, with8MiB Java/native stacks and a120s worker deadline, following a native EGL window/WSI four-pattern presentation test with real VideoOut submission and acknowledgment observers. Owned native fault capture protects the native window phase before JVM startup, then exactly restores the prior signal actions before Java initializes. A successful run leaves the fault file empty. Actual Java511 result, native GPU readbacks and clean JVM destruction must be independently recorded from the console. Native window presentation, game performance and Minecraft remain unverified; After the native baseline and Java offscreen session, genuine Java GLFW creates a second GPU window, draws four guarded shader patterns, waits for five actual flips and releases it. This new Java window candidate remains unverified until console evidence is retrieved.\n')

    def metadata_fields(self):
        return {'probe':PROBE,'faultCaptureDeferredToJvm':False,'faultFileExpectedEmpty':False,'faultRecordAppVersion':'1.63','nativeFaultCaptureBeforeJvm':True,'faultRestoredBeforeJvm':True,'nativeWindowBeforeJvm':True,
            'supportNoticesBuild':self.report['supportNoticesBuild'],'minecraftNoticesBuild':self.report['minecraftNoticesBuild'],'privateFixturePackage':True,'publicBinaryRedistributionReady':False,**{key:self.session[key] for key in MINECRAFT_FIELDS},'nativeInitializationBuild':self.session['nativeInitializationBuild'],'nativeInitializationReference':self.session['nativeInitializationReference'],'nativeInitializationArchive':self.session['nativeInitializationArchive'],'nativeInitializationBindings':self.session['nativeInitializationBindings'],'managementImageBuild':self.session['managementImageBuild'],'classLoadLogPath':self.session['classLoadLogPath'],'classLoadLogOption':self.session['classLoadLogOption'],'classLoadLogCollectionLimit':self.session['classLoadLogCollectionLimit'],
            'explicitVideoOutModuleInitialization':True,'videoOutInternalModuleId':'0x80000022','videoOutInitializedBeforeWorker':True,
            'nativeGlfwWindowCandidate':True,'initialWindowClearFlips':1,'expectedVideoFlips':5,
            'eglArchiveSetSha256':self.session['eglArchiveSetSha256'],'nativePlatform':'EGL_PLATFORM_ORBIS_MESA',
            'pbufferSize':[640,360],'framebufferSize':[640,360],'openGLConformanceEstablished':False,'javaIntegrated':False,
            'javaThreadStackBytes':8388608,'workerDeadlineSeconds':900,'jvmOwnsSignalSetup':True,
            'windowPresentationCandidate':True,'windowSize':[1280,720],'windowPatternFrames':4,
            'immediateWsiPresentForCorrectness':True,'staticBindings':4433,'javaExpectedGLResult':511,'runtimePayloads':self.report['runtimePayloads'],
            'jvmRuntimeBuild':self.report['jvmRuntimeBuild'],'javaRunnerBuild':self.report['javaRunnerBuild'],
            'javaAudioCandidate':True,'javaAudioExpectedChecks':30,'actualAudioRuntimeBuild':self.session['actualAudioRuntimeBuild'],
            'javaWindowCandidate':True,'javaWindowExpectedResult':511,'javaWindowExpectedFlips':5,'actualGlfwRuntimeBuild':self.session['actualGlfwRuntimeBuild'],
            'javaStbCandidate':True,'javaStbExpectedResult':511,'javaStbExpectedFrames':2,'javaStbExpectedFlips':3,
            'stbRuntimeBuild':self.session['stbRuntimeBuild'],'stbJavaBuild':self.session['stbJavaBuild'],
            'securityFile':self.session['securityFile'],'securityReference':self.session['securityReference'],'securityConfigPreflight':True,
            'managementFeatureBuild':self.session['managementFeatureBuild'],'realJmmCodeInFinalElf':True,'allVmMembersRecompiledWithManagement':True,'vmMembers':510,'imageGateBytes':self.session['imageGateBytes'],'attachMechanismExplicitlyDisabled':True,'threadCpuTimeSupported':False,'managementBuild':self.session['managementBuild'],'managementRuntimeBuild':self.session['managementRuntimeBuild'],'managementJar':self.session['managementJar'],'managementExpectedChecks':19,'gpuInputBuild':self.session['gpuInputBuild'],'gpuInputSourceBuild':self.session['gpuInputSourceBuild'],'inputConfiguredBeforeVm':self.session['inputConfiguredBeforeVm'],'inputPollingBuild':self.session['inputPollingBuild'],
            'javaSourceOverlayArchive':self.report['javaSourceOverlayArchive'],'javaPublicSourceArchives':self.report['javaPublicSourceArchives']}

    def finish_report(self):
        self.phase='rehash-all-package-inputs'
        for row in self.inputs.values():require(binding(row['path'])==row,'Package input changed: '+row['path'])
        self.report.update(inputs=list(self.inputs.values()),commands=self.commands)
        data=json.dumps(self.report,indent=2)+'\n'
        (self.out/'package-report.json').write_text(data,encoding='utf-8')
        target=ROOT/'artifacts/gpu-java-package-1.63.json';target.write_text(data,encoding='utf-8')
        print(json.dumps({'status':self.report['status'],'report':str(target),
                         **({'error':self.report['blocker']['detail']} if 'blocker' in self.report else {})}),flush=True)


# Retain the frozen GP4, PkgTool crypto-validation and byte-for-byte extraction
# algorithms; only metadata identity and the new private receipt are adapted.
PackageBuild.make_package=adapted_method('make_package',{
    "'probe': 'experimental native offscreen GPU draw/readback with durable call trace and measured worker stack'":"**self.metadata_fields()",
    "'traceHeaderSchema': 2, 'returnedRecordStatus': 'gpu_worker_returned'":"'traceHeaderSchema': 1, 'returnedRecordStatus': 'native_egl_worker_returned'",
    "'v107-N-trace.jsonl'":"'v163-N-trace.jsonl'","'v107-N-summary.json'":"'v163-N-summary.json'",
    "'v107-N-fault.json'":"'v163-N-fault.json'","'v107-N-driver.log'":"'v163-N-driver.log'",
    "self.inputs[str(Path(__file__).resolve())]":"self.inputs[str(HERE/'package.py')]",
    "'Outside package in gpu-prototype-package.json'":"'Outside package in gpu-java-package-1.63.json'",
    "'Outside package in gpu-prototype-package.json to avoid a cyclic receipt'":"'Outside package in gpu-java-package-1.63.json to avoid a cyclic receipt'",
    "'native_gpu_experimental_package_structurally_validated'":"'native_java_gpu_experimental_package_structurally_validated'"})


elf_fast.install_package_class(PackageBuild)


def main():
    package=PackageBuild()
    try:
        package.prepare();package.make_package();package.finish_report();return 0
    except (OSError,ValueError,KeyError,struct.error,subprocess.TimeoutExpired) as error:
        package.report.update(status='native_java_gpu_package_blocked',blocker={'phase':package.phase,'detail':str(error)})
        package.finish_report();return 1


if __name__=='__main__':raise SystemExit(main())
