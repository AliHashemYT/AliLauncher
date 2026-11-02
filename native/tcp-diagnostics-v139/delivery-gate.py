"""Bind1.39's exact TCP delta and retain the genuine accepted1.38 source proof."""
from pathlib import Path
import hashlib,importlib.util,json,re
ROOT=Path(__file__).resolve().parents[2]
FIELDS=('tcpRuntimeBuild','tcpProbeBuild','tcpSessionReference','tcpSessionSource','tcpSessionObject','tcpPayloads','tcpExpectedChecks','tcpPreviousSession','tcpPatch')

def validate(report,embedded,session,verify,require,payload_manifest):
    def binding(p):
        p=Path(p).resolve()
        with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
        return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
    def read(row):verify(row);return json.loads(Path(row['path']).read_text())
    for key in FIELDS:require(report[key]==embedded[key]==session[key],'TCP metadata differs: '+key)
    runtime=read(session['tcpRuntimeBuild']);old=read(session['tcpPreviousSession']);patch=read(session['tcpPatch'])
    native=read(runtime['nativeBuild']);reference=read(runtime['nativeReference']);prior=read(runtime['baselineRegistry'])
    selector_native=read(native['baselineSelector'])
    probe=read(session['tcpProbeBuild']);jni=read(session['tcpSessionReference'])
    require(runtime['baselineSession']==session['tcpPreviousSession'] and old['appVersion']=='1.38','Wrong actual TCP baseline')
    require(runtime['status']=='strict_linked_current_vm_with_seventeen_tcp_bindings' and runtime['staticBindings']==4415 and runtime['preservedBindings']==4398 and len(runtime['addedBindings'])==17,'Wrong TCP registry counts')
    require(not runtime['hotspotArchiveChanged'] and not runtime['javaImageChanged'] and not runtime['firmwareModulesChanged'],'TCP changed VM/image/firmware modules')
    require(native['status']=='compiled_pinned_tcp_closure_with_preserved_selector_units' and native['bindingCount']==37 and native['addedBindingCount']==17 and native['addedBindings']==runtime['addedBindings'] and native['sourceCommit']=='4393b4c31a406bdf46aea1c092c1828846a5b962','Wrong real TCP implementation')
    require(set(native['nativeBindings'])==set(selector_native['nativeBindings'])|set(native['addedBindings']) and not set(selector_native['nativeBindings'])&set(native['addedBindings']),'TCP omitted/redefined selector native inventory')
    require(native['reusedUnits']==[u for u in selector_native['units'] if Path(u['source']['path']).name in ('kqueue.c','selector_pipe.c')] and len(native['reusedUnits'])==2 and len(native['units'])==3,'Old queue/pipe objects changed')
    require(native['replacedArchive']==selector_native['archive']==runtime['replacedArchive'] and runtime['nativeArchives']==[native['archive']] and native['replacedNetUnit']==selector_native['units'][2],'Wrong exact selector archive replacement')
    require(reference['status']=='passed_actual_tcp_bodies_with_real_jni_source_addresses_and_injected_os' and reference['build']==runtime['nativeBuild'] and reference['checks']==280 and reference['actualDesktopJniExecuted'] and reference['osBoundaryInjected'] and not reference['hostNetworkingUsed'] and len(reference['productionJniBodies'])==26 and not reference['consoleTested'],'Missing actual-body TCP/error/ownership reference')
    require(probe['status']=='compiled_target_tcp_fixture_and_checked_host_loopback_logic' and probe['expectedChecks']==jni['expectedChecks']==session['tcpExpectedChecks']==32 and probe['hostFixtureLogicPassed'] and probe['hostLoopbackUsed'] and not probe['externalNetworkUsed'] and probe['hostWrongProviderRejected'] and not probe['targetProviderExecuted'],'Fixture provider/transport/scope differs')
    require(jni['status']=='passed_actual_tcp_jni_session_host_reference' and jni['probeBuild']==session['tcpProbeBuild'] and jni['source']==session['tcpSessionSource'] and len(jni['cases'])==4 and jni['localFramesClosed'] and jni['duplicateInvocationRejected'] and jni['exceptionMessagesExcluded'],'Missing JNI exception/cleanup tests')
    for data in (runtime,native,reference,probe,jni):
        for row in data['inputs']:verify(row)
    def rows(text):
        start=text.index('static const Ps4jvmBuiltinSymbol table[] = {');end=text.index('\n};',start)
        return {name:row for row,name in re.findall(r'^\s*(\{\"([^\"]+)",[^\n]+\},)\s*$',text[start:end],re.M)}
    for row in (runtime['tableSource'],runtime['tableObject'],prior['tableSource']):verify(row)
    before=rows(Path(prior['tableSource']['path']).read_text());after=rows(Path(runtime['tableSource']['path']).read_text())
    require(len(before)==4398 and len(after)==4415 and set(after)-set(before)==set(native['addedBindings']) and all(after[n]==v for n,v in before.items()),'Existing registry rows changed')
    allowed={'appVersion','probe','buildId','outputDirectory','identityHeader','executable','mainObject','bootstrapSource','sessionObjects','actualAudioRuntimeBuild','actualGlfwRuntimeBuild','staticBindings','classLoadLogPath','classLoadLogOption','commands','inputs','scope'}
    for key in old:
        if key not in allowed:require(session[key]==old[key],'TCP changed preserved session field: '+key)
    require(set(session)==set(old)|set(FIELDS),'Unexpected TCP metadata fields')
    require(session['staticBindings']==4415 and session['activeJvmArchive']==runtime['hotspotArchive'] and session['runtimeImage']==runtime['runtimeImage'],'Wrong preserved VM/image')
    jar=probe['probeJar'];verify(jar)
    require(session['tcpPayloads']=={'runtime/ps4-tcp-runtime-probe.jar':jar},'TCP payload differs')
    require(len(patch['sources'])==3,'Wrong source patch cardinality');replacements={}
    for p in patch['sources']:
        verify(p['previous']);verify(p['current'])
        beforetext=Path(p['previous']['path']).read_text();text=Path(p['current']['path']).read_text()
        if Path(p['current']['path']).name=='main.c':
            text=text.replace('\nextern void ps4java_gpu_java_tcp_json(FILE*);','').replace('ps4java_gpu_java_tcp_json(out);','')
        elif Path(p['current']['path']).name=='zero_bootstrap_gpu.cpp':
            text=text.removeprefix('extern "C" int ps4java_gpu_java_tcp(struct JNIEnv_*,void (*)(const char*));\n')
            text=text.replace(':/app0/runtime/ps4-tcp-runtime-probe.jar','')
            text=text.replace('    if(check_file("/app0/runtime/ps4-tcp-runtime-probe.jar",'+str(jar['bytes'])+',"'+jar['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n','')
            text=text.replace('    if(!r->code)r->code=ps4java_gpu_java_tcp(env,stage);\n','')
        require(text.replace('1.39','1.38').replace('v139','v138').replace(session['buildId'],old['buildId'])==beforetext,'Source changed beyond exact TCP delta: '+p['current']['path'])
        a=next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==p['previous']['path'])
        b=next(c['command'] for c in session['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==p['current']['path'])
        normalized=[old['outputDirectory'] if s==session['outputDirectory'] else s for s in b]
        normalized[normalized.index('-c')+1]=p['previous']['path'];normalized[normalized.index('-o')+1]=a[a.index('-o')+1]
        require(normalized==a,'Compilation flags changed')
        replacements[a[a.index('-o')+1]]=b[b.index('-o')+1]
    for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h'):
        a=Path(session['outputDirectory'])/name;b=Path(old['outputDirectory'])/name;verify(binding(a));verify(binding(b));require(a.read_bytes()==b.read_bytes(),'Old preflight header changed')
    actual=read(session['actualAudioRuntimeBuild']);previous=read(old['actualAudioRuntimeBuild'])
    changed=('status','staticBindings','baselineBindingsPreserved','tableSource','tableObject','strictLink')
    for key in previous:
        if key not in changed:require(actual[key]==previous[key],'Inherited runtime changed: '+key)
    require(set(actual)==set(previous)|{'tcpRuntimeBuild','addedTcpBindings'} and actual['tcpRuntimeBuild']==session['tcpRuntimeBuild'] and actual['addedTcpBindings']==native['addedBindings'],'Unexpected actual TCP runtime fields')
    require(actual['tableSource']==runtime['tableSource'] and actual['tableObject']==runtime['tableObject'] and actual['strictLink']==session['executable'] and actual['staticBindings']==4415 and actual['baselineBindingsPreserved']==4398,'Actual TCP runtime differs')
    verify(session['tcpSessionSource']);verify(session['tcpSessionObject'])
    sourcecommand=next(c['command'] for c in session['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==session['tcpSessionSource']['path'])
    require(sourcecommand[sourcecommand.index('-o')+1]==session['tcpSessionObject']['path'],'Wrong compiled JNI wrapper')
    replacements[previous['tableObject']['path']]=runtime['tableObject']['path'];replacements[old['executable']['path']]=session['executable']['path']
    replacements[runtime['replacedArchive']['path']]=native['archive']['path']
    expected=[replacements.get(a,a) for a in next(c['command'] for c in old['commands'] if '-pie' in c['command'])]
    expected.insert(expected.index(session['activeJvmArchive']['path']),session['tcpSessionObject']['path'])
    link=next(c['command'] for c in session['commands'] if '-pie' in c['command'])
    require(expected==link and link.count(native['archive']['path'])==1 and runtime['replacedArchive']['path'] not in link,'Link changed beyond exact TCP/archive replacement')
    require(not any('reference_fixture' in a or 'reference.exe' in a for a in link),'Host shim linked into console')
    require(session['sessionObjects']==[binding(replacements.get(r['path'],r['path'])) for r in old['sessionObjects']]+[session['tcpSessionObject']],'Session object set changed')
    # Recheck the real historical package/source gate. Never relabel an older
    # console result or fabricate a full successful target receipt.
    package=read(binding(ROOT/'artifacts/gpu-java-package-1.38.json'));meta=read(package['embeddedMetadata']);manifest=read(package['embeddedBuildManifest'])
    path=ROOT/'native/selector-diagnostics-v138/delivery-gate.py';verify(binding(path));spec=importlib.util.spec_from_file_location('preserved138_selector_gate',path);gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
    gate.validate(package,meta,old,verify,require,manifest)
    old_package_payloads=package['runtimePayloads']
    require(set(report['runtimePayloads'])==set(old_package_payloads)|set(session['tcpPayloads']),'Unexpected runtime payload additions/removals')
    expected_payloads={name:item['originalCompiledBinding'] for name,item in old_package_payloads.items()}
    expected_payloads.update(session['tcpPayloads'])
    for relative,row in expected_payloads.items():
        require(report['runtimePayloads'][relative]['originalCompiledBinding']==row and payload_manifest['payloadFilesBeforeManifest'][relative]['sha256']==row['sha256'],'Runtime payload changed: '+relative)
