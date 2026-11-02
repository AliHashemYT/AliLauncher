"""Bind management additions and unchanged GPU/input/STB/audio to actual1.28."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]

def validate(report,rows,binding,require):
    def verify(row):
        path=Path(row['path']).resolve()
        if path in rows:
            require(rows[path]==row,'Conflicting management input')
        else:
            require(binding(path)==row,'Changed management integration input: '+str(path))
            rows[path]=row
    def read(name,pc=True):
        path=ROOT/'artifacts'/name;verify(binding(path));value=json.loads(path.read_text())
        if pc:require(value.get('consoleTested') is False and value.get('nativePlay') is False,'PC result overclaims scope: '+name)
        for row in value.get('inputs',[]):verify(row)
        return value
    verify(binding(__file__))
    session=json.loads(Path(report['sessionReport']['path']).read_text())
    embedded=json.loads(Path(report['embeddedMetadata']['path']).read_text())
    prior=read('gpu-window-console-1.25-success.json',False)
    require(prior['formalCollectorStatus']=='passed_java_gpu_window_correctness' and prior['runId']=='2104232' and prior['packageSha256']=='be5e166c7d9cc579c6a249ebd55358b82db3f6bbccce0eaa77a56b409f1c9ff2','Missing combined1.25 console baseline')
    for row in [prior['consoleReceipt'],prior['delivery'],prior['packageBuild'],prior['nativeBuild'],*prior['rawRecords']]:verify(row)
    baseline=json.loads(Path(prior['nativeBuild']['path']).read_text())
    for key in ('driverArchive','eglArchives','eglArchiveSetSha256','nativeStbArchive','glfwArchive','coreJar','glJar','probeJar','javaGlfwJar','javaWindowJar','javaAudioJar','javaAudioSessionJar','javaStbJar','javaStbSessionJar','audioOutArchive','pcmObject','compatArchive','securityFile','gpuInputBuild','gpuInputSourceBuild','inputPollingBuild'):
        require(session[key]==baseline[key],'Changed inherited GPU/input/audio component: '+key)
    management=read('java-management-build-v1.json')
    require(management['status']=='built_source_management_image_and_orbis_natives' and management['sourceCommit']=='4393b4c31a406bdf46aea1c092c1828846a5b962' and management['sourceFiles']==330 and len(management['classFiles'])==479 and management['nativeSourceFiles']==9 and len(management['nativeBindings'])==67 and management['hostClassesCopied'] is False and management['independentlyLinkedImagesIdentical'] is True,'Invalid management source build')
    require(management['imageAudit']==dict(status='passed',preservedResources=6443,managementClasses=479),'Wrong historical management source image audit')
    verify(management['runtimeImage']);verify(management['archive'])
    image=read('java-management-image-v2.json')
    boot_modules=['java.base','java.management','jdk.unsupported']
    require(image['status']=='built_source_management_image_with_verified_bootstrap_loader_map' and image['bootstrapModules']==boot_modules and image['platformModules']==[] and image['hostClassesCopied'] is False and image['independentlyLinkedImagesIdentical'] is True and image['reusedManagementClassFiles']==479,'Wrong corrected source module image')
    audit=image['imageAudit']
    require(audit['status']=='passed' and audit['preservedResources']==6919 and audit['changedLoaderClasses']==2 and audit['managementClassesPreserved']==479 and audit['actualMappingChecks']==11 and audit['bootModules']==boot_modules and audit['platformModules']==[] and audit['jlinkMetadataClasses']==2,'Corrected loader map/image preservation not verified')
    require(image['oldMapHostStartupRejectedForProhibitedManagementPackage'] is True and image['newMapHostStartupAndManagementProbe']==dict(status='passed',checks=19),'Missing old loader-map rejection/new source-map management execution')
    require(image['previousRuntimeImage']==management['runtimeImage'] and image['reusedManagementNativeArchive']==management['archive'] and image['reusedManagementJar']==session['managementJar'] and session['managementImageBuild']==binding(ROOT/'artifacts/java-management-image-v2.json') and session['runtimeImage']==image['runtimeImage'],'Wrong corrected management image binding')
    verify(image['runtimeImage'])
    native=read('java-management-native-reference-v1.json')
    require(native['status']=='passed_actual_management_native_bodies_with_host_jmm' and native['result']['checks']==19 and native['result']['registered']==66 and native['result']['nativeCalls']>=15 and native['result']['distinctNativeMethods']>=8 and native['moduleBuild']==binding(ROOT/'artifacts/java-management-build-v1.json'),'Missing real JNI/JMM reference execution')
    integration=read('java-management-integration-reference-v1.json')
    require(integration['status']=='passed_management_registry_image_and_compiled_table_checks' and integration['registryChecks']>=17000 and integration['malformedImageCasesRejected']==3 and integration['actualJniPointersVerified']==4340 and integration['actualRelativeRelocationsVerified']==8680 and integration['separateVmStateStorageVerified'],'Missing registry/image rejection and actual table checks')
    extension=read('java-management-runtime-v1.json')
    require(extension['status']=='strict_linked_management_gpu_runtime_candidate' and extension['staticBindings']==4340 and len(extension['addedBindings'])==67 and extension['preservedVmMembers']==503 and extension['preservedManagementMembers']==8 and extension['managementPrivateStateSymbol']=='ps4java_management_vm_state','Wrong historical native management-library extension')
    for key in ('registrySource','registryObject','tableSource','tableObject','hotspotArchive','managementArchive','strictLink'):verify(extension[key])
    linked=read('gpu-stb-session-link-reference-1.28.json')
    require(linked['status']=='passed_actual_gpu_stb_session_link_inspection' and linked['actualJniMappingsVerified']==4340 and linked['actualJniPointerRelocationsVerified']==8680 and linked['sourceExecutable']==report['sourceExecutable'],'Session table checks target another executable')
    baseline_management=json.loads((ROOT/'artifacts/gpu-java-window-build-1.26.json').read_text());verify(binding(ROOT/'artifacts/gpu-java-window-build-1.26.json'))
    session_test=read('gpu-management-session-reference-1.26.json')
    require(session_test['status']=='passed_actual_management_jni_session_reference' and session_test['sessionSource']==session['managementSessionSource'] and session['managementJar']==baseline_management['managementJar'] and len(session_test['cases'])==4 and session_test['targetManagementBeforeGpuSessions'] and session_test['exceptionMessageExcluded'],'Missing actual JNI session recovery/call-order reference')
    feature=read('hotspot-management-vm-v8.json')
    require(feature['status']=='strict_linked_consistent_management_vm_candidate' and feature['compiled']==feature['selected']==509 and feature['allVmMembersUseConsistentFeatures'] and not feature['oldFeatureDisabledVmObjectsRetained'] and feature['realJmmCodeInFinalElf'],'No consistent real management VM')
    require(feature['imageBuild']==binding(ROOT/'artifacts/java-management-image-v2.json') and feature['reusedEnabledObjects']==508,'Corrected VM must retain508 enabled members and bind the new image')
    require(session['managementFeatureBuild']==binding(ROOT/'artifacts/hotspot-management-vm-v8.json') and session['activeJvmArchive']==session['preservedJvmArchive']==feature['hotspotArchive'] and session['runtimeImage']==feature['runtimeImage'] and session['imageGateBytes']==feature['imageGateBytes'] and session['realJmmCodeInFinalElf'] and session['allVmMembersRecompiledWithManagement'] and session['vmMembers']==509,'Wrong active feature-enabled VM/image gate')
    require(session['attachMechanismExplicitlyDisabled'] and session['attachMechanismAvailable'] is False and session['threadCpuTimeSupported'] is False,'Unavailable optional VM service policy differs')
    bootstrap=Path(session['bootstrapSource']['path']).read_text()
    require(bootstrap.count('"-XX:+DisableAttachMechanism"')==1,'Optional attach not disabled exactly once')
    log_path='/data/ps4java/gpu-probe/v128-'+session['buildId']+'-class-load.log'
    log_option='-Xlog:class+load=info:file='+log_path+'::filecount=0'
    require(session['classLoadLogPath']==log_path and session['classLoadLogOption']==log_option and session['classLoadLogCollectionLimit']==2097152 and bootstrap.count('"'+log_option+'"')==1,'Class-load diagnostic log identity/option differs')
    header=Path(session['outputDirectory'])/'zero_probe_inputs.h';verify(binding(header));header_text=header.read_text()
    require(header_text.count(image['runtimeImage']['sha256'])==1 and header_text.count(str(image['runtimeImage']['bytes'])+'ULL')==1 and management['runtimeImage']['sha256'] not in header_text,'Bootstrap image preflight does not bind corrected module map')
    verify(feature['hotspotArchive']);verify(feature['strictLink'])
    for key in ('managementFeatureBuild','managementImageBuild','classLoadLogPath','classLoadLogOption','classLoadLogCollectionLimit','realJmmCodeInFinalElf','allVmMembersRecompiledWithManagement','vmMembers','imageGateBytes','attachMechanismExplicitlyDisabled','threadCpuTimeSupported'):
        require(embedded[key]==session[key],'Feature metadata/session differs: '+key)
    for key in ('managementImageBuild','classLoadLogPath','classLoadLogOption','classLoadLogCollectionLimit'):
        require(report[key]==session[key],'Image/diagnostic package metadata differs: '+key)
    input_link=read('gpu-input-link-reference-1.28.json')
    require(input_link['status']=='passed_actual_compiled_gpu_input_lifecycle' and input_link['sourceExecutable']==report['sourceExecutable'] and input_link['sessionBuild']==report['sessionReport'] and input_link['configuredBeforeVmCreation'],'Missing actual input lifecycle link checks')
    for name in ('gpu-input-reference-1.24.json','gpu-input-source-reference-1.24.json','gpu-input-quarantine-reference-1.24.json','gpu-input-receipt-reference-1.24.json','gpu-input-java-build-1.25.json','gpu-stb-polling-data-reference-1.25.json','gpu-stb-java-reference-1.22.json','gpu-stb-observer-reference-1.23.json','gpu-stb-receipt-reference-1.23.json','gpu-security-reference-1.23.json'):
        read(name)
    # Bound-name optimization differs only by its explicit candidate identity.
    old=ROOT/'native/gpu/elf-fast-v125/elf_fast.py';new=ROOT/'native/gpu/elf-fast-v128/elf_fast.py'
    verify(binding(old));verify(binding(new))
    require(new.read_text().replace('1.28','1.25').replace('v128','v125')==old.read_text(),'ELF name extraction semantics changed')
    source=Path(session['bootstrapSource']['path']).read_text()
    jar=session['managementJar'];verify(jar)
    require('check_file("/app0/runtime/ps4-java-management-probe.jar",'+str(jar['bytes'])+',"'+jar['sha256']+'"' in source and ':/app0/runtime/ps4-java-management-probe.jar"' in source and '"--add-modules=jdk.unsupported,java.management"' in source,'Missing actual management JAR preflight/classpath/module roots')
    require(source.count('if(!r->code)r->code=ps4java_gpu_java_management(env,stage);')==1 and source.index('ps4java_gpu_java_management(env,stage)')<source.index('ps4java_gpu_java_window(env)'),'Wrong management invocation')
    for key in ('managementBuild','managementRuntimeBuild','managementJar','managementExpectedChecks'):
        require(embedded[key]==session[key],'Management metadata/session differs: '+key)
    require(report['runtimePayloads']['runtime/ps4-java-management-probe.jar']['originalCompiledBinding']==jar and report['runtimePayloads']['runtime/lib/modules']['originalCompiledBinding']==image['runtimeImage'],'Packaged management payload differs')
