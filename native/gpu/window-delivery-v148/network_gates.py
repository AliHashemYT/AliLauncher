"""Verify accepted1.47 and the exact independent network-prerequisite delta."""
from pathlib import Path
import importlib.util,json
ROOT=Path(__file__).resolve().parents[3]
FIELDS=('networkPrerequisiteReference','networkPrerequisiteSource','networkPrerequisiteObject','networkPrerequisitePayloads','networkPrerequisitePreviousSession','networkPrerequisitePatch','networkDnsExpectedChecks','networkNativePrngExpectedChecks')
def validate(report,rows,binding,require):
    def verify(row):
        p=Path(row['path']).resolve()
        if p in rows:require(rows[p]==row,'Conflicting network prerequisite input '+str(p))
        else:require(binding(p)==row,'Changed network prerequisite input '+str(p));rows[p]=row
    def read(row):verify(row);return json.loads(Path(row['path']).read_text())
    def artifact(n):return read(binding(ROOT/'artifacts'/n))
    verify(binding(__file__));accepted=artifact('gpu-window-console-1.47-success.json');historical=read(accepted['packageBuild']);old=read(historical['sessionReport']);session=read(report['sessionReport']);embedded=read(report['embeddedMetadata'])
    require(accepted['status']=='passed_native_official_client_entry_argument_rejection_and_preserved_session' and accepted['selectedCombinedAssertions']==312 and accepted['cleanExitUserConfirmed'] and accepted['officialClientEntryValidationVerifiedOnPs4'] and accepted['nativeHeap128StartupVerifiedOnPs4'] and accepted['nativeBuild']==historical['sessionReport'],'Missing accepted actual1.47 baseline')
    verify(accepted['consoleReceipt'])
    p=ROOT/'native/gpu/window-delivery-v147/entry_hash_gates.py';verify(binding(p));spec=importlib.util.spec_from_file_location('actual147_history_before_network_prerequisites',p);gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate);gate.validate(historical,rows,binding,require)
    for key in FIELDS:require(report[key]==session[key]==embedded[key],'Network prerequisite metadata mismatch '+key)
    require(session['networkPrerequisitePreviousSession']==historical['sessionReport'] and session['appVersion']=='1.48','Wrong accepted predecessor')
    ref=read(session['networkPrerequisiteReference']);patch=read(session['networkPrerequisitePatch'])
    require(ref['status']=='compiled_target_network_prerequisites_and_checked_host_jni' and ref['caseCount']==len(ref['cases'])==14 and ref['expectedDnsChecks']==session['networkDnsExpectedChecks']==8 and ref['expectedNativePrngChecks']==session['networkNativePrngExpectedChecks']==12 and ref['nativeRandomBytes']==64 and ref['nativeRandomPath']=='/dev/urandom' and ref['javaRandomAlgorithm']=='NativePRNGNonBlocking' and ref['javaRandomProvider']=='SUN' and not ref['fallbackRandomAllowed'] and not ref['consoleTested'] and not ref['cryptographicEntropyStrengthEstablished'] and not ref['credentialsUsed'],'Wrong host prerequisite scope')
    require(session['networkPrerequisiteSource']==ref['sessionSource'] and session['networkPrerequisitePayloads']=={'runtime/ps4-network-prerequisites.jar':ref['probeJar']},'Wrong native/Java prerequisite payload')
    for row in ref['inputs']:verify(row)
    verify(ref['probeJar']);verify(session['networkPrerequisiteObject'])
    grammar=artifact('network-prerequisites-receipt-reference-v148.json');require(grammar['status']=='passed_network_prerequisite_component_receipt_failures' and grammar['checks']==181 and grammar['validator']==binding(Path(__file__).parent/'record.py') and not grammar['completeHardwareReceiptConstructed'] and not grammar['consoleTested'],'New prerequisite receiver tests missing')
    entropy_logic=artifact('network-prerequisites-entropy-logic-reference-v1.json');require(entropy_logic['status']=='passed_actual_entropy_fixture_with_supplied_host_spi' and entropy_logic['checks']==5 and entropy_logic['productionJavaMethodUnchanged'] and entropy_logic['sampleArraysClearedOnSuccessAndFailure'] and entropy_logic['deterministicProviderInjected'] and not entropy_logic['providerIncludedInTargetJar'] and not entropy_logic['secureEntropyEstablished'] and not entropy_logic['consoleTested'],'Actual entropy-method validation/cleanup reference missing')
    for data in (grammar,entropy_logic):
        for row in data['inputs']:verify(row)
    changed={'appVersion','probe','buildId','outputDirectory','identityHeader','executable','mainObject','bootstrapSource','sessionObjects','actualAudioRuntimeBuild','actualGlfwRuntimeBuild','classLoadLogPath','classLoadLogOption','commands','inputs','scope'}
    require(set(session)==set(old)|set(FIELDS),'Unexpected network session fields')
    for key in old:
        if key not in changed:require(session[key]==old[key],'Changed accepted component '+key)
    require(len(patch['sources'])==3,'Wrong identity/bootstrap patch count');replacements={}
    for item in patch['sources']:
        verify(item['previous']);verify(item['current']);require(Path(item['previous']['path']).parent==Path(old['outputDirectory']),'Wrong source ancestor')
        text=Path(item['previous']['path']).read_text().replace('1.47','1.48').replace('v147','v148').replace(old['buildId'],session['buildId']);name=Path(item['current']['path']).name
        if name=='main.c':
            a='extern void ps4java_gpu_java_minecraft_entry_json(FILE*);';require(text.count(a)==1,'Main extern anchor');text=text.replace(a,a+'\nextern void ps4java_gpu_java_network_prerequisites_json(FILE*);')
            a='ps4java_gpu_java_minecraft_entry_json(out);';require(text.count(a)==1,'Main result anchor');text=text.replace(a,a+'ps4java_gpu_java_network_prerequisites_json(out);')
        elif name=='zero_bootstrap_gpu.cpp':
            text='extern "C" int ps4java_gpu_java_network_prerequisites(struct JNIEnv_*,void (*)(const char*));\n'+text
            a=':/app0/runtime/ps4-minecraft-entry-probe.jar"';require(text.count(a)==1,'Classpath anchor');text=text.replace(a,':/app0/runtime/ps4-minecraft-entry-probe.jar:/app0/runtime/ps4-network-prerequisites.jar"')
            a='    if(ps4java_gpu_input_configure_orbis())return r->code=EIO;';require(text.count(a)==1,'Preflight anchor');f=ref['probeJar'];text=text.replace(a,'    if(check_file("/app0/runtime/ps4-network-prerequisites.jar",'+str(f['bytes'])+',"'+f['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n'+a)
            a='    r->destroy_attempted=1;mark("Zero DestroyJavaVM begin");';require(text.count(a)==1,'Destroy anchor');text=text.replace(a,'    if(!r->code)r->code=ps4java_gpu_java_network_prerequisites(env,stage);\n'+a)
        require(text==Path(item['current']['path']).read_text(),'Unexpected prerequisite integration edit')
        a=next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==item['previous']['path']);b=next(c['command'] for c in session['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==item['current']['path']);normalized=[old['outputDirectory'] if x==session['outputDirectory'] else x for x in b];normalized[normalized.index('-c')+1]=a[a.index('-c')+1];normalized[normalized.index('-o')+1]=a[a.index('-o')+1];require(a==normalized,'Compiler policy changed');replacements[a[a.index('-o')+1]]=b[b.index('-o')+1]
    c=next(c['command'] for c in session['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==ref['sessionSource']['path']);require(c[c.index('-o')+1]==session['networkPrerequisiteObject']['path'],'Wrong prerequisite object')
    a=next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==old['bootstrapSource']['path']);normalized=[old['outputDirectory'] if x==session['outputDirectory'] else x for x in c];normalized[normalized.index('-c')+1]=a[a.index('-c')+1];normalized[normalized.index('-o')+1]=a[a.index('-o')+1];require(a==normalized,'New native compile flags differ')
    actual=read(session['actualAudioRuntimeBuild']);before=read(old['actualAudioRuntimeBuild']);require(actual==dict(before,strictLink=session['executable']) and session['actualAudioRuntimeBuild']==session['actualGlfwRuntimeBuild'],'Changed underlying runtime')
    replacements[old['executable']['path']]=session['executable']['path'];expected=[replacements.get(x,x) for x in next(c['command'] for c in old['commands'] if '-pie' in c['command'])];expected.insert(expected.index(old['activeJvmArchive']['path']),session['networkPrerequisiteObject']['path']);require(next(c['command'] for c in session['commands'] if '-pie' in c['command'])==expected,'Unexpected link edit')
    require(session['sessionObjects']==[binding(replacements.get(r['path'],r['path'])) for r in old['sessionObjects']]+[session['networkPrerequisiteObject']],'Object preservation differs')
    compiled=artifact('gpu-stb-session-link-reference-1.48.json');require(compiled['sourceExecutable']==session['executable'] and compiled['actualJniMappingsVerified']==4424 and compiled['actualJniPointerRelocationsVerified']==8848,'Missing final registry/CFG inspection')
    for row in compiled['inputs']:verify(row)
    require(report['runtimeLayout']==dict(historical['runtimeLayout'],runtimeFileCount=59) and set(report['runtimePayloads'])==set(historical['runtimePayloads'])|{'runtime/ps4-network-prerequisites.jar'},'Unexpected runtime layout')
    for name,row in historical['runtimePayloads'].items():require(report['runtimePayloads'][name]['originalCompiledBinding']==row['originalCompiledBinding'],'Changed old Java fixture '+name)
    require(report['runtimePayloads']['runtime/ps4-network-prerequisites.jar']['originalCompiledBinding']==ref['probeJar'] and session['workerDeadlineSeconds']==120 and report['privateFixturePackage'] and not report['publicBinaryRedistributionReady'],'Lost fixture/deadline/license scope')
