"""Bind1.40's exact socket-option delta and retain the genuine accepted1.39 source proof."""
from pathlib import Path
import hashlib,importlib.util,json,re
ROOT=Path(__file__).resolve().parents[2]
FIELDS=('optionsRuntimeBuild','optionsProbeBuild','optionsSessionReference','optionsSessionSource','optionsSessionObject','optionsPayloads','optionsExpectedChecks','optionsPreviousSession','optionsPatch')

def validate(report,embedded,session,verify,require,payload_manifest):
    def binding(p):
        p=Path(p).resolve()
        with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
        return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
    def read(row):verify(row);return json.loads(Path(row['path']).read_text())
    for key in FIELDS:require(report[key]==embedded[key]==session[key],'socket-option metadata differs: '+key)
    runtime=read(session['optionsRuntimeBuild']);old=read(session['optionsPreviousSession']);patch=read(session['optionsPatch'])
    native=read(runtime['nativeBuild']);reference=read(runtime['nativeReference']);prior=read(runtime['baselineRegistry'])
    probe=read(session['optionsProbeBuild']);jni=read(session['optionsSessionReference'])
    require(runtime['baselineSession']==session['optionsPreviousSession'] and old['appVersion']=='1.39','Wrong actual socket-option baseline')
    require(runtime['status']=='strict_linked_current_vm_with_two_socket_option_bindings' and runtime['staticBindings']==4417 and runtime['preservedBindings']==4415 and len(runtime['addedBindings'])==2,'Wrong socket-option registry counts')
    require(not runtime['hotspotArchiveChanged'] and not runtime['javaImageChanged'] and not runtime['firmwareModulesChanged'],'socket-option changed VM/image/firmware modules')
    require(native['status']=='compiled_pinned_socket_option_jni_and_bsd_helpers' and native['bindingCount']==2 and native['nativeBindings']==runtime['addedBindings'] and native['sourceCommit']=='4393b4c31a406bdf46aea1c092c1828846a5b962','Wrong actual option bodies')
    require(not native['productionBodiesChanged'] and native['lingerBytes']==8 and native['lingerOffsets']==dict(l_onoff=0,l_linger=4) and native['socklenBytes']==4 and not native['sysctlHeaderAvailable'] and len(native['upstreamFunctions'])==4,'Wrong option ABI/source/fallback scope')
    require(runtime['nativeArchives']==[native['archive']],'Wrong added option archive')
    require(reference['status']=='passed_actual_socket_option_and_bsd_helper_bodies_with_real_jni' and reference['build']==runtime['nativeBuild'] and reference['checks']==255 and reference['actualDesktopJniExecuted'] and reference['osBoundaryInjected'] and not reference['hostNetworkingUsed'] and len(reference['productionBodies'])==4 and not reference['consoleTested'],'Missing actual-body socket-option/error/ownership reference')
    require(probe['status']=='compiled_target_options_fixture_and_checked_host_socket_logic' and probe['expectedChecks']==jni['expectedChecks']==session['optionsExpectedChecks']==41 and probe['hostFixtureLogicPassed'] and probe['hostSocketsUsed'] and not probe['hostLoopbackUsed'] and not probe['externalNetworkUsed'] and probe['hostWrongProviderRejected'] and not probe['targetProviderExecuted'],'Fixture provider/transport/scope differs')
    require(jni['status']=='passed_actual_options_jni_session_host_reference' and jni['probeBuild']==session['optionsProbeBuild'] and jni['source']==session['optionsSessionSource'] and len(jni['cases'])==4 and jni['localFramesClosed'] and jni['duplicateInvocationRejected'] and jni['exceptionMessagesExcluded'],'Missing JNI exception/cleanup tests')
    for data in (runtime,native,reference,probe,jni):
        for row in data['inputs']:verify(row)
    def rows(text):
        start=text.index('static const Ps4jvmBuiltinSymbol table[] = {');end=text.index('\n};',start)
        return {name:row for row,name in re.findall(r'^\s*(\{\"([^\"]+)",[^\n]+\},)\s*$',text[start:end],re.M)}
    for row in (runtime['tableSource'],runtime['tableObject'],prior['tableSource']):verify(row)
    before=rows(Path(prior['tableSource']['path']).read_text());after=rows(Path(runtime['tableSource']['path']).read_text())
    require(len(before)==4415 and len(after)==4417 and set(after)-set(before)==set(native['nativeBindings']) and all(after[n]==v for n,v in before.items()),'Existing registry rows changed')
    allowed={'appVersion','probe','buildId','outputDirectory','identityHeader','executable','mainObject','bootstrapSource','sessionObjects','actualAudioRuntimeBuild','actualGlfwRuntimeBuild','staticBindings','classLoadLogPath','classLoadLogOption','commands','inputs','scope'}
    for key in old:
        if key not in allowed:require(session[key]==old[key],'socket-option changed preserved session field: '+key)
    require(set(session)==set(old)|set(FIELDS),'Unexpected socket-option metadata fields')
    require(session['staticBindings']==4417 and session['activeJvmArchive']==runtime['hotspotArchive'] and session['runtimeImage']==runtime['runtimeImage'],'Wrong preserved VM/image')
    jar=probe['probeJar'];verify(jar)
    require(session['optionsPayloads']=={'runtime/ps4-options-runtime-probe.jar':jar},'socket-option payload differs')
    require(len(patch['sources'])==3,'Wrong source patch cardinality');replacements={}
    for p in patch['sources']:
        verify(p['previous']);verify(p['current'])
        beforetext=Path(p['previous']['path']).read_text();text=Path(p['current']['path']).read_text()
        if Path(p['current']['path']).name=='main.c':
            text=text.replace('\nextern void ps4java_gpu_java_options_json(FILE*);','').replace('ps4java_gpu_java_options_json(out);','')
        elif Path(p['current']['path']).name=='zero_bootstrap_gpu.cpp':
            text=text.removeprefix('extern "C" int ps4java_gpu_java_options(struct JNIEnv_*,void (*)(const char*));\n')
            text=text.replace(':/app0/runtime/ps4-options-runtime-probe.jar','')
            text=text.replace('    if(check_file("/app0/runtime/ps4-options-runtime-probe.jar",'+str(jar['bytes'])+',"'+jar['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n','')
            text=text.replace('    if(!r->code)r->code=ps4java_gpu_java_options(env,stage);\n','')
        require(text.replace('1.40','1.39').replace('v140','v139').replace(session['buildId'],old['buildId'])==beforetext,'Source changed beyond exact socket-option delta: '+p['current']['path'])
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
    require(set(actual)==set(previous)|{'optionsRuntimeBuild','addedOptionsBindings'} and actual['optionsRuntimeBuild']==session['optionsRuntimeBuild'] and actual['addedOptionsBindings']==native['nativeBindings'],'Unexpected actual socket-option runtime fields')
    require(actual['tableSource']==runtime['tableSource'] and actual['tableObject']==runtime['tableObject'] and actual['strictLink']==session['executable'] and actual['staticBindings']==4417 and actual['baselineBindingsPreserved']==4415,'Actual socket-option runtime differs')
    verify(session['optionsSessionSource']);verify(session['optionsSessionObject'])
    sourcecommand=next(c['command'] for c in session['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==session['optionsSessionSource']['path'])
    require(sourcecommand[sourcecommand.index('-o')+1]==session['optionsSessionObject']['path'],'Wrong compiled JNI wrapper')
    replacements[previous['tableObject']['path']]=runtime['tableObject']['path'];replacements[old['executable']['path']]=session['executable']['path']
    expected=[replacements.get(a,a) for a in next(c['command'] for c in old['commands'] if '-pie' in c['command'])]
    index=expected.index(session['activeJvmArchive']['path']);expected[index:index]=[session['optionsSessionObject']['path'],native['archive']['path']]
    link=next(c['command'] for c in session['commands'] if '-pie' in c['command'])
    require(expected==link and link.count(native['archive']['path'])==1 and link.count(prior['nativeArchives'][0]['path'])==1,'Link changed beyond exact socket-option/archive replacement')
    require(not any('reference_fixture' in a or 'reference.exe' in a for a in link),'Host shim linked into console')
    require(session['sessionObjects']==[binding(replacements.get(r['path'],r['path'])) for r in old['sessionObjects']]+[session['optionsSessionObject']],'Session object set changed')
    # Recheck the real historical package/source gate. Never relabel an older
    # console result or fabricate a full successful target receipt.
    package=read(binding(ROOT/'artifacts/gpu-java-package-1.39.json'));meta=read(package['embeddedMetadata']);manifest=read(package['embeddedBuildManifest'])
    path=ROOT/'native/tcp-diagnostics-v139/delivery-gate.py';verify(binding(path));spec=importlib.util.spec_from_file_location('preserved138_selector_gate',path);gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
    gate.validate(package,meta,old,verify,require,manifest)
    old_package_payloads=package['runtimePayloads']
    require(set(report['runtimePayloads'])==set(old_package_payloads)|set(session['optionsPayloads']),'Unexpected runtime payload additions/removals')
    expected_payloads={name:item['originalCompiledBinding'] for name,item in old_package_payloads.items()}
    expected_payloads.update(session['optionsPayloads'])
    for relative,row in expected_payloads.items():
        require(report['runtimePayloads'][relative]['originalCompiledBinding']==row and payload_manifest['payloadFilesBeforeManifest'][relative]['sha256']==row['sha256'],'Runtime payload changed: '+relative)
