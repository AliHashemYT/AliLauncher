"""Bind1.38's exact selector delta, retaining the actual historical1.37 proof."""
from pathlib import Path
import importlib.util,json,re
ROOT=Path(__file__).resolve().parents[2]
FIELDS=('selectorRuntimeBuild','selectorProbeBuild','selectorWakeupReference','selectorSessionReference','selectorSessionSource','selectorSessionObject','selectorPayloads','selectorExpectedChecks','selectorPreviousSession','selectorPatch')
def validate(report,embedded,session,verify,require,payload_manifest):
    def binding(p):
        import hashlib
        p=Path(p).resolve()
        with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
        return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
    def read(row):verify(row);return json.loads(Path(row['path']).read_text())
    for key in FIELDS:require(report[key]==embedded[key]==session[key],'Selector metadata differs: '+key)
    runtime=read(session['selectorRuntimeBuild']);old=read(session['selectorPreviousSession']);patch=read(session['selectorPatch'])
    native=read(runtime['nativeBuild']);reference=read(runtime['nativeReference']);prior=read(runtime['baselineRegistry'])
    probe=read(session['selectorProbeBuild']);jni=read(session['selectorSessionReference']);wake=read(session['selectorWakeupReference'])
    require(runtime['baselineSession']==session['selectorPreviousSession'] and old['appVersion']=='1.37','Wrong actual selector baseline')
    require(runtime['status']=='strict_linked_current_vm_with_twenty_selector_bindings' and runtime['staticBindings']==4398 and runtime['preservedBindings']==4378 and len(runtime['addedBindings'])==20,'Wrong selector registry counts')
    require(not runtime['hotspotArchiveChanged'] and not runtime['javaImageChanged'] and not runtime['firmwareModulesChanged'],'Selector changed VM/image/firmware modules')
    require(native['bindingCount']==20 and native['nativeBindings']==runtime['addedBindings'] and native['sourceCommit']=='4393b4c31a406bdf46aea1c092c1828846a5b962','Wrong real selector implementation')
    require(native['eventBytes']==32 and native['eventOffsets']==dict(ident=0,filter=8,flags=10,fflags=12,data=16,udata=24) and native['rawQueueImports']==['kqueue','kevent'],'Wrong public raw queue ABI')
    require(reference['status']=='passed_actual_selector_pipe_net_init_bodies_with_desktop_jni' and reference['build']==runtime['nativeBuild'] and reference['checks']==273 and reference['actualDesktopJniExecuted'] and reference['osBoundaryInjected'] and not reference['windowsSelectorSubstituted'] and len(reference['productionFunctionBodies'])==20 and not reference['consoleTested'],'Missing actual-body selector/error reference')
    require(probe['expectedChecks']==jni['expectedChecks']==session['selectorExpectedChecks']==40 and probe['wakeupDeadlineShorterThanPollTimeout'] and probe['hostWrongProviderRejected'] and not probe['targetProviderExecuted'],'Fixture provider/deadline scope differs')
    require(jni['status']=='passed_actual_selector_jni_session_host_reference' and jni['probeBuild']==session['selectorProbeBuild'] and jni['source']==session['selectorSessionSource'] and len(jni['cases'])==4 and jni['localFramesClosed'] and jni['duplicateInvocationRejected'] and jni['exceptionMessagesExcluded'],'Missing JNI exception/cleanup tests')
    require(wake['status']=='rejected_lost_wakeups_before_select_and_in_worker' and wake['probeBuild']==session['selectorProbeBuild'] and len(wake['cases'])==2 and all(c['rejected'] for c in wake['cases']) and wake['productionSourceUnchanged'],'Missing actual lost-wakeup rejections')
    for data in (runtime,native,reference,probe,jni,wake):
        for row in data['inputs']:verify(row)
    def rows(text):
        start=text.index('static const Ps4jvmBuiltinSymbol table[] = {');end=text.index('\n};',start)
        return {name:row for row,name in re.findall(r'^\s*(\{\"([^\"]+)",[^\n]+\},)\s*$',text[start:end],re.M)}
    for row in (runtime['tableSource'],runtime['tableObject'],prior['tableSource']):verify(row)
    before=rows(Path(prior['tableSource']['path']).read_text());after=rows(Path(runtime['tableSource']['path']).read_text())
    require(len(before)==4378 and len(after)==4398 and set(after)-set(before)==set(native['nativeBindings']) and all(after[n]==v for n,v in before.items()),'Existing registry changed')
    allowed={'appVersion','probe','buildId','outputDirectory','identityHeader','executable','mainObject','bootstrapSource','sessionObjects','actualAudioRuntimeBuild','actualGlfwRuntimeBuild','staticBindings','classLoadLogPath','classLoadLogOption','commands','inputs','scope'}
    for key in old:
        if key not in allowed:require(session[key]==old[key],'Selector changed preserved session field: '+key)
    require(set(session)==set(old)|set(FIELDS),'Unexpected selector metadata fields')
    require(session['staticBindings']==4398 and session['activeJvmArchive']==runtime['hotspotArchive'] and session['runtimeImage']==runtime['runtimeImage'],'Wrong preserved VM/image')
    jar=probe['probeJar'];verify(jar)
    require(session['selectorPayloads']=={'runtime/ps4-selector-runtime-probe.jar':jar},'Selector payload differs')
    require(len(patch['sources'])==3,'Wrong source patch cardinality');replacements={}
    for p in patch['sources']:
        verify(p['previous']);verify(p['current'])
        beforetext=Path(p['previous']['path']).read_text();text=Path(p['current']['path']).read_text()
        if Path(p['current']['path']).name=='main.c':
            text=text.replace('\nextern void ps4java_gpu_java_selector_json(FILE*);','').replace('ps4java_gpu_java_selector_json(out);','')
        elif Path(p['current']['path']).name=='zero_bootstrap_gpu.cpp':
            text=text.removeprefix('extern "C" int ps4java_gpu_java_selector(struct JNIEnv_*,void (*)(const char*));\n')
            text=text.replace(':/app0/runtime/ps4-selector-runtime-probe.jar','')
            text=text.replace('    if(check_file("/app0/runtime/ps4-selector-runtime-probe.jar",'+str(jar['bytes'])+',"'+jar['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n','')
            text=text.replace('    if(!r->code)r->code=ps4java_gpu_java_selector(env,stage);\n','')
        require(text.replace('1.38','1.37').replace('v138','v137').replace(session['buildId'],old['buildId'])==beforetext,'Source changed beyond exact selector delta: '+p['current']['path'])
        a=next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==p['previous']['path'])
        b=next(c['command'] for c in session['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==p['current']['path'])
        normalized=[old['outputDirectory'] if s==session['outputDirectory'] else s for s in b]
        normalized[normalized.index('-c')+1]=p['previous']['path'];normalized[normalized.index('-o')+1]=a[a.index('-o')+1]
        require(normalized==a,'Compilation flags changed')
        replacements[a[a.index('-o')+1]]=b[b.index('-o')+1]
    for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h'):
        a=Path(session['outputDirectory'])/name;b=Path(old['outputDirectory'])/name;verify(binding(a));verify(binding(b));require(a.read_bytes()==b.read_bytes(),'Old preflight header changed')
    actual=read(session['actualAudioRuntimeBuild']);previous=read(old['actualAudioRuntimeBuild'])
    for key in previous:
        if key not in ('status','staticBindings','baselineBindingsPreserved','tableSource','tableObject','strictLink'):require(actual[key]==previous[key],'Inherited runtime changed: '+key)
    require(actual['tableSource']==runtime['tableSource'] and actual['tableObject']==runtime['tableObject'] and actual['strictLink']==session['executable'] and actual['addedSelectorBindings']==native['nativeBindings'],'Actual selector runtime differs')
    verify(session['selectorSessionSource']);verify(session['selectorSessionObject'])
    sourcecommand=next(c['command'] for c in session['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==session['selectorSessionSource']['path'])
    require(sourcecommand[sourcecommand.index('-o')+1]==session['selectorSessionObject']['path'],'Wrong compiled JNI wrapper')
    replacements[previous['tableObject']['path']]=runtime['tableObject']['path'];replacements[old['executable']['path']]=session['executable']['path']
    expected=[replacements.get(a,a) for a in next(c['command'] for c in old['commands'] if '-pie' in c['command'])]
    index=expected.index(session['activeJvmArchive']['path']);expected[index:index]=[session['selectorSessionObject']['path'],native['archive']['path']]
    link=next(c['command'] for c in session['commands'] if '-pie' in c['command'])
    require(expected==link,'Link changed beyond exact selector addition')
    require(not any('reference_fixture' in a or 'reference.exe' in a for a in link),'Host shim linked into console')
    require(session['sessionObjects']==[binding(replacements.get(r['path'],r['path'])) for r in old['sessionObjects']]+[session['selectorSessionObject']],'Session object set changed')
    # Verify the immutable historical address/XML proof using its real package,
    # never relabeling that historical console result as1.38 evidence.
    package=read(binding(ROOT/'artifacts/gpu-java-package-1.37.json'));meta=read(package['embeddedMetadata']);manifest=read(package['embeddedBuildManifest'])
    path=ROOT/'native/inet-diagnostics-v137/delivery-gate.py';verify(binding(path));spec=importlib.util.spec_from_file_location('preserved137_address_gate',path);gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
    gate.validate(package,meta,old,verify,require,manifest)
    for relative,row in {**old['xmlPayloads'],**old['nioPayloads'],**session['selectorPayloads']}.items():
        require(report['runtimePayloads'][relative]['originalCompiledBinding']==row and payload_manifest['payloadFilesBeforeManifest'][relative]['sha256']==row['sha256'],'Runtime payload changed: '+relative)

