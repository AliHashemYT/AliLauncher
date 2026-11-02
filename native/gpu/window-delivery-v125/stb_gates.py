"""Bind every new STB candidate/reference to the exact1.25 session before upload."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]

def validate(report,rows,binding,require):
    def verify(row):
        p=Path(row['path']).resolve()
        if p in rows:require(rows[p]==row,'Conflicting STB input: '+str(p))
        else:
            require(binding(p)==row,'Changed STB input: '+str(p));rows[p]=row
    def read(name):
        p=ROOT/'artifacts'/name;verify(binding(p));data=json.loads(p.read_text())
        require(data.get('consoleTested') is False and data.get('nativePlay') is False,'STB PC artifact exceeds scope: '+name)
        for row in data['inputs']:verify(row)
        if 'verifiedInputClosure' in data:
            verify(data['verifiedInputClosure']);closure=json.loads(Path(data['verifiedInputClosure']['path']).read_text())
            require(type(closure) is list and len(closure)==data['verifiedInputCount'],'STB input closure count')
            for row in closure:verify(row)
        return data
    session_path=Path(report['sessionReport']['path']);verify(report['sessionReport']);session=json.loads(session_path.read_text())
    for row in session['inputs']:verify(row)
    runtime=read('gpu-stb-runtime-build-1.22.json')
    require(runtime['status']=='compiled_and_strict_linked_gpu_openal_stb_runtime' and runtime['staticBindings']==4273 and
            runtime['baselineBindingsPreserved']==4057 and len(runtime['addedBindings'])==216 and runtime['registryCapacity']==8192 and
            runtime['baselineConsoleSourceAssociationVerified'] is True and runtime['baselineConsoleRunId']=='1864729' and
            runtime['baselineConsolePackageSha256']=='ae0f6c6d3fc650adf981cf4d4e2b26b7f6c8fb94d17d99a800fe38ef67291ba0' and
            session['stbRuntimeBuild']==binding(ROOT/'artifacts/gpu-stb-runtime-build-1.22.json')==report['stbRuntimeBuild'] and
            session['coreJar']==runtime['coreJar'] and session['javaStbJar']==runtime['stbJar'] and
            session['nativeStbArchive']==runtime['nativeStbArchive'] and session['preservedJvmArchive']==runtime['hotspotArchive'],
            'STB runtime/baseline association changed')
    require(len(runtime['changedCoreEntries'])==1 and runtime['changedCoreEntries'][0]['name']=='org/lwjgl/system/Library.class' and
            runtime['baselineCoreEntriesPreserved'] is True and runtime['preservedCoreEntries']==318 and runtime['preservedVmMembers']==503,
            'Unrelated JVM/core change')
    for key in ('coreJar','stbJar','hotspotArchive','tableSource','tableObject','nativeStbArchive','baselineConsoleReceipt','preservedVmMemberHashesManifest'):verify(runtime[key])
    reference=read('gpu-stb-runtime-reference-1.22.json')
    require(reference['status']=='passed_pc_gpu_openal_stb_registry_reference' and reference['candidateBuildReport']==report['stbRuntimeBuild'] and
            reference['productionRegistryExecuted'] is True and reference['registryChecks']>=20945 and reference['actualTableNamesExercised']==4273 and
            len(reference['rejectedMutations'])>=7 and reference['actualTargetJniExecuted'] is False,'Missing actual STB resolver checks')
    java=read('gpu-stb-java-build-1.25.json')
    require(java['status']=='compiled_private_java_stb_gpu_fixture' and java['expectedResult']==511 and java['expectedFrames']==2 and
            java['expectedFlips']==3 and java['expectedPhases']==list(range(5)) and java['jar']==session['javaStbSessionJar'] and
            binding(ROOT/'artifacts/gpu-stb-java-build-1.25.json')==session['stbJavaBuild']==report['stbJavaBuild'], 'STB fixture binding changed')
    for key in ('jar','nativeSource','nativeHeader'):verify(java[key])
    for notice in java['notices']:verify(notice)
    data=read('gpu-stb-java-reference-1.22.json')
    require(data['status']=='passed_desktop_java_stb_gpu_data_reference' and data['casesPassed']==4 and data['actualJavaExecuted'] is True and
            data['actualStbJniExecuted'] is True and data['gpuExecuted'] is False and len(data['workers'])==2 and
            all(w['checks']>=200 for w in data['workers']) and java['referenceReport']==binding(ROOT/'artifacts/gpu-stb-java-reference-1.22.json'),
            'Missing actual Java PNG/font reference')
    observer=read('gpu-stb-observer-reference-1.23.json')
    require(observer['status']=='passed_actual_stb_observer_supplied_boundary_reference' and observer['checks']>=576 and
            observer['actualProductionCppExecuted'] is True and observer['actualGpuExecuted'] is False and
            observer['syntheticFullConsoleReceiptConstructed'] is False and
            java['nativeSource'] in observer['inputs'] and java['nativeHeader'] in observer['inputs'], 'Missing actual STB JNI observer checks')
    linked=read('gpu-stb-session-link-reference-1.25.json')
    require(linked['status']=='passed_actual_gpu_stb_session_link_inspection' and linked['sourceExecutable']==report['sourceExecutable'] and
            linked['sessionBuild']==report['sessionReport'] and linked['runtimeBuild']==report['stbRuntimeBuild'] and
            linked['actualJniMappingsVerified']==4273 and linked['actualJniPointerRelocationsVerified']==8546 and
            linked['compiledCoreAndGlExpectationsMatch'] is True and linked['elfFastHelperNormalizedSourceEqual'] is True and
            linked['compiledSessionOrder']['semanticExecutionOrder']==['ps4java_gpu_java_window','ps4java_gpu_java_stb','ps4java_gpu_java_audio','DestroyJavaVM'] and
            linked['actualTls']['fileBytes']==linked['actualTls']['memoryBytes']==session['compiledTlsBytes'] and linked['actualTls']['alignment']==32 and
            linked['actualTargetCodeExecuted'] is False,'Missing final STB/JNI/GPU linkage checks')
    receipt=read('gpu-stb-receipt-reference-1.23.json')
    require(receipt['status']=='passed_stb_summary_and_low_level_trace_reference' and receipt['negativeChecks']>=392 and
            receipt['abstractTraceGrammarAccepts']==2 and receipt['fullHardwareReceiptConstructed'] is False and
            receipt['fullHardwareReceiptAccepted'] is False,'Missing STB malformed-output checks')
    verify(binding(__file__))
    security=read('gpu-security-reference-1.23.json')
    require(security['status']=='passed_generated_bsd_security_and_missing_config_reference' and
            security['missingConfigReproduced'] is True and security['generatedConfigSha256VectorPassed'] is True and
            security['actualTargetJniExecuted'] is False and security['generatorOs']=='bsd' and security['generatorArch']=='amd64' and
            report['securityReference']==session['securityReference']==binding(ROOT/'artifacts/gpu-security-reference-1.23.json') and
            report['securityFile']==session['securityFile']==security['securityFile'] and session['securityConfigPreflight'] is True,
            'Missing actual security-configuration failure/success reference')
    verify(security['securityFile'])
    bootstrap=Path(session['bootstrapSource']['path']).read_text();sec=security['securityFile']
    require('check_file("/app0/runtime/conf/security/java.security",'+str(sec['bytes'])+',"'+sec['sha256']+'"' in bootstrap,
            'Security configuration SHA/size preflight is absent')
    preserved=read('gpu-freeze-reference-1.25.json')
    require(preserved['status']=='passed_immutable_preservation_reuse_reference' and preserved['checks']>=5 and
            all(preserved[k] is True for k in ('reusedCopyRehashed','changedSourceCopiedSeparately','tamperedCopyRejected','duplicateOriginalRejected','changedIndexRejected')) and
            preserved['fullHardwareReceiptConstructed'] is False and preserved['realFtpUsed'] is False,'Missing immutable preservation checks')
    home=read('gpu-stb-home-reference-1.23.json')
    require(home['status']=='passed_actual_stb_minimal_home_configuration_reference' and
            home['unchangedJavaBuild']==binding(ROOT/'artifacts/gpu-stb-java-build-1.22.json') and
            home['unchangedWorkerJar']==json.loads((ROOT/'artifacts/gpu-stb-java-build-1.22.json').read_text())['jar'] and home['securityFile']==session['securityFile'] and
            home['withConfigurationPassed'] is True and home['withoutConfigurationReproducedInternalError'] is True and
            home['actualStbJniExecuted'] is True and home['successWorkers']==2 and home['checksPerWorker']==295 and
            home['actualGpuExecuted'] is False,'Missing exact unchanged STB-worker configuration failure/recovery check')
    for row in home['logs']:verify(row)

    verify(report['embeddedMetadata'])
    embedded=json.loads(Path(report['embeddedMetadata']['path']).read_text())
    for key,name,status in [('gpuInputBuild','gpu-input-reference-1.24.json','passed_actual_glfw_gpu_input_and_strict_native_link'),('gpuInputSourceBuild','gpu-input-source-reference-1.24.json','passed_production_orbis_input_source_and_native_compile')]:
        data=read(name)
        require(data['status']==status and embedded[key]==session[key]==binding(ROOT/'artifacts'/name),'Missing actual GPU input reference')
    require(embedded['inputConfiguredBeforeVm'] is True and session['inputConfiguredBeforeVm'] is True,'Input source configuration absent')
    input_parser=ROOT/'native/gpu/window-delivery-v124/input_receipt.py';verify(binding(input_parser))
    malformed=read('gpu-input-receipt-reference-1.24.json')
    require(malformed['status']=='passed_negative_gpu_input_receipt_reference' and malformed['checks']>=100 and malformed['validator']==binding(input_parser) and malformed['fullHardwareReceiptConstructed'] is False,'Missing malformed GPU input evidence checks')

    input_ref=json.loads((ROOT/'artifacts/gpu-input-reference-1.24.json').read_text())
    require(session['glfwArchive']==input_ref['archive'],'GPU input archive not actually selected')
    linked=read('gpu-input-link-reference-1.25.json')
    require(linked['status']=='passed_actual_compiled_gpu_input_lifecycle' and linked['sourceExecutable']==report['sourceExecutable'] and linked['sessionBuild']==report['sessionReport'] and linked['configuredBeforeVmCreation'] is True,'Missing final compiled input lifecycle')

    quarantine=read('gpu-input-quarantine-reference-1.24.json')
    require(quarantine['status']=='passed_actual_gpu_input_egl_quarantine_reference' and quarantine['cases']==2,'Missing EGL/input quarantine checks')

    polling=read('gpu-input-java-build-1.25.json')
    require(polling['status']=='compiled_and_inspected_actual_java_gpu_input_polling' and polling['dataWorkerAndResourcesUnchanged'] is True and embedded['inputPollingBuild']==session['inputPollingBuild']==binding(ROOT/'artifacts/gpu-input-java-build-1.25.json'),'Missing actual compiled Java polling')
    for key in ('javaWindowJar','javaStbSessionJar'):
        require(session[key]==polling['jars'][key] and polling['comparisons'][key]['otherEntriesUnchanged'] is True and polling['compiledPolling'][key]['pollAfterWindowCreation'] is True and polling['compiledPolling'][key]['pollInsideCompiledFrameLoop'] is True,'Incorrect Java polling fixture '+key)
        verify(polling['jars'][key])

    data=read('gpu-stb-polling-data-reference-1.25.json')
    require(data['status']=='passed_actual_stb_data_with_polling_fixture' and data['workerJar']==session['javaStbSessionJar'] and data['pollingBuild']==session['inputPollingBuild'] and data['casesPassed']==4 and len(data['workers'])==2 and all(w['checks']==295 for w in data['workers']) and data['actualJavaExecuted'] is True and data['actualStbJniExecuted'] is True and data['actualGpuExecuted'] is False,'Missing actual STB data checks for the changed polling JAR')

    partial_path=ROOT/'artifacts/gpu-window-console-1.24-partial.json';verify(binding(partial_path));partial=json.loads(partial_path.read_text())
    require(partial['status']=='partial_console_gpu_audio_and_device_cleanup_verified_polling_not_exercised' and partial['runId']=='2035306' and partial['formalReason']=='GPU input: incomplete lifecycle' and partial['gpuInput']['keyboardReads']==partial['gpuInput']['mouseReads']==0 and partial['gpuInput']['starts']==partial['gpuInput']['stops']==2 and partial['completeInputIntegrationVerified'] is False,'Missing exact1.24 polling failure evidence')
    for row in [partial['formalReceipt'],partial['delivery'],*partial['rawRecords']]:verify(row)
