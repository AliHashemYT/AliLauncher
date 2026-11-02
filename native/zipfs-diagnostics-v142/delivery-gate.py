"""Bind the zipfs-only image, VM and session delta to actual1.41 inputs."""
from pathlib import Path
import hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2]
FIELDS=('zipfsImageBuild','zipfsVmBuild','zipfsSessionReference','zipfsSessionSource','zipfsSessionObject','zipfsPayloads','zipfsExpectedChecks','zipfsPreviousSession','zipfsPatch')

def validate(report,embedded,session,verify,require,payload_manifest):
    def binding(p):
        p=Path(p).resolve()
        with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
        return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
    def read(row):verify(row);return json.loads(Path(row['path']).read_text())
    for key in FIELDS:require(report[key]==embedded[key]==session[key],'Audio-format metadata differs: '+key)
    old=read(session['zipfsPreviousSession']);image=read(session['zipfsImageBuild']);vm=read(session['zipfsVmBuild']);jni=read(session['zipfsSessionReference']);patch=read(session['zipfsPatch'])
    require(old['appVersion']=='1.41' and session['staticBindings']==old['staticBindings']==4417,'Wrong zipfs session baseline')
    prior_image=read(image['previousBuild']);subset=read(image['sourceModuleBuild']);prior_vm=read(vm['previousFeatureBuild'])
    require(image['status']=='built_zipfs_image_with_platform_loader_and_exact_resource_audit' and image['previousRuntimeImage']==old['runtimeImage']==prior_image['runtimeImage'] and image['probeChecks']==32 and image['independentlyLinkedImagesIdentical'] and image['negativeCases']==3 and not image['hostClassesCopied'] and image['newNativeBindings']==0,'Wrong ZIP image scope/baseline')
    require(image['imageAudit']==dict(status='passed',preservedResources=9357,changedLoaderClasses=1,jlinkMetadataClasses=2,addedZipfsResources=37,actualMappingChecks=9),'Incomplete ZIP image audit')
    require(image['bootstrapModules']==prior_image['bootstrapModules'] and image['platformModules']==['jdk.zipfs'] and prior_image['platformModules']==[],'Wrong ZIP bootstrap/platform policy')
    require(image['baseJmodChangedEntries']==['classes/jdk/internal/module/ModuleLoaderMap$Modules.class'] and len(image['loaderMapClasses'])==3,'Wrong actual loader-class changes')
    for row in [image['generatedLoaderMap'],*image['loaderMapClasses'],*image['moduleArchives'].values()]:verify(row)
    require(subset['status']=='compiled_pinned_zipfs_module_and_passed_source_provider_host_reference' and subset['sourceFiles']==14 and len(subset['classFiles'])==37 and subset['probeChecks']==32 and subset['actualSourceHostProviderExecuted'] and subset['missingProviderRejected'] and not subset['hostClassesCopied'] and subset['newNativeBindings']==0 and subset['intendedLoader']=='platform' and all(subset['moduleArchive'][k]==image['moduleArchives']['jdk.zipfs'][k] for k in ('bytes','sha256')) and subset['probeJar']==image['probeJar'],'Wrong source ZIP provider')
    require(jni['status']=='passed_actual_zipfs_jni_session_host_reference' and jni['source']==session['zipfsSessionSource'] and jni['probeBuild']==image['sourceModuleBuild'] and len(jni['cases'])==4 and jni['expectedChecks']==session['zipfsExpectedChecks']==32 and jni['localFramesClosed'] and jni['duplicateInvocationRejected'] and jni['exceptionMessagesExcluded'],'Missing real JNI error/cleanup reference')
    require(vm['status']=='strict_linked_zipfs_image_gate_with_preserved_vm' and vm['imageBuild']==session['zipfsImageBuild'] and vm['runtimeImage']==image['runtimeImage'] and vm['imageGateBytes']==image['runtimeImage']['bytes'] and vm['preservedTargetMembers']==509 and vm['changedTargetMembers']==1,'Wrong VM image-size update')
    require(prior_vm['hotspotArchive']==old['activeJvmArchive'] and session['activeJvmArchive']==session['preservedJvmArchive']==vm['hotspotArchive'] and session['managementFeatureBuild']==session['zipfsVmBuild'] and session['runtimeImageBuild']==session['zipfsImageBuild'] and session['runtimeImage']==image['runtimeImage'] and session['imageGateBytes']==vm['imageGateBytes'],'Active VM/image metadata differs')
    for data in (image,subset,vm,jni):
        for row in data['inputs']:verify(row)
    for row in (image['runtimeImage'],image['probeJar'],vm['hotspotArchive']):verify(row)
    before={u['member']:u for u in prior_vm['units']};after={u['member']:u for u in vm['units']}
    require(set(before)==set(after) and vm['selected']==vm['compiled']==510 and all(after[k]==row for k,row in before.items() if k!='zero-hotspot-primitives.o'),'VM members changed beyond primitives gate')
    a=before['zero-hotspot-primitives.o'];b=after['zero-hotspot-primitives.o']
    old_gate='const uint64_t pinned_image_bytes = '+str(prior_vm['imageGateBytes'])+'ULL;';new_gate='const uint64_t pinned_image_bytes = '+str(vm['imageGateBytes'])+'ULL;'
    verify(a['source']);verify(b['source']);verify(b['object'])
    require(Path(b['source']['path']).read_text().replace(new_gate,old_gate)==Path(a['source']['path']).read_text(),'VM primitive source changed beyond exact image-size constant')
    for key in ('extraCpuForwarders','legacyVerifierObject','legacyVerifierPatch','registrySource','registryObject','tableSource','tableObject'):
        require(vm[key]==prior_vm[key],'Preserved VM verifier/registry changed: '+key)
    allowed={'appVersion','probe','buildId','outputDirectory','identityHeader','executable','mainObject','bootstrapSource','sessionObjects','actualAudioRuntimeBuild','actualGlfwRuntimeBuild','activeJvmArchive','preservedJvmArchive','managementFeatureBuild','runtimeImage','runtimeImageBuild','imageGateBytes','classLoadLogPath','classLoadLogOption','commands','inputs','scope'}
    for key in old:
        if key not in allowed:require(session[key]==old[key],'Audio format changed preserved session field: '+key)
    require(set(session)==set(old)|set(FIELDS),'Unexpected new session fields')
    jar=image['probeJar'];require(session['zipfsPayloads']=={'runtime/ps4-zipfs-runtime-probe.jar':jar},'Wrong zipfs payload')
    require(len(patch['sources'])==3 and len(patch['headers'])==2,'Wrong source/header patch cardinality');replacements={}
    for item in patch['sources']:
        verify(item['previous']);verify(item['current']);text=Path(item['current']['path']).read_text();original=Path(item['previous']['path']).read_text()
        if Path(item['current']['path']).name=='main.c':
            text=text.replace('\nextern void ps4java_gpu_java_zipfs_json(FILE*);','').replace('ps4java_gpu_java_zipfs_json(out);','')
        elif Path(item['current']['path']).name=='zero_bootstrap_gpu.cpp':
            text=text.replace(',java.desktop,jdk.zipfs',',java.desktop')
            text=text.removeprefix('extern "C" int ps4java_gpu_java_zipfs(struct JNIEnv_*,void (*)(const char*));\n').replace(':/app0/runtime/ps4-zipfs-runtime-probe.jar','')
            text=text.replace('    if(check_file("/app0/runtime/ps4-zipfs-runtime-probe.jar",'+str(jar['bytes'])+',"'+jar['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n','').replace('    if(!r->code)r->code=ps4java_gpu_java_zipfs(env,stage);\n','')
        require(text.replace('1.42','1.41').replace('v142','v141').replace(session['buildId'],old['buildId'])==original,'Source delta exceeds zipfs fixture: '+item['current']['path'])
        a=next(x['command'] for x in old['commands'] if '-c' in x['command'] and x['command'][x['command'].index('-c')+1]==item['previous']['path'])
        b=next(x['command'] for x in session['commands'] if '-c' in x['command'] and x['command'][x['command'].index('-c')+1]==item['current']['path'])
        normalized=[old['outputDirectory'] if arg==session['outputDirectory'] else arg for arg in b];normalized[normalized.index('-c')+1]=a[a.index('-c')+1];normalized[normalized.index('-o')+1]=a[a.index('-o')+1]
        require(normalized==a,'Source compilation flags changed');replacements[a[a.index('-o')+1]]=b[b.index('-o')+1]
    for item in patch['headers']:
        verify(item['previous']);verify(item['current']);text=Path(item['current']['path']).read_text()
        if Path(item['current']['path']).name=='zero_probe_inputs.h':text=text.replace(image['runtimeImage']['sha256'],old['runtimeImage']['sha256']).replace(str(image['runtimeImage']['bytes'])+'ULL',str(old['runtimeImage']['bytes'])+'ULL')
        require(text==Path(item['previous']['path']).read_text(),'Header changed beyond exact image size/hash')
    actual=read(session['actualAudioRuntimeBuild']);previous=read(old['actualAudioRuntimeBuild'])
    changed={'hotspotArchive','runtimeImage','strictLink'}
    for key in previous:
        if key not in changed:require(actual[key]==previous[key],'Inherited runtime changed: '+key)
    require(set(actual)==set(previous)|{'zipfsImageBuild','zipfsVmBuild'} and actual['zipfsImageBuild']==session['zipfsImageBuild'] and actual['zipfsVmBuild']==session['zipfsVmBuild'] and actual['hotspotArchive']==vm['hotspotArchive'] and actual['runtimeImage']==image['runtimeImage'] and actual['strictLink']==session['executable'],'Unexpected active runtime delta')
    verify(session['zipfsSessionSource']);verify(session['zipfsSessionObject'])
    command=next(x['command'] for x in session['commands'] if '-c' in x['command'] and x['command'][x['command'].index('-c')+1]==session['zipfsSessionSource']['path'])
    require(command[command.index('-o')+1]==session['zipfsSessionObject']['path'],'Wrong compiled JNI wrapper')
    replacements[old['activeJvmArchive']['path']]=vm['hotspotArchive']['path'];replacements[old['executable']['path']]=session['executable']['path']
    expected=[replacements.get(arg,arg) for arg in next(x['command'] for x in old['commands'] if '-pie' in x['command'])];expected.insert(expected.index(vm['hotspotArchive']['path']),session['zipfsSessionObject']['path'])
    link=next(x['command'] for x in session['commands'] if '-pie' in x['command'])
    require(link==expected and old['activeJvmArchive']['path'] not in link,'Link exceeds wrapper/VM delta')
    require(session['sessionObjects']==[binding(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']]+[session['zipfsSessionObject']],'Session object set differs')
    # Evaluate the original immutable metadata gate on its real historical
    # package, never a relabeled or fabricated successful hardware receipt.
    historical=read(binding(ROOT/'artifacts/gpu-java-package-1.41.json'));path=ROOT/'native/gpu/window-delivery-v141/stb_gates_audio_format_v7.py';verify(binding(path))
    rows={}
    for row in [*historical['inputs'],*old['inputs']]:
        verify(row);key=Path(row['path']).resolve()
        require(key not in rows or rows[key]==row,'Conflicting historical metadata binding');rows[key]=row
    def cached_binding(p):
        p=Path(p).resolve()
        if p in rows:return rows[p]
        row=binding(p);verify(row);return row
    spec=importlib.util.spec_from_file_location('actual140_original_metadata_gate',path);gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
    gate.validate(historical,rows,cached_binding,require)
    require(set(report['runtimePayloads'])==set(historical['runtimePayloads'])|set(session['zipfsPayloads']),'Unexpected payload names')
    payloads={name:item['originalCompiledBinding'] for name,item in historical['runtimePayloads'].items()};payloads['runtime/lib/modules']=image['runtimeImage'];payloads.update(session['zipfsPayloads'])
    for name,row in payloads.items():require(report['runtimePayloads'][name]['originalCompiledBinding']==row and payload_manifest['payloadFilesBeforeManifest'][name]['sha256']==row['sha256'],'Changed old runtime payload: '+name)
    accepted=read(binding(ROOT/'artifacts/gpu-window-console-1.41-success.json'))
    require(accepted['runId']=='2087140' and accepted['audioFormatMetadataVerifiedOnPs4'] and accepted['cleanExitUserConfirmed'],'Missing actual accepted1.41 result')
