"""Validate the actual accepted predecessor, then the exact client-entry delta."""
from pathlib import Path
import importlib.util,json,re
ROOT=Path(__file__).resolve().parents[3]
FIELDS=('entryProbeReference','entrySessionReference','entrySessionSource','entrySessionObject','entryPayloads','entryClient','entryClientTarget','entryExpectedChecks','entryHeapMiB','entryPreviousSession','entryPatch')

def validate(report,rows,binding,require):
    def verify(row):
        path=Path(row['path']).resolve()
        if path in rows:require(rows[path]==row,'Conflicting entry input '+str(path))
        else:require(binding(path)==row,'Changed entry input '+str(path));rows[path]=row
    def read(row):verify(row);return json.loads(Path(row['path']).read_text())
    def artifact(name):return read(binding(ROOT/'artifacts'/name))
    verify(binding(__file__))
    accepted=artifact('gpu-window-console-1.44-success.json')
    require(accepted['status']=='passed_native_zipfs_provider_and_preserved_combined_session' and accepted['selectedCombinedAssertions']==304 and accepted['cleanExitUserConfirmed'] and accepted['zipfsProviderVerifiedOnPs4'],'Missing accepted predecessor')
    historical=read(accepted['packageBuild'])
    old=read(historical['sessionReport']);session=read(report['sessionReport']);embedded=read(report['embeddedMetadata'])
    require(session['entryPreviousSession']==historical['sessionReport'] and old['appVersion']=='1.44' and session['appVersion']=='1.45','Wrong entry predecessor')
    path=ROOT/'native/gpu/window-delivery-v144/stb_gates_realpath_v2.py';verify(binding(path))
    spec=importlib.util.spec_from_file_location('actual_144_entry_predecessor',path);gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
    gate.validate(historical,rows,binding,require)
    for key in FIELDS:require(report[key]==session[key]==embedded[key],'Entry metadata mismatch '+key)
    ref=read(session['entryProbeReference']);jni=read(session['entrySessionReference']);patch=read(session['entryPatch'])
    require(ref['status']=='target_compiled_fixture_and_host_official_entry_rejection_verified' and ref['expectedChecks']==8 and ref['requiredOptionsReferenceChecks']==6 and ref['malformedInputCases']==3 and not ref['consoleTested'] and not ref['clientPackaged'] and not ref['credentialsUsed'],'Wrong host entry fixture')
    require(jni['status']=='passed_actual_minecraft_entry_jni_session_host_reference' and len(jni['cases'])==4 and jni['expectedChecks']==8 and jni['localFramesClosed'] and jni['duplicateInvocationRejected'] and jni['exceptionMessagesExcluded'] and not jni['consoleTested'],'Wrong production JNI reference')
    require(session['entryClient']==ref['officialClient'] and session['entryClientTarget']=='/data/ps4java/runtime-validation/minecraft-1.20.1-client.jar' and session['entryExpectedChecks']==8 and session['entryHeapMiB']==128,'Client/heap/fixture identity differs')
    require(session['entrySessionSource']==jni['source'] and session['entryPayloads']=={'runtime/ps4-minecraft-entry-probe.jar':ref['fixtureJar']},'Wrong entry payload')
    for data in (ref,jni):
        for row in data['inputs']:verify(row)
    for row in (ref['fixtureJar'],ref['officialClient'],session['entrySessionObject']):verify(row)
    changed={'appVersion','probe','buildId','outputDirectory','identityHeader','executable','mainObject','bootstrapSource','sessionObjects','actualAudioRuntimeBuild','actualGlfwRuntimeBuild','classLoadLogPath','classLoadLogOption','commands','inputs','scope'}
    require(set(session)==set(old)|set(FIELDS),'Unexpected session fields')
    for key in old:
        if key not in changed:require(session[key]==old[key],'Changed predecessor field '+key)
    # Reconstruct the only permitted workload changes from the real prior files.
    require(len(patch['sources'])==3,'Wrong entry source patch set');replacements={}
    for item in patch['sources']:
        verify(item['previous']);verify(item['current'])
        require(Path(item['previous']['path']).parent==Path(old['outputDirectory']),'Wrong source predecessor')
        text=Path(item['previous']['path']).read_text().replace('1.44','1.45').replace('v144','v145').replace(old['buildId'],session['buildId'])
        name=Path(item['current']['path']).name
        if name=='main.c':
            text=text.replace('extern void ps4java_gpu_java_zipfs_json(FILE*);','extern void ps4java_gpu_java_zipfs_json(FILE*);\nextern void ps4java_gpu_java_minecraft_entry_json(FILE*);')
            text=text.replace('ps4java_gpu_java_zipfs_json(out);','ps4java_gpu_java_zipfs_json(out);ps4java_gpu_java_minecraft_entry_json(out);')
        elif name=='zero_bootstrap_gpu.cpp':
            text='extern "C" int ps4java_gpu_java_minecraft_entry(struct JNIEnv_*,void (*)(const char*),const char*);\n'+text
            text=text.replace(':/app0/runtime/ps4-zipfs-runtime-probe.jar"',':/app0/runtime/ps4-zipfs-runtime-probe.jar:/app0/runtime/ps4-minecraft-entry-probe.jar"').replace('"-Xmx32m"','"-Xmx128m"')
            fixture=ref['fixtureJar'];client=ref['officialClient']
            extra='    if(check_file("/app0/runtime/ps4-minecraft-entry-probe.jar",'+str(fixture['bytes'])+',"'+fixture['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n'
            extra+='    if(check_file("'+session['entryClientTarget']+'",'+str(client['bytes'])+',"'+client['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n'
            anchor='    if(ps4java_gpu_input_configure_orbis())return r->code=EIO;';text=text.replace(anchor,extra+anchor)
            anchor='    r->destroy_attempted=1;mark("Zero DestroyJavaVM begin");';text=text.replace(anchor,'    if(!r->code)r->code=ps4java_gpu_java_minecraft_entry(env,stage,"'+session['entryClientTarget']+'");\n'+anchor)
        require(text==Path(item['current']['path']).read_text(),'Unexpected entry workload edit '+name)
        a=next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==item['previous']['path'])
        b=next(c['command'] for c in session['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==item['current']['path'])
        normalized=[old['outputDirectory'] if x==session['outputDirectory'] else x for x in b];normalized[normalized.index('-c')+1]=a[a.index('-c')+1];normalized[normalized.index('-o')+1]=a[a.index('-o')+1]
        require(a==normalized,'Changed compiler flags');replacements[a[a.index('-o')+1]]=b[b.index('-o')+1]
    for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h'):
        before=Path(old['outputDirectory'])/name;after=Path(session['outputDirectory'])/name;verify(binding(before));verify(binding(after));require(before.read_bytes()==after.read_bytes(),'Changed VM/fixture identity header')
    actual=read(session['actualAudioRuntimeBuild']);previous=read(old['actualAudioRuntimeBuild'])
    require(actual==dict(previous,strictLink=session['executable']) and session['actualAudioRuntimeBuild']==session['actualGlfwRuntimeBuild'],'Changed underlying runtime')
    replacements[old['executable']['path']]=session['executable']['path'];expected=[replacements.get(x,x) for x in next(c['command'] for c in old['commands'] if '-pie' in c['command'])]
    expected.insert(expected.index(old['activeJvmArchive']['path']),session['entrySessionObject']['path'])
    require(next(c['command'] for c in session['commands'] if '-pie' in c['command'])==expected,'Unexpected strict link changes')
    require(session['sessionObjects']==[binding(replacements.get(r['path'],r['path'])) for r in old['sessionObjects']]+[session['entrySessionObject']],'Wrong object preservation')
    compiled=artifact('gpu-stb-session-link-reference-1.45.json')
    require(compiled['sourceExecutable']==session['executable'] and compiled['actualJniMappingsVerified']==4424 and compiled['actualJniPointerRelocationsVerified']==8848,'Missing actual compiled registry/CFG check')
    for row in compiled['inputs']:verify(row)
    require(set(report['runtimePayloads'])==set(historical['runtimePayloads'])|set(session['entryPayloads']),'Unexpected runtime payload delta')
    layout=dict(historical['runtimeLayout'],runtimeFileCount=58)
    require(report['runtimeLayout']==layout,'Unexpected runtime layout')
    for name,item in historical['runtimePayloads'].items():require(report['runtimePayloads'][name]['originalCompiledBinding']==item['originalCompiledBinding'],'Changed old fixture '+name)
    require(all(item['originalCompiledBinding']!=ref['officialClient'] for item in report['runtimePayloads'].values()),'Client incorrectly bundled')
    require(report['privateFixturePackage'] and not report['publicBinaryRedistributionReady'],'Lost license limitation')
    external=artifact('minecraft-entry-client-delivery-v1.json')
    require(external['status']=='private_official_client_staged_and_full_readback_verified' and external['transferVerified'] and external['sourceClient']==session['entryClient'] and external['remote']==session['entryClientTarget'] and not external['clientInsideDiagnosticPackage'] and not external['consoleExecuted'],'Missing verified separate client')
    verify(external['readback'])
    for row in external['inputs']:verify(row)
    require(external['readback']['sha256']==session['entryClient']['sha256'] and external['readback']['bytes']==session['entryClient']['bytes'],'Separate client readback differs')
