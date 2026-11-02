"""Retain152's full qualified gates; require the exact isolated TLS-only session delta."""
from pathlib import Path
import importlib.util,json
ROOT=Path(__file__).resolve().parents[3]
FIELDS=('tlsReference','tlsSessionReference','tlsSessionSource','tlsSessionObject','tlsPayloads','tlsExpectedMask','tlsExpectedChecks','tlsExpectedCheckpoints','tlsPreviousSession','tlsPreviousAccepted','tlsPatch')
def validate(report,rows,binding,require):
    def verify(row):
        path=Path(row['path']).resolve()
        if path in rows:require(rows[path]==row,'Conflicting TLS input '+str(path))
        else:require(binding(path)==row,'Changed TLS input '+str(path));rows[path]=row
    def read(row):verify(row);return json.loads(Path(row['path']).read_text())
    def artifact(name):return read(binding(ROOT/'artifacts'/name))
    verify(binding(__file__));historical=artifact('gpu-java-package-1.52.json');old=read(historical['sessionReport']);session=read(report['sessionReport']);embedded=read(report['embeddedMetadata'])
    path=ROOT/'native/gpu/window-delivery-v152/ec_gates-v2.py';verify(binding(path));spec=importlib.util.spec_from_file_location('accepted152_component_gates',path);prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior);prior.validate(historical,rows,binding,require)
    accepted=read(session['tlsPreviousAccepted']);require(accepted['buildId']==old['buildId'] and accepted['selectedCombinedAssertions']==358 and accepted['sourceEcProviderVerifiedOnPs4'] and accepted['cleanExitUserConfirmed'],'Missing accepted152')
    verify(accepted['consoleReceipt']);verify(accepted['delivery'])
    for row in accepted['rawRecords']:verify(row)
    require(session['appVersion']=='1.53' and session['tlsPreviousSession']==historical['sessionReport'],'Wrong TLS predecessor')
    for key in FIELDS:require(report[key]==session[key]==embedded[key],'TLS metadata mismatch '+key)
    ref=read(session['tlsReference']);jni=read(session['tlsSessionReference']);patch=read(session['tlsPatch'])
    require(ref['status']=='passed_seven_interpreted_host_tls_loopback_scenarios' and ref['expectedMask']==127 and ref['expectedChecks']==53 and ref['expectedCheckpoints']==15 and len(ref['scenarios'])==7 and ref['hostInterpreterOnly'] and ref['sourceEcProviderPatched'] and not ref['targetJavaBaseExecuted'],'Wrong TLS functional host reference')
    require(ref['protocol']=='TLSv1.3' and ref['cipherSuite']=='TLS_AES_128_GCM_SHA256' and ref['endpointIdentificationAlgorithm']=='HTTPS' and ref['trustManagerFactory']=='SunJSSE:PKIX' and not ref['customTrustManagerInstalled'],'TLS verification/policy weakened')
    require(ref['independentTestFixturesIdentical'] and ref['deterministicPublicTestKeysOnly'] and not ref['livePrivateKeysOrTokensUsed'] and not ref['systemTrustStoreReadOrWritten'] and not ref['globalTrustBundleApproved'] and not ref['unapprovedTrustSourceCandidateUsed'] and not ref['randomFallbackAllowed'] and ref['connectionsRestrictedToIpv4Loopback'] and ref['contextPerCasePreventsResumption'] and ref['allWorkersJoinedAndSocketsClosed'] and not ref['consoleTested'],'TLS trust/network/scope changed')
    require(jni['status']=='passed_production_tls_jni_callback_and_failure_cases' and jni['caseCount']==len(jni['cases'])==12 and jni['scopedNativeCallbackCount']==1 and jni['globalStaticJniBindingsAdded']==0 and jni['callbacksUnregisteredOnAllRegisteredPaths'] and jni['localFramesClosed'] and jni['duplicateInvocationRejected'] and jni['exceptionMessagesExcluded'] and jni['actualTargetRngUnavailableRetained'] and not jni['completeHardwareReceiptConstructed'],'Missing production TLS JNI cases')
    require(jni['probeBuild']==session['tlsReference'] and jni['probeJar']==ref['probeJar'] and session['tlsPayloads']=={'runtime/ps4-tls-loopback-probe.jar':ref['probeJar']} and session['tlsSessionSource']==jni['source'] and session['tlsExpectedMask']==127 and session['tlsExpectedChecks']==53 and session['tlsExpectedCheckpoints']==15,'Wrong target TLS fixture/callback')
    grammar=artifact('tls-receipt-reference-v153.json');require(grammar['status']=='passed_tls_component_fields_and_checkpoint_failures' and grammar['checks']==158 and grammar['validator']==binding(Path(__file__).parent/'record.py') and not grammar['completeHardwareReceiptConstructed'],'Missing TLS grammar failures')
    for name,count in [('network-prerequisites-receipt-reference-v153.json',365),('ec-receipt-reference-v153.json',66)]:
        value=artifact(name);require(value['checks']==count and value['validator']==binding(Path(__file__).parent/'record.py') and not value['completeHardwareReceiptConstructed'],'Lost prior component grammar')
        for row in value['inputs']:verify(row)
    for value in (ref,jni,grammar):
        for row in value['inputs']:verify(row)
    for row in ref['publicTestResources'].values():verify(row)
    changed={'appVersion','probe','buildId','outputDirectory','identityHeader','executable','mainObject','bootstrapSource','sessionObjects','actualAudioRuntimeBuild','actualGlfwRuntimeBuild','classLoadLogPath','classLoadLogOption','commands','inputs','scope',*FIELDS}
    require(set(session)==set(old)|set(FIELDS),'Unexpected TLS metadata shape')
    for key in old:
        if key not in changed:require(session[key]==old[key],'Changed accepted152 component '+key)
    require(session['activeJvmArchive']==old['activeJvmArchive'] and session['runtimeImage']==old['runtimeImage'] and session['staticBindings']==4424,'VM/image/static registry changed')
    require(len(patch['sources'])==3 and len(patch['headers'])==2,'Wrong TLS patch coverage')
    replacements={old['executable']['path']:session['executable']['path']}
    def compiler(previous,current):
        a=next(x['command'] for x in old['commands'] if '-c' in x['command'] and x['command'][x['command'].index('-c')+1]==previous)
        b=next(x['command'] for x in session['commands'] if '-c' in x['command'] and x['command'][x['command'].index('-c')+1]==current)
        expected=[session['outputDirectory'] if part==old['outputDirectory'] else part for part in a];expected[expected.index('-c')+1]=current;expected[expected.index('-o')+1]=b[b.index('-o')+1];require(expected==b,'Changed TLS compiler policy');return a[a.index('-o')+1],b[b.index('-o')+1]
    for item in patch['sources']:
        verify(item['previous']);verify(item['current']);require(Path(item['previous']['path']).parent==Path(old['outputDirectory']),'Wrong TLS identity source ancestor')
        before=Path(item['previous']['path']).read_text();after=Path(item['current']['path']).read_text();name=Path(item['current']['path']).name
        if name=='main.c':after=after.replace('\nextern void ps4java_gpu_java_tls_json(FILE*);','').replace('ps4java_gpu_java_tls_json(out);','')
        elif name=='zero_bootstrap_gpu.cpp':
            after=after.removeprefix('extern "C" int ps4java_gpu_java_tls(struct JNIEnv_*,void (*)(const char*));\n').replace(':/app0/runtime/ps4-tls-loopback-probe.jar','').replace('    if(!r->code)r->code=ps4java_gpu_java_tls(env,stage);\n','')
            lines=after.splitlines(keepends=True);added=[line for line in lines if 'check_file("/app0/runtime/ps4-tls-loopback-probe.jar"' in line];require(len(added)==1 and str(ref['probeJar']['bytes']) in added[0] and ref['probeJar']['sha256'] in added[0],'Missing exact TLS JAR preflight');after=''.join(line for line in lines if line not in added)
        require(after==before.replace('1.52','1.53').replace('v152','v153').replace(old['buildId'],session['buildId']),'Unexpected main/bootstrap/fault change beyond TLS fixture')
        a,b=compiler(item['previous']['path'],item['current']['path']);replacements[a]=b
    a,b=compiler(old['bootstrapSource']['path'],session['tlsSessionSource']['path']);require(b==session['tlsSessionObject']['path'],'Wrong compiled TLS wrapper');verify(session['tlsSessionObject'])
    for item in patch['headers']:
        verify(item['previous']);verify(item['current']);require((item['previous']['bytes'],item['previous']['sha256'])==(item['current']['bytes'],item['current']['sha256']),'VM/core integrity header changed')
    before=read(old['actualAudioRuntimeBuild']);actual=read(session['actualAudioRuntimeBuild']);require(actual==dict(before,strictLink=session['executable']) and session['actualGlfwRuntimeBuild']==session['actualAudioRuntimeBuild'],'Underlying runtime changed')
    expected=[replacements.get(part,part) for part in next(x['command'] for x in old['commands'] if '-pie' in x['command'])];expected.insert(expected.index(old['activeJvmArchive']['path']),session['tlsSessionObject']['path']);require(expected==next(x['command'] for x in session['commands'] if '-pie' in x['command']),'Unexpected TLS link delta')
    require(session['sessionObjects']==[binding(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']]+[session['tlsSessionObject']],'Unexpected TLS session object delta')
    require(set(report['runtimePayloads'])==set(historical['runtimePayloads'])|set(session['tlsPayloads']) and len(report['runtimePayloads'])==report['runtimeLayout']['runtimeFileCount']==61,'Wrong dynamic runtime count/set')
    for name,row in historical['runtimePayloads'].items():require(report['runtimePayloads'][name]['originalCompiledBinding']==row['originalCompiledBinding'],'Changed old runtime bytes '+name)
    compiled=artifact('gpu-stb-session-link-reference-1.53.json');require(compiled['sourceExecutable']==session['executable'] and compiled['actualJniMappingsVerified']==4424 and compiled['actualJniPointerRelocationsVerified']==8848,'Missing actual linked JNI proof')
    final=artifact('tls-final-reference-v153.json');require(final['sourceExecutable']==session['executable'] and final['newUndefinedImports']==[] and final['vmAndImagePreserved'] and len(final['routes'])==9 and final['actualTlsBootstrapCallVerified'] and final['actualTlsResultSerializationCallVerified'] and not final['consoleTested'],'Missing actual TLS/retained call routing')
    for value in (compiled,final):
        for row in value['inputs']:verify(row)
    require(report['privateFixturePackage'] and not report['publicBinaryRedistributionReady'] and session['workerDeadlineSeconds']==120,'Lost private scope/deadline')
