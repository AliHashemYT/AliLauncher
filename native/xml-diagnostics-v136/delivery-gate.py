"""Current XML/image gates plus exact preservation of delivered1.35 NIO code."""
import importlib.util,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
FIELDS=('xmlImageBuild','xmlVmBuild','xmlSessionReference','xmlSessionSource','xmlSessionObject','xmlPayloads','xmlExpectedChecks','xmlPreviousSession','xmlPatch')
def validate(report,embedded,session,verify,require,payload_manifest):
    def bind(p):
        p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=__import__('hashlib').sha256(p.read_bytes()).hexdigest())
    def read(r):verify(r);return json.loads(Path(r['path']).read_text())
    for k in FIELDS:require(report[k]==embedded[k]==session[k],'XML metadata differs: '+k)
    image=read(session['xmlImageBuild']);vm=read(session['xmlVmBuild']);reference=read(session['xmlSessionReference']);old=read(session['xmlPreviousSession']);patch=read(session['xmlPatch'])
    require(image['status']=='built_source_xml_image_with_preserved_runtime' and image['sourceCommit']=='4393b4c31a406bdf46aea1c092c1828846a5b962' and image['previousRuntimeImage']==old['runtimeImage'] and image['independentlyLinkedImagesIdentical'] and not image['hostClassesCopied'] and image['xmlNativeHeadersGenerated']==0,'XML source/image scope')
    require(image['bootstrapModules']==['java.base','java.logging','java.management','java.xml','java.desktop','jdk.unsupported'] and image['platformModules']==[] and image['imageAudit']['preservedResources']==6985 and image['imageAudit']['changedLoaderClasses']==2 and image['imageAudit']['jlinkMetadataClasses']==2 and image['imageAudit']['addedResources']==2370 and image['imageAudit']['actualMappingChecks']==8,'XML image preservation/mapping')
    require(not image['fullJavaDesktopImplemented'] and len(image['beansSourceFiles'])==2 and len(image['beansClassFiles'])==3 and image['probeChecks']==16 and image['missingXmlRejected'],'Limited JavaBeans scope and missing-XML reference')
    require(reference['status']=='passed_actual_xml_jni_session_host_reference' and reference['imageBuild']==session['xmlImageBuild'] and reference['source']==session['xmlSessionSource'] and len(reference['cases'])==4 and reference['localFramesClosed'] and reference['duplicateInvocationRejected'] and reference['exceptionMessagesExcluded'] and not reference['consoleTested'],'Missing production XML JNI rejection/cleanup reference')
    for key in ('runtimeImage','probeJar','xmlJmod','beansSubsetJmod'):verify(image[key])
    previous=read(vm['previousFeatureBuild']);before={u['member']:u for u in previous['units']};after={u['member']:u for u in vm['units']}
    require(set(before)==set(after) and vm['preservedTargetMembers']==509 and vm['changedTargetMembers']==1 and all(before[n]['object']==after[n]['object'] for n in before if n!='zero-hotspot-primitives.o'),'VM members changed beyond image gate')
    a='const uint64_t pinned_image_bytes = '+str(previous['imageGateBytes'])+'ULL;';b='const uint64_t pinned_image_bytes = '+str(vm['imageGateBytes'])+'ULL;'
    require(Path(after['zero-hotspot-primitives.o']['source']['path']).read_text().replace(b,a)==Path(before['zero-hotspot-primitives.o']['source']['path']).read_text(),'VM source exceeds exact image-size change')
    require(vm['legacyVerifierObject']==previous['legacyVerifierObject'] and vm['extraCpuForwarders']==previous['extraCpuForwarders'] and session['runtimeImage']==vm['runtimeImage']==image['runtimeImage'] and session['activeJvmArchive']==vm['hotspotArchive'],'Wrong actual XML VM/image')
    for key in ('registrySource','registryObject','tableSource','tableObject'):require(vm[key]==previous[key],'VM native registry changed')
    require(session['xmlPayloads']=={'runtime/ps4-xml-runtime-probe.jar':image['probeJar']} and session['xmlExpectedChecks']==16,'Wrong XML fixture')
    row=image['probeJar'];relative='runtime/ps4-xml-runtime-probe.jar'
    require(report['runtimePayloads'][relative]['originalCompiledBinding']==row and payload_manifest['payloadFilesBeforeManifest'][relative]['sha256']==row['sha256'],'XML packaged bytes')
    link=next(c['command'] for c in session['commands'] if '-pie' in c['command'])
    require(link.count(session['xmlSessionObject']['path'])==1 and link.count(vm['hotspotArchive']['path'])==1 and old['activeJvmArchive']['path'] not in link,'Wrong XML native inclusion')
    # Reverse every permitted source change and demand exact old source bytes.
    require(len(patch['sources'])==3 and len(patch['headers'])==2,'XML patch cardinality')
    for p in patch['sources']:
        verify(p['previous']);verify(p['current']);prior=Path(p['previous']['path']).read_text();current=Path(p['current']['path']).read_text();name=Path(p['current']['path']).name
        def remove(a,b=''):
            nonlocal current
            require(current.count(a)==1,'XML source hook count: '+a);current=current.replace(a,b)
        if name=='main.c':
            remove('\nextern void ps4java_gpu_java_xml_json(FILE*);');remove('ps4java_gpu_java_xml_json(out);')
        elif name=='zero_bootstrap_gpu.cpp':
            remove('extern "C" int ps4java_gpu_java_xml(struct JNIEnv_*,void (*)(const char*));\n')
            fmt=session['classLoadLogOption'].replace('{run}','%llu')
            remove('    char run_log_option[512];\n    const int run_log_length=snprintf(run_log_option,sizeof(run_log_option),"'+fmt+'",ps4java_gpu_nio_run_id());\n    if(run_log_length<0||static_cast<size_t>(run_log_length)>=sizeof(run_log_option))return r->code=EOVERFLOW;\n')
            remove('{run_log_option,nullptr}','{const_cast<char*>("'+old['classLoadLogOption'].replace('v135','v136')+'"),nullptr}')
            remove(':/app0/runtime/ps4-xml-runtime-probe.jar');remove('--add-modules=jdk.unsupported,java.management,java.logging,java.xml,java.desktop','--add-modules=jdk.unsupported,java.management,java.logging')
            remove('    if(check_file("/app0/'+relative+'",'+str(row['bytes'])+',"'+row['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n')
            remove('v136-'+session['buildId']+'-%llu-nio.dat','v136-'+old['buildId']+'-%llu-nio.dat')
            remove('    if(!r->code)r->code=ps4java_gpu_java_xml(env,stage);\n')
        require(current.replace('1.36','1.35').replace('v136','v135')==prior,'Source changed beyond explicit XML and per-run log hooks: '+name)
    for p in patch['headers']:
        verify(p['previous']);verify(p['current']);text=Path(p['current']['path']).read_text();beforetext=Path(p['previous']['path']).read_text()
        if Path(p['current']['path']).name=='zero_probe_inputs.h':text=text.replace(image['runtimeImage']['sha256'],old['runtimeImage']['sha256']).replace(str(image['runtimeImage']['bytes'])+'ULL',str(old['runtimeImage']['bytes'])+'ULL')
        require(text==beforetext,'Header changed beyond exact image binding')
    for key in ('nioRuntimeBuild','nioJavaReference','nioSessionReference','nioSessionSource','nioSessionObject','nioPayloads','nioProbeJar','nioExpectedMask','nioExpectedCounts','sourcePatch'):
        require(session[key]==old[key],'NIO implementation/test changed: '+key)
    # Validate the actual historical NIO proof against its own byte-bound source
    # and package. Current source/objects are matched to it above; no receipt is
    # rewritten or relabelled as a current console success.
    oldpackage=read(bind(ROOT/'artifacts/gpu-java-package-1.35.json'));oldembedded=read(oldpackage['embeddedMetadata']);oldmanifest=read(oldpackage['embeddedBuildManifest'])
    gatepath=ROOT/'native/nio-diagnostics-v135/delivery-gate.py';verify(bind(gatepath));spec=importlib.util.spec_from_file_location('preserved135_nio_gate',gatepath);gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
    gate.validate(oldpackage,oldembedded,old,verify,require,oldmanifest)
