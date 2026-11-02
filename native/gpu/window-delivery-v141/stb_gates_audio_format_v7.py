"""Bind management additions and unchanged GPU/input/STB/audio to actual1.41."""
import json,importlib.util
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
    require(image['previousRuntimeImage']==management['runtimeImage'] and image['reusedManagementNativeArchive']==management['archive'] and image['reusedManagementJar']==session['managementJar'] and session['managementImageBuild']==binding(ROOT/'artifacts/java-management-image-v2.json'),'Wrong corrected management image binding')
    verify(image['runtimeImage'])
    accepted=read('gpu-window-console-1.29-success.json',False)
    require(accepted['formalCollectorStatus']=='passed_java_gpu_window_correctness' and accepted['runId']=='2124867' and accepted['packageSha256']=='12f0267b02ddb480d2c8bf9ed22df5b8a91feffb7835e4f3c6078e4f232ab1dd' and accepted['javaManagement']['result']==19 and accepted['cleanExitUserConfirmed'],'Missing accepted combined1.29 baseline')
    for row in [accepted['consoleReceipt'],accepted['delivery'],accepted['packageBuild'],accepted['nativeBuild'],*accepted['rawRecords']]:verify(row)
    logging_image=read('java-logging-image-v1.json')
    require(logging_image['status']=='built_source_logging_image_with_preserved_runtime' and logging_image['sourceCommit']==management['sourceCommit'] and logging_image['previousRuntimeImage']==image['runtimeImage'] and logging_image['bootstrapModules']==['java.base','java.logging','java.management','jdk.unsupported'] and logging_image['platformModules']==[] and logging_image['independentlyLinkedImagesIdentical'] and logging_image['hostClassesCopied'] is False and logging_image['loggingNativeHeadersGenerated']==0,'Wrong source logging image')
    require(logging_image['imageAudit']==dict(status='passed',preservedResources=6919,changedLoaderClasses=2,jlinkMetadataClasses=2,addedLoggingClasses=66,actualMappingChecks=6) and len(logging_image['loggingClassFiles'])==66 and logging_image['loggingProperties']==11 and logging_image['oldThreeModuleMapRejectedForProhibitedLoggingPackage'],'Source logging preservation/mapping checks absent')
    require(logging_image['hostLoggingReference']==dict(status='passed',checks=11) and logging_image['hostManagementReference']==dict(status='passed',checks=19) and logging_image['hostMinecraftLibraryReference']==dict(passedMask=255,checks=41,failureTypes=['']*8),'Source logging/module/library reference did not pass')
    require(session['runtimeImageBuild']==binding(ROOT/'artifacts/java-audio-format-image-v2.json') and session['runtimeImage']==read('java-audio-format-image-v2.json')['runtimeImage'],'Active image does not bind source logging')
    verify(logging_image['runtimeImage']);verify(logging_image['loggingConfiguration'])
    libraries=read('minecraft-libraries-reference-v1.json');library_session=read('minecraft-libraries-session-reference-v1.json')
    notices=read('minecraft-libraries-notices-v1.json')
    require(notices['status']=='preserved_official_library_notices_with_unresolved_mojang_logging' and notices['libraryCount']==15 and notices['identifiedLicenseCount']==14 and notices['unresolved']==['com.mojang:logging:1.1.1'] and notices['publicBinaryRedistributionReady'] is False,'Wrong library notice inventory/public-release scope')
    require(report['minecraftNoticesBuild']==embedded['minecraftNoticesBuild']==binding(ROOT/'artifacts/minecraft-libraries-notices-v1.json') and report['privateFixturePackage'] is True and embedded['privateFixturePackage'] is True and report['publicBinaryRedistributionReady'] is False and embedded['publicBinaryRedistributionReady'] is False,'Private fixture release limitation lost')
    payload_manifest=json.loads(Path(report['embeddedBuildManifest']['path']).read_text())
    for relative,row in notices['payloads'].items():
        verify(row);require(payload_manifest['payloadFilesBeforeManifest'][relative]['sha256']==row['sha256'],'Missing exact Minecraft notice '+relative)
    require(libraries['status']=='passed_actual_pinned_minecraft_library_component_reference' and libraries['minecraftVersion']=='1.20.1' and libraries['libraryCount']==15 and libraries['expectedMask']==255 and libraries['expectedChecks']==41 and libraries['gameJarDownloaded'] is False and libraries['actualMinecraftStartupTested'] is False,'Wrong actual Minecraft dependency reference')
    require(library_session['status']=='passed_actual_minecraft_library_jni_session_reference' and library_session['sessionSource']==session['minecraftSessionSource'] and library_session['imageBuild']==binding(ROOT/'artifacts/java-logging-image-v1.json') and library_session['libraryReference']==session['minecraftLibraryReference'] and len(library_session['cases'])==10 and library_session['localFramesClosed'] and library_session['repeatedInvocationRejected'] and library_session['exceptionMessageExcluded'] and library_session['actualTargetCodeExecuted'] is False,'Missing real Minecraft-library JNI cleanup/failure reference')
    require(session['minecraftLibraryJar']==libraries['probeJar'] and session['minecraftSessionReference']==binding(ROOT/'artifacts/minecraft-libraries-session-reference-v1.json') and session['minecraftLibraryCount']==15 and session['minecraftExpectedMask']==255 and session['minecraftExpectedChecks']==41,'Wrong library session identity/expectations')
    for key in ('runtimeImageBuild','minecraftLibraryReference','minecraftSessionReference','minecraftSessionSource','minecraftSessionObject','minecraftPayloads','minecraftLibraryJar','minecraftLibraryCount','minecraftExpectedMask','minecraftExpectedChecks'):
        require(report[key]==embedded[key]==session[key],'Minecraft image/session metadata differs: '+key)
    expected_payloads={'runtime/ps4-minecraft-libraries-probe.jar':libraries['probeJar'],'runtime/conf/logging.properties':logging_image['loggingConfiguration']}
    for entry in libraries['libraries']:
        row=entry['file'];verify(row);expected_payloads['runtime/minecraft-libs/'+Path(row['path']).name]=row
    require(len(expected_payloads)==17 and session['minecraftPayloads']==expected_payloads and report['runtimeLayout']['runtimeFileCount']==52,'Missing/extra Minecraft runtime fixtures')
    for relative,row in expected_payloads.items():
        require(report['runtimePayloads'][relative]['originalCompiledBinding']==row,'Wrong Minecraft payload bytes: '+relative)
        source=Path(session['bootstrapSource']['path']).read_text()
        require('check_file("/app0/'+relative+'",'+str(row['bytes'])+',"'+row['sha256']+'"' in source,'Missing exact preflight for '+relative)
        if relative.endswith('.jar'):require('/app0/'+relative in source.split('"-Djava.class.path=',1)[1].split('"',1)[0],'Minecraft JAR absent from actual classpath: '+relative)
    native=read('java-management-native-reference-v1.json')
    require(native['status']=='passed_actual_management_native_bodies_with_host_jmm' and native['result']['checks']==19 and native['result']['registered']==66 and native['result']['nativeCalls']>=15 and native['result']['distinctNativeMethods']>=8 and native['moduleBuild']==binding(ROOT/'artifacts/java-management-build-v1.json'),'Missing real JNI/JMM reference execution')
    integration=read('java-management-integration-reference-v1.json')
    require(integration['status']=='passed_management_registry_image_and_compiled_table_checks' and integration['registryChecks']>=17000 and integration['malformedImageCasesRejected']==3 and integration['actualJniPointersVerified']==4340 and integration['actualRelativeRelocationsVerified']==8680 and integration['separateVmStateStorageVerified'],'Missing registry/image rejection and actual table checks')
    extension=read('java-management-runtime-v1.json')
    require(extension['status']=='strict_linked_management_gpu_runtime_candidate' and extension['staticBindings']==4340 and len(extension['addedBindings'])==67 and extension['preservedVmMembers']==503 and extension['preservedManagementMembers']==8 and extension['managementPrivateStateSymbol']=='ps4java_management_vm_state','Wrong historical native management-library extension')
    for key in ('registrySource','registryObject','tableSource','tableObject','hotspotArchive','managementArchive','strictLink'):verify(extension[key])
    linked=read('gpu-stb-session-link-reference-1.41-v3.json')
    require(linked['status']=='passed_actual_gpu_stb_session_link_inspection' and linked['actualJniMappingsVerified']==4417 and linked['actualJniPointerRelocationsVerified']==8834 and linked['sourceExecutable']==report['sourceExecutable'],'Session table checks target another executable')
    baseline_management=json.loads((ROOT/'artifacts/gpu-java-window-build-1.26.json').read_text());verify(binding(ROOT/'artifacts/gpu-java-window-build-1.26.json'))
    session_test=read('gpu-management-session-reference-1.26.json')
    require(session_test['status']=='passed_actual_management_jni_session_reference' and session_test['sessionSource']==session['managementSessionSource'] and session['managementJar']==baseline_management['managementJar'] and len(session_test['cases'])==4 and session_test['targetManagementBeforeGpuSessions'] and session_test['exceptionMessageExcluded'],'Missing actual JNI session recovery/call-order reference')
    feature=read('hotspot-audio-format-vm-v1.json')
    initializers=read('nio-initializers-build-v1.json')
    reference=read('nio-initializers-reference-v1.json')
    names=['JNI_OnLoad_net','Java_sun_nio_ch_IOUtil_initIDs','Java_sun_nio_ch_IOUtil_iovMax','Java_sun_nio_ch_IOUtil_fdVal','Java_sun_nio_ch_IOUtil_setfdVal','Java_sun_nio_ch_FileChannelImpl_initIDs','Java_sun_nio_ch_FileChannelImpl_maxDirectTransferSize0']
    require(initializers['status']=='compiled_actual_pinned_net_nio_initializers' and initializers['sourceCommit']==management['sourceCommit'] and initializers['nativeBindings']==names and initializers['bindingCount']==7,'Wrong pinned NIO initializer build')
    require(reference['status']=='passed_actual_initializer_bodies_with_real_host_jni' and reference['build']==binding(ROOT/'artifacts/nio-initializers-build-v1.json') and reference['registeredTargetBindings']==7 and reference['actualTargetCodeExecuted'] is False and reference['realHostJniFieldAccess'] and reference['hostSocketSysconfAndPageOperationsInjected'] and reference['hostOrConsoleNetworkingClaimed'] is False,'Missing actual initializer JNI reference with explicit injected OS scope')
    registry_reference=read('nio-initializers-registry-v1.json')
    require(registry_reference['status']=='passed_actual_nio_registry_with_injected_uncalled_addresses' and registry_reference['runtimeCandidate']==binding(ROOT/'artifacts/hotspot-nio-init-v1.json') and registry_reference['checks']>=17000 and registry_reference['preservedTableRows']==4340 and registry_reference['addedTableRows']==7 and registry_reference['netOnLoadAdmissionOnly'] and registry_reference['addressesCalled'] is False and [case['entries'] for case in registry_reference['cases']]==[3,4096,4347,8192],'Missing production NIO registry reference')
    require([case['name'] for case in reference['cases']]==['supported','unsupported-sockets','unsupported-reuseport','invalid-page','rejected-jni-version'] and reference['descriptorFieldRoundTrip'] and reference['invalidPageRejected'] and reference['upstreamIovFallbackVerified'] and reference['ipv6DisabledExplicitly'],'Missing initializer failure cases')
    require(feature['staticBindings']==4347 and feature['preservedBindings']==4340 and feature['addedBindings']==names and feature['registryCapacity']==8192,'NIO extension changed preserved bindings or registry capacity')
    for key,value in [('nativeInitializationBuild',binding(ROOT/'artifacts/nio-initializers-build-v1.json')),('nativeInitializationReference',binding(ROOT/'artifacts/nio-initializers-reference-v1.json')),('nativeInitializationArchive',initializers['archive'])]:
        require(feature[key]==session[key]==report[key]==embedded[key]==value,'NIO component identity differs: '+key)
        verify(value)
    require(session['nativeInitializationBindings']==report['nativeInitializationBindings']==embedded['nativeInitializationBindings']==names,'NIO binding metadata differs')
    new_io=json.loads(Path(session['nioRuntimeBuild']['path']).read_text())
    inet=json.loads(Path(session['optionsRuntimeBuild']['path']).read_text())
    actual=json.loads(Path(session['actualGlfwRuntimeBuild']['path']).read_text())
    require(actual['tableSource']==inet['tableSource'] and actual['tableObject']==inet['tableObject'] and actual['registrySource']==feature['registrySource'] and actual['registryObject']==feature['registryObject'] and actual['baselineManagementBindingsPreserved']==4340 and actual['staticBindings']==4417 and actual['addedNioBindings']==names,'Actual NIO table/registry manifest differs')
    for key in ('registrySource','registryObject','tableSource','tableObject'):verify(feature[key])
    anchor=' && strcmp(name, "JNI_OnLoad_nio")'
    require(Path(feature['registrySource']['path']).read_text()==Path(extension['registrySource']['path']).read_text().replace(anchor,anchor+' && strcmp(name, "JNI_OnLoad_net")'),'Registry changed beyond exact net OnLoad admission')
    link=next(c['command'] for c in session['commands'] if '-pie' in c['command'])
    require(link.count(initializers['archive']['path'])==1 and link.count(feature['hotspotArchive']['path'])==1 and link.count(inet['tableObject']['path'])==1 and new_io['tableObject']['path'] not in link and feature['tableObject']['path'] not in link and extension['hotspotArchive']['path'] not in link and extension['tableObject']['path'] not in link,'NIO initializer/VM/table not linked exactly once or old runtime retained')
    require(feature['status']=='strict_linked_audio_format_image_gate_with_preserved_vm' and feature['compiled']==feature['selected']==510 and feature['allVmMembersUseConsistentFeatures'] and not feature['oldFeatureDisabledVmObjectsRetained'] and feature['realJmmCodeInFinalElf'],'No consistent real management VM')
    require(feature['imageBuild']==binding(ROOT/'artifacts/java-audio-format-image-v2.json') and feature['reusedEnabledObjects']==508,'Corrected VM must retain508 enabled members and bind the new image')
    nio_vm=read('hotspot-nio-init-v1.json')
    prior_units={u['member']:u for u in nio_vm['units']};current_units={u['member']:u for u in feature['units']}
    require(set(prior_units)==set(current_units) and all(current_units[k]['object']==v['object'] for k,v in prior_units.items() if k not in ('zero-hotspot-primitives.o','share-classfile-verifier.o')) and feature['extraCpuForwarders']==nio_vm['extraCpuForwarders'],'Enabled VM members changed beyond image gate')
    old_primitive=prior_units['zero-hotspot-primitives.o'];new_primitive=current_units['zero-hotspot-primitives.o']
    old_gate='const uint64_t pinned_image_bytes = '+str(nio_vm['imageGateBytes'])+'ULL;';new_gate='const uint64_t pinned_image_bytes = '+str(feature['imageGateBytes'])+'ULL;'
    require(Path(new_primitive['source']['path']).read_text().replace(new_gate,old_gate)==Path(old_primitive['source']['path']).read_text() and feature['registrySource']==nio_vm['registrySource'] and feature['tableSource']==nio_vm['tableSource'],'VM source change exceeds exact image-size constant')
    require(session['managementFeatureBuild']==binding(ROOT/'artifacts/hotspot-audio-format-vm-v1.json') and session['activeJvmArchive']==session['preservedJvmArchive']==feature['hotspotArchive'] and session['runtimeImage']==feature['runtimeImage'] and session['imageGateBytes']==feature['imageGateBytes'] and session['realJmmCodeInFinalElf'] and session['allVmMembersRecompiledWithManagement'] and session['vmMembers']==510,'Wrong active feature-enabled VM/image gate')
    legacy=read('legacy-verifier-reference-v1.json')
    require(legacy['status']=='compiled_orbis_and_passed_actual_legacy_verifier_host_jni' and legacy['actualJomlClassesVerified']==4 and legacy['malformedBytecodeRejected']==3 and legacy['productionVerificationDisabled'] is False and legacy['jarRewritten'] is False,'Missing actual old-format verifier execution/rejection proof')
    require(feature['legacyVerifierReference']==binding(ROOT/'artifacts/legacy-verifier-reference-v1.json') and feature['legacyVerifierObject']==legacy['targetObject'] and feature['productionVerificationDisabled'] is False and feature['jarRewritten'] is False,'Wrong actual static verifier binding/policy')
    verify(feature['legacyVerifierObject']);verify(feature['legacyVerifierPatch'])
    ancestor=read('hotspot-logging-vm-v1.json');original_units={u['member']:u for u in ancestor['units']}
    require(set(original_units)==set(current_units) and all(current_units[k]['object']==u['object'] for k,u in original_units.items() if k not in ('share-classfile-verifier.o','zero-hotspot-primitives.o')),'VM members changed beyond inference resolver')
    hook=current_units['share-classfile-verifier.o'];patch=json.loads(Path(feature['legacyVerifierPatch']['path']).read_text())
    replacement=patch['replacement'];original_text=Path(original_units['share-classfile-verifier.o']['source']['path']).read_text()
    hook_text=Path(hook['source']['path']).read_text()
    require(hook_text.count(replacement)==1 and patch['allOtherSourceTextPreserved'] and not patch['verificationDisabled'] and not patch['dynamicLoaderPolicyChanged'],'Legacy verifier source policy differs')
    helper=ROOT/'native/openjdk/prepare-source.py';verify(binding(helper))
    spec=importlib.util.spec_from_file_location('v141_exact_static_verifier_patch',helper)
    extract=importlib.util.module_from_spec(spec);spec.loader.exec_module(extract)
    original_function=extract.extract_function(original_text,patch['function'])
    require(hook_text.replace(replacement,original_function)==original_text,'Verifier changed outside exact static symbol resolver')
    verify(hook['source']);verify(hook['object'])
    require('-Xverify:none' not in Path(session['bootstrapSource']['path']).read_text() and '-noverify' not in Path(session['bootstrapSource']['path']).read_text(),'Production verifier bypass')
    regression=read('gpu-trace-regression-reference-1.31.json')
    require(regression['status']=='passed_real_failed_trace_bound_regression' and regression['checks']==3 and regression['failedRunStillRejected'] and regression['originalCollectorRejectionPreserved'] and not regression['hardwarePositiveAccepted'],'Failed real trace regression not retained')
    legacy_link=read('legacy-verifier-link-reference-1.41.json')
    require(legacy_link['status']=='passed_actual_elf_legacy_verifier_routing' and legacy_link['sourceExecutable']==report['sourceExecutable'] and legacy_link['directEngineCall'] and legacy_link['dynamicResolverCallsAbsent'],'Missing actual target inference-engine call routing')
    require(session['attachMechanismExplicitlyDisabled'] and session['attachMechanismAvailable'] is False and session['threadCpuTimeSupported'] is False,'Unavailable optional VM service policy differs')
    bootstrap=Path(session['bootstrapSource']['path']).read_text()
    require(bootstrap.count('"-XX:+DisableAttachMechanism"')==1,'Optional attach not disabled exactly once')
    log_path='/data/ps4java/gpu-probe/v141-'+session['buildId']+'-{run}-class-load.log'
    log_option='-Xlog:class+load=info,class+init=info,exceptions=info:file='+log_path+'::filecount=0'
    require(session['classLoadLogPath']==log_path and session['classLoadLogOption']==log_option and session['classLoadLogCollectionLimit']==2097152 and bootstrap.count('"'+log_option.replace('{run}','%llu')+'"')==1 and 'snprintf(run_log_option' in bootstrap,'Class-load diagnostic log identity/option differs')
    header=Path(session['outputDirectory'])/'zero_probe_inputs.h';verify(binding(header));header_text=header.read_text()
    require(header_text.count(session['runtimeImage']['sha256'])==1 and header_text.count(str(session['runtimeImage']['bytes'])+'ULL')==1 and management['runtimeImage']['sha256'] not in header_text,'Bootstrap image preflight does not bind corrected module map')
    verify(feature['hotspotArchive']);verify(feature['strictLink'])
    for key in ('managementFeatureBuild','managementImageBuild','classLoadLogPath','classLoadLogOption','classLoadLogCollectionLimit','realJmmCodeInFinalElf','allVmMembersRecompiledWithManagement','vmMembers','imageGateBytes','attachMechanismExplicitlyDisabled','threadCpuTimeSupported'):
        require(embedded[key]==session[key],'Feature metadata/session differs: '+key)
    for key in ('managementImageBuild','classLoadLogPath','classLoadLogOption','classLoadLogCollectionLimit'):
        require(report[key]==session[key],'Image/diagnostic package metadata differs: '+key)
    input_link=read('gpu-input-link-reference-1.41.json')
    require(input_link['status']=='passed_actual_compiled_gpu_input_lifecycle' and input_link['sourceExecutable']==report['sourceExecutable'] and input_link['sessionBuild']==report['sessionReport'] and input_link['configuredBeforeVmCreation'],'Missing actual input lifecycle link checks')
    for name in ('gpu-input-reference-1.24.json','gpu-input-source-reference-1.24.json','gpu-input-quarantine-reference-1.24.json','gpu-input-receipt-reference-1.24.json','gpu-input-java-build-1.25.json','gpu-stb-polling-data-reference-1.25.json','gpu-stb-java-reference-1.22.json','gpu-stb-observer-reference-1.23.json','gpu-stb-receipt-reference-1.23.json','gpu-security-reference-1.23.json'):
        read(name)
    # Bound-name optimization differs only by its explicit candidate identity.
    old=ROOT/'native/gpu/elf-fast-v125/elf_fast.py';new=ROOT/'native/gpu/elf-fast-v141/elf_fast.py'
    verify(binding(old));verify(binding(new))
    require(new.read_text().replace('1.41','1.25').replace('v141','v125')==old.read_text(),'ELF name extraction semantics changed')
    source=Path(session['bootstrapSource']['path']).read_text()
    jar=session['managementJar'];verify(jar)
    require('check_file("/app0/runtime/ps4-java-management-probe.jar",'+str(jar['bytes'])+',"'+jar['sha256']+'"' in source and ':/app0/runtime/ps4-java-management-probe.jar:' in source and '"--add-modules=jdk.unsupported,java.management,java.logging,java.xml,java.desktop"' in source,'Missing actual management JAR preflight/classpath/module roots')
    require(source.count('if(!r->code)r->code=ps4java_gpu_java_management(env,stage);')==1 and source.index('ps4java_gpu_java_management(env,stage)')<source.index('ps4java_gpu_java_window(env)'),'Wrong management invocation')
    require(source.count('if(!r->code)r->code=ps4java_gpu_java_minecraft_libraries(env,stage);')==1 and source.index('ps4java_gpu_java_management(env,stage)')<source.index('ps4java_gpu_java_minecraft_libraries(env,stage)')<source.index('ps4java_gpu_java_window(env)'),'Wrong Minecraft-library invocation/order')
    require(link.count(session['minecraftSessionObject']['path'])==1 and linked['compiledSessionOrder']['semanticExecutionOrder']==['ps4java_gpu_java_management','ps4java_gpu_java_minecraft_libraries','ps4java_gpu_java_minecraft_support','ps4java_gpu_java_window','ps4java_gpu_java_stb','ps4java_gpu_java_audio','ps4java_gpu_java_nio_filesystem','ps4java_gpu_java_xml','ps4java_gpu_java_selector','ps4java_gpu_java_tcp','ps4java_gpu_java_options','ps4java_gpu_java_audio_format','DestroyJavaVM'],'Compiled Minecraft/NIO/XML/selector session path not established')
    for key in ('managementBuild','managementRuntimeBuild','managementJar','managementExpectedChecks'):
        require(embedded[key]==session[key],'Management metadata/session differs: '+key)
    require(report['runtimePayloads']['runtime/ps4-java-management-probe.jar']['originalCompiledBinding']==jar and report['runtimePayloads']['runtime/lib/modules']['originalCompiledBinding']==session['runtimeImage'],'Packaged management payload differs')

    support=read('minecraft-support-reference-v1.json')
    support_session=read('minecraft-support-session-reference-v1.json')
    support_object=read('minecraft-support-orbis-object-v1.json')
    require(support['status']=='passed_actual_minecraft_support_host_reference' and support['libraryCount']==28 and support['addedLibraryCount']==13 and support['expectedMask']==63 and support['expectedChecks']==35 and support['existingCombinedChecks']==41 and support['combined']==dict(libraries=255,libraryChecks=41,support=63,supportChecks=35) and support['heapBytes']==33554432,'Wrong support library host scope')
    require(support_session['status']=='passed_actual_minecraft_support_jni_session_reference' and len(support_session['cases'])==10 and support_session['localFramesClosed'] and support_session['repeatedInvocationRejected'] and support_session['exceptionMessageExcluded'] and not support_session['actualTargetCodeExecuted'],'Wrong support JNI reference scope')
    require(support_object['status']=='compiled_actual_minecraft_support_orbis_jni_object' and support_object['source']==support_session['sessionSource']==session['supportSource'] and support_object['object']==session['supportObject'],'Support target/host source differs')
    for key in ('supportReference','supportSessionReference','supportObjectBuild','supportSource','supportObject','supportPayloads','supportProbeJar','supportLibraryCount','supportAddedLibraryCount','supportExpectedMask','supportExpectedChecks','nettyAllocationPolicy'):
        require(report[key]==embedded[key]==session[key],'Support metadata differs: '+key)
    require(session['supportReference']==binding(ROOT/'artifacts/minecraft-support-reference-v1.json') and session['supportSessionReference']==binding(ROOT/'artifacts/minecraft-support-session-reference-v1.json') and session['supportObjectBuild']==binding(ROOT/'artifacts/minecraft-support-orbis-object-v1.json'),'Support reference identity differs')
    expected_support={'runtime/ps4-minecraft-support-probe.jar':support['probeJar']}
    for entry in support['libraries']:
        item=entry['file']
        if entry['name'] not in {e['name'] for e in libraries['libraries']}:expected_support['runtime/minecraft-libs/'+Path(item['path']).name]=item
    require(len(expected_support)==14 and session['supportPayloads']==expected_support and not set(expected_support)&set(expected_payloads),'Support payload set differs')
    for relative,item in expected_support.items():
        verify(item)
        require(report['runtimePayloads'][relative]['originalCompiledBinding']==item,'Support runtime bytes differ: '+relative)
        require('check_file("/app0/'+relative+'",'+str(item['bytes'])+',"'+item['sha256']+'"' in source and '/app0/'+relative in source.split('"-Djava.class.path=',1)[1].split('"',1)[0],'Support preflight/classpath missing: '+relative)
    require(link.count(session['supportObject']['path'])==1 and source.count('ps4java_gpu_java_minecraft_support(env,stage)')==1 and source.index('ps4java_gpu_java_minecraft_libraries(env,stage)')<source.index('ps4java_gpu_java_minecraft_support(env,stage)')<source.index('ps4java_gpu_java_window(env)'),'Support object/session order differs')
    require(all(source.count('"'+option+'"')==1 for option in ('-Dio.netty.noUnsafe=true','-Dio.netty.noPreferDirect=true','-Xmx32m')),'Bounded diagnostic allocation policy differs')
    support_notices=read('minecraft-support-notices-v1.json')
    require(support_notices['libraryReference']==session['supportReference'] and support_notices['libraryCount']==13 and not support_notices['publicBinaryRedistributionReady'] and report['supportNoticesBuild']==embedded['supportNoticesBuild']==binding(ROOT/'artifacts/minecraft-support-notices-v1.json'),'Support notice identity/scope differs')
    for relative,item in support_notices['payloads'].items():
        verify(item);require(payload_manifest['payloadFilesBeforeManifest'][relative]['sha256']==item['sha256'],'Missing support notice: '+relative)

    timezone=read('java-tzdb-build-v1.json')
    tz_reference=read('minecraft-support-tzdb-reference-v1.json')
    require(timezone['sourceCommit']=='4393b4c31a406bdf46aea1c092c1828846a5b962' and timezone['runtimeTzdb']==session['timezoneData'] and timezone['runtimeTzdb']['sha256']==timezone['independentBuildTzdb']['sha256'],'Wrong source-built timezone data')
    require(tz_reference['status']=='passed_minecraft_support_tzdb_host_reference' and tz_reference['sourceTzdbBuild']==session['timezoneBuild'] and tz_reference['runtimeTzdb']==session['timezoneData'] and tz_reference['combinedChecks']==76 and tz_reference['heapBytes']==33554432,'Wrong timezone repair host reference')
    require(tz_reference['missingTzdb']['result']==dict(libraries=255,libraryChecks=41,support=55,supportChecks=31) and tz_reference['repairedTzdb']['result']==dict(libraries=255,libraryChecks=41,support=63,supportChecks=35),'Missing exact old-failure/new-repair host comparison')
    for key in ('timezoneBuild','timezoneReference','timezoneData','timezonePayloads','timezonePreflight','sourcePatch','vmOrJavaProbeChanged','timezonePropertyOverrideAdded'):
        require(report[key]==embedded[key]==session[key],'Timezone metadata differs: '+key)
    require(session['timezoneBuild']==binding(ROOT/'artifacts/java-tzdb-build-v1.json') and session['timezoneReference']==binding(ROOT/'artifacts/minecraft-support-tzdb-reference-v1.json') and session['timezonePayloads']=={'runtime/lib/tzdb.dat':session['timezoneData']} and session['timezonePreflight'] and session['vmOrJavaProbeChanged'] and not session['timezonePropertyOverrideAdded'],'Timezone identity/policy differs')
    item=session['timezoneData'];verify(item)
    require(report['runtimePayloads']['runtime/lib/tzdb.dat']['originalCompiledBinding']==item and source.count('check_file("/app0/runtime/lib/tzdb.dat",'+str(item['bytes'])+',"'+item['sha256']+'"')==1,'Missing actual timezone preflight/runtime payload')
    require('"-Duser.timezone=' not in source,'Timezone data bypass through target property')
    # The immutable1.33 receipt retains the exact timezone-only source diff.
    # This revision adds explicit NIO hooks; verify their separate strict gate.
    verify(session['baselineSession'])
    previous=json.loads(Path(session['baselineSession']['path']).read_text())
    require(previous['appVersion']=='1.33','NIO preservation baseline differs')
    for key in ('supportReference','supportSessionReference','supportSource','supportObject','supportProbeJar','supportPayloads','minecraftPayloads','minecraftSessionObject','timezoneData'):
        require(session[key]==previous[key],'NIO extension changed accepted VM/image/Java fixtures: '+key)
    path=ROOT/'native/audio-format-diagnostics-v141/delivery-gate-v2.py';verify(binding(path))
    spec=importlib.util.spec_from_file_location('nio134_delivery_gate',path);gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
    gate.validate(report,embedded,session,verify,require,payload_manifest)
    for index,legal in enumerate(timezone['legalFiles']):
        verify(legal);relative='notices/java-tzdb/'+str(index)+'-'+Path(legal['path']).name
        require(payload_manifest['payloadFilesBeforeManifest'][relative]['sha256']==legal['sha256'],'Missing exact timezone source notice')
