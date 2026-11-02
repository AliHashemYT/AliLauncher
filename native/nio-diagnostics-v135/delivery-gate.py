"""Independent1.35 gates for new native bindings, byte payloads and JNI hooks."""
import ast,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
FIELDS=('nioRuntimeBuild','nioJavaReference','nioSessionReference','nioSessionSource','nioSessionObject','nioPayloads','nioProbeJar','nioExpectedMask','nioExpectedCounts','previousFailedSession','firstInitFailureReference','bsdProviderReference')
def validate(report,embedded,session,verify,require,payload_manifest):
    def read(row):verify(row);return json.loads(Path(row['path']).read_text())
    for key in FIELDS:require(report[key]==embedded[key]==session[key],'NIO package metadata differs: '+key)
    init=read(session['firstInitFailureReference']);provider=read(session['bsdProviderReference'])
    require(init['status']=='passed_first_native_failure_and_class_initialization_log_reference' and init['checks']==2 and init['selectors']=='class+load=info,class+init=info,exceptions=info' and init['hostOnly'] and not init['consoleTested'],'Missing first-failure log reference')
    require(provider['status']=='passed_pinned_bsd_directory_provider_with_production_jni_host_reference' and provider['javaChecks']==15 and provider['nativeChecks']==25 and provider['productionJniExecuted'] and provider['kernelCallsInjected'] and not provider['consoleTested'],'Missing source BSD provider directory reference')
    regression_path=ROOT/'artifacts/nio-real-regression-reference-v135.json'
    verify(dict(path=str(regression_path.resolve()),bytes=regression_path.stat().st_size,sha256=__import__('hashlib').sha256(regression_path.read_bytes()).hexdigest()))
    regression=json.loads(regression_path.read_text());verify(regression['validator']);verify(regression['testSource']);verify(regression['rawSummary']);verify(regression['rawTrace'])
    require(regression['status']=='passed_real_134_failed_run_remains_rejected_by_135' and regression['checks']==5 and not regression['summaryOrIdentityModified'] and not regression['fullHardwareReceiptConstructed'] and not regression['hardwarePositiveAccepted'],'Real1.34 failure must remain rejected')
    vm=read(session['nioRuntimeBuild']);java=read(session['nioJavaReference']);jni=read(session['nioSessionReference'])
    receipt_path=ROOT/'artifacts/nio-receipt-reference-v1.json'
    verify(dict(path=str(receipt_path.resolve()),bytes=receipt_path.stat().st_size,sha256=__import__('hashlib').sha256(receipt_path.read_bytes()).hexdigest()))
    receipt=json.loads(receipt_path.read_text());verify(receipt['validator']);verify(receipt['testSource'])
    require(receipt['status']=='passed_negative_only_nio_receipt_subrecord_reference' and receipt['negativeChecks']>=100 and not receipt['fullHardwareReceiptConstructed'] and not receipt['fullHardwareReceiptAccepted'],'Missing NIO malformed-result/order reference')
    current_validator=ROOT/'native/gpu/window-delivery-v135/record.py';verify(dict(path=str(current_validator.resolve()),bytes=current_validator.stat().st_size,sha256=__import__('hashlib').sha256(current_validator.read_bytes()).hexdigest()))
    def functions(path):
        return {node.name:ast.dump(node,include_attributes=False) for node in ast.parse(Path(path).read_text()).body if isinstance(node,ast.FunctionDef)}
    earlier_functions=functions(receipt['validator']['path']);current_functions=functions(current_validator)
    require(all(earlier_functions[name]==current_functions[name] for name in ('nio_summary','validate_nio_success')),'Negative NIO reference cannot be reused after validator semantics change')
    require(vm['status']=='strict_linked_current_vm_with_24_nio_fs_stream_bindings' and vm['staticBindings']==4371 and vm['preservedBindings']==4347 and len(set(vm['addedBindings']))==24 and vm['preservedHotspotMembers']==510 and not vm['hotspotSourceChanged'] and not vm['javaImageChanged'],'Wrong NIO VM boundary')
    require(java['status']=='passed_automatic_java_filesystem_and_source_crypto_policy_host_reference' and java['expectedMask']==7 and java['expectedDirectoryChecks']==7 and java['expectedStreamChecks']==20 and java['expectedCryptoChecks']==8 and java['probeJar']==session['nioProbeJar'] and java['vmBuild']==session['nioRuntimeBuild'] and not java['consoleTested'] and not java['secureEntropyVerified'],'Wrong automatic NIO Java reference')
    require([case['result']['mask'] for case in java['cases']]==[7,0,3],'Missing policy rejection references')
    require(jni['status']=='passed_actual_nio_java_session_with_desktop_jni' and len(jni['cases'])==8 and jni['source']==session['nioSessionSource'] and jni['javaReference']==session['nioJavaReference'] and jni['expectedCounts']==[7,20,8] and jni['localFramesClosed'] and jni['duplicateInvocationRejected'] and jni['exceptionMessagesExcluded'],'Wrong JNI session/error cleanup reference')
    fs=read(vm['filesystemReference']);streams=read(vm['streamReference'])
    require(fs['totalChecks']==334 and fs['nativeChecks']>=200 and fs['concurrentDirectoryLifecycles']==800 and fs['actualDesktopJniExecuted'] and fs['exactSourcePolicyBytesReadThroughProductionJni'] and not fs['consoleTested'],'Missing production filesystem reference')
    require(streams['checks']==77 and streams['actualDesktopJniExecuted'] and streams['platformCallsInjected'] and not streams['consoleTested'],'Missing actual channel/thread reference')
    required={'runtime/ps4-nio-filesystem-probe.jar':java['probeJar']}
    required.update({'runtime/'+key:row for key,row in java['runtimePayloads'].items()})
    require(len(required)==4 and session['nioPayloads']==required and session['nioExpectedMask']==7 and session['nioExpectedCounts']==[7,20,8],'Unexpected NIO fixtures')
    source=Path(session['bootstrapSource']['path']).read_text()
    for relative,row in required.items():
        verify(row)
        require(report['runtimePayloads'][relative]['originalCompiledBinding']==row and payload_manifest['payloadFilesBeforeManifest'][relative]['sha256']==row['sha256'],'NIO runtime/extracted bytes differ: '+relative)
        preflight='check_file("/app0/'+relative+'",'+str(row['bytes'])+',"'+row['sha256']+'"'
        require(source.count(preflight)==1,'Missing exact NIO preflight: '+relative)
    require(source.count(':/app0/runtime/ps4-nio-filesystem-probe.jar"')==1,'Missing NIO classpath fixture')
    link=next(c['command'] for c in session['commands'] if '-pie' in c['command'])
    require(link.count(session['nioSessionObject']['path'])==1 and link.count(vm['tableObject']['path'])==1 and all(link.count(row['path'])==1 for row in vm['nativeArchives']),'Wrong new native object/archive inclusion')
    require(source.count('const int earlier_code=r->code;')==1 and source.count('if(earlier_code)r->code=earlier_code;')==1,'Earlier failure must survive independent NIO observation')
    require(source.count('ps4java_gpu_java_nio_filesystem(env,"/app0/runtime",nio_output,stage)')==1 and source.index('ps4java_gpu_java_audio(env)')<source.index('ps4java_gpu_java_nio_filesystem(env,')<source.index('vm->DestroyJavaVM()'),'NIO session not after audio/before destruction')
    patches=read(session['sourcePatch']);require(len(patches)==3,'Missing new app source diff')
    baseline=read(session['baselineSession'])
    for patch in patches:
        verify(patch['previous']);verify(patch['current'])
        old=Path(patch['previous']['path']).read_text();current=Path(patch['current']['path']).read_text()
        name=Path(patch['current']['path']).name
        if name=='main.c':
            for hook in ('\nunsigned long long ps4java_gpu_nio_run_id(void){return native_run;}',
                         '\nextern void ps4java_gpu_java_nio_filesystem_json(FILE*);',
                         'ps4java_gpu_java_nio_filesystem_json(out);'):
                require(current.count(hook)==1,'NIO main hook count');current=current.replace(hook,'')
        elif name=='zero_bootstrap_gpu.cpp':
            hooks=('extern "C" int ps4java_gpu_java_nio_filesystem(struct JNIEnv_*,const char*,const char*,void (*)(const char*));\n',
                   'extern "C" unsigned long long ps4java_gpu_nio_run_id(void);\n',':/app0/runtime/ps4-nio-filesystem-probe.jar')
            for hook in hooks:
                require(current.count(hook)==1,'NIO bootstrap hook count');current=current.replace(hook,'')
            for relative,row in required.items():
                line='    if(check_file("/app0/'+relative+'",'+str(row['bytes'])+',"'+row['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n'
                require(current.count(line)==1,'NIO preflight diff');current=current.replace(line,'')
            pattern=r'\n    if\(!r->code \|\| r->code==EPROTO\) \{\n        const int earlier_code=r->code;\n        char nio_output\[256\];\n.*?\n    \}'
            matches=list(re.finditer(pattern,current,re.S));require(len(matches)==1,'NIO invocation source diff');current=current[:matches[0].start()]+current[matches[0].end():]
            current=current.replace(session['classLoadLogOption'],baseline['classLoadLogOption'].replace('v133','v135'))
        require(current.replace('1.35','1.33').replace('v135','v133')==old,'Source changed beyond explicit NIO hooks/version/log identity')
