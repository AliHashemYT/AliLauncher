"""Retain the complete151 gates and check the isolated source EC/image delta."""
from pathlib import Path
import importlib.util,json
ROOT=Path(__file__).resolve().parents[3]
FIELDS=('ecImageBuild','ecVmBuild','ecImageGateReference','ecSessionReference','ecSessionSource','ecSessionObject','ecPayloads','ecExpectedChecks','ecPreviousSession','ecPreviousAccepted','ecPatch')
def validate(report,rows,binding,require):
    def verify(row):
        path=Path(row['path']).resolve()
        if path in rows:require(rows[path]==row,'Conflicting EC input '+str(path))
        else:require(binding(path)==row,'Changed EC input '+str(path));rows[path]=row
    def read(row):verify(row);return json.loads(Path(row['path']).read_text())
    def artifact(name):return read(binding(ROOT/'artifacts'/name))
    verify(binding(__file__))
    historical=artifact('gpu-java-package-1.51.json');old=read(historical['sessionReport']);session=read(report['sessionReport']);embedded=read(report['embeddedMetadata'])
    path=ROOT/'native/gpu/window-delivery-v151/network_gates-v2.py';verify(binding(path));spec=importlib.util.spec_from_file_location('accepted151_network_gates',path);prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior);prior.validate(historical,rows,binding,require)
    accepted=read(session['ecPreviousAccepted']);require(accepted['buildId']==old['buildId'] and accepted['selectedCombinedAssertions']==332 and accepted['cleanExitUserConfirmed'] and accepted['dnsLookupVerifiedOnPs4'] and not accepted['consoleSystemDnsChanged'],'Missing accepted151')
    verify(accepted['consoleReceipt']);verify(accepted['delivery'])
    for row in accepted['rawRecords']:verify(row)
    require(session['appVersion']=='1.52' and session['ecPreviousSession']==historical['sessionReport'],'Wrong EC predecessor')
    for key in FIELDS:require(report[key]==session[key]==embedded[key],'EC metadata mismatch '+key)
    image=read(session['ecImageBuild']);vm=read(session['ecVmBuild']);gate=read(session['ecImageGateReference']);ref=read(session['ecSessionReference']);patch=read(session['ecPatch'])
    require(image['independentlyLinkedImagesIdentical'] and image['oldModuleResourcesPreserved'] and image['negativeCases']==3 and image['platformModules']==['jdk.zipfs','jdk.crypto.ec'] and not image['hostClassesCopied'] and image['newNativeBindings']==0 and image['previousRuntimeImage']==old['runtimeImage'],'Wrong source EC image delta')
    require(vm['changedMembers']==['zero-hotspot-primitives.o'] and vm['changedTargetMembers']==1 and vm['preservedTargetMembers']==509 and vm['previousFeatureBuild']==old['heapVmBuild'] and vm['runtimeImage']==image['runtimeImage'],'Unexpected VM EC/image delta')
    previous_vm=read(vm['previousFeatureBuild']);require(set(vm['archiveMemberHashes'])==set(previous_vm['archiveMemberHashes']) and [name for name in vm['archiveMemberHashes'] if vm['archiveMemberHashes'][name]!=previous_vm['archiveMemberHashes'][name]]==['zero-hotspot-primitives.o'],'VM members changed beyond image gate')
    require(vm['maxHeapMiB']==128 and vm['maxRamPolicyMiB']==256 and vm['mappingAuditMaximumMiB']==128 and not vm['jitEnabled'],'Heap/mapping/interpreter policy changed')
    require(gate['status']=='passed_exact_ec_image_gate_bodies' and gate['sourceBodiesExecuted'] and gate['mappingBodyUnchanged'] and sum(g['checks'] for g in gate['gates'])==128 and not gate['consoleTested'],'Missing actual EC gate-body checks')
    require(ref['status']=='passed_source_ec_host_and_production_jni_failures' and ref['expectedChecks']==26 and ref['caseCount']==len(ref['cases'])==7 and ref['actualSourceHostProviderExecuted'] and ref['hostInterpreterOnly'] and ref['targetRngUnavailableOnHost'] and ref['targetRandomAlgorithm']=='NativePRNGNonBlocking' and ref['targetRandomProvider']=='SUN' and not ref['randomFallbackAllowed'] and ref['localFramesClosed'] and ref['duplicateInvocationRejected'] and ref['exceptionMessagesExcluded'] and not ref['consoleTested'],'Wrong EC host/JNI scope')
    require(session['ecSessionSource']==ref['sessionSource'] and session['ecExpectedChecks']==26 and session['ecPayloads']=={'runtime/ps4-ec-runtime-probe.jar':ref['probeJar']},'Wrong compiled EC fixture')
    grammar=artifact('ec-receipt-reference-v152.json');require(grammar['checks']==66 and grammar['validator']==binding(Path(__file__).parent/'record.py') and not grammar['completeHardwareReceiptConstructed'],'Missing EC malformed-output checks')
    network_grammar=artifact('network-prerequisites-receipt-reference-v152.json');require(network_grammar['checks']==365 and network_grammar['validator']==binding(Path(__file__).parent/'record.py') and not network_grammar['completeHardwareReceiptConstructed'],'Lost DNS/setup malformed-output checks')
    correction=artifact('ec-freezer-proof-name-correction-v1.json');verify(correction['previousRecipe']);verify(correction['selectedRecipe']);verify(correction['completedProof']);require(not correction['freezerImplementationChanged'] and not correction['proofRepeated'],'Unexpected freezer proof correction')
    for data in (image,vm,gate,ref,grammar,network_grammar):
        for row in data['inputs']:verify(row)
    for row in (image['runtimeImage'],vm['hotspotArchive'],ref['probeJar'],session['ecSessionObject']):verify(row)
    changed={'appVersion','probe','buildId','outputDirectory','identityHeader','executable','mainObject','bootstrapSource','sessionObjects','actualAudioRuntimeBuild','actualGlfwRuntimeBuild','activeJvmArchive','preservedJvmArchive','managementFeatureBuild','runtimeImage','runtimeImageBuild','imageGateBytes','classLoadLogPath','classLoadLogOption','commands','inputs','scope',*FIELDS}
    require(set(session)==set(old)|set(FIELDS),'Unexpected EC session metadata')
    for key in old:
        if key not in changed:require(session[key]==old[key],'Changed accepted151 component '+key)
    require(session['activeJvmArchive']==session['preservedJvmArchive']==vm['hotspotArchive'] and session['runtimeImage']==image['runtimeImage'] and session['runtimeImageBuild']==session['ecImageBuild'] and session['managementFeatureBuild']==session['ecVmBuild'] and session['imageGateBytes']==image['runtimeImage']['bytes'],'Incorrect active EC image/VM')
    require(len(patch['sources'])==3 and len(patch['headers'])==2,'EC source patch coverage')
    replacements={old['executable']['path']:session['executable']['path'],old['activeJvmArchive']['path']:session['activeJvmArchive']['path']}
    for item in patch['sources']:
        verify(item['previous']);verify(item['current']);name=Path(item['previous']['path']).name
        require(Path(item['previous']['path']).parent==Path(old['outputDirectory']),'Wrong EC source ancestor')
        before=Path(item['previous']['path']).read_text();after=Path(item['current']['path']).read_text()
        # The source diff is archived in full; enforce isolated feature tokens
        # and preservation of all pre-existing statements by reversing additions.
        normalized=after
        if name=='main.c':
            normalized=normalized.replace('\nextern void ps4java_gpu_java_ec_json(FILE*);','').replace('ps4java_gpu_java_ec_json(out);','')
        elif name=='zero_bootstrap_gpu.cpp':
            normalized=normalized.removeprefix('extern "C" int ps4java_gpu_java_ec(struct JNIEnv_*,void (*)(const char*));\n')
            normalized=normalized.replace(':/app0/runtime/ps4-ec-runtime-probe.jar','').replace('java.desktop,jdk.zipfs,jdk.crypto.ec','java.desktop,jdk.zipfs')
            normalized=normalized.replace('    if(!r->code)r->code=ps4java_gpu_java_ec(env,stage);\n','')
            lines=normalized.splitlines(keepends=True);removed=[s for s in lines if 'check_file("/app0/runtime/ps4-ec-runtime-probe.jar"' in s]
            require(len(removed)==1 and str(ref['probeJar']['bytes']) in removed[0] and ref['probeJar']['sha256'] in removed[0],'Missing exact EC JAR preflight');normalized=''.join(s for s in lines if s not in removed)
        require(normalized==before.replace('1.51','1.52').replace('v151','v152').replace(old['buildId'],session['buildId']),'Unexpected EC main/bootstrap/fault change')
        a=next(x['command'] for x in old['commands'] if '-c' in x['command'] and x['command'][x['command'].index('-c')+1]==item['previous']['path']);b=next(x['command'] for x in session['commands'] if '-c' in x['command'] and x['command'][x['command'].index('-c')+1]==item['current']['path'])
        expected=[session['outputDirectory'] if s==old['outputDirectory'] else s for s in a];expected[expected.index('-c')+1]=item['current']['path'];expected[expected.index('-o')+1]=b[b.index('-o')+1];require(expected==b,'Changed compiler policy');replacements[a[a.index('-o')+1]]=b[b.index('-o')+1]
    for item in patch['headers']:
        verify(item['previous']);verify(item['current']);expected=Path(item['previous']['path']).read_text()
        if Path(item['current']['path']).name=='zero_probe_inputs.h':expected=expected.replace(old['runtimeImage']['sha256'],session['runtimeImage']['sha256']).replace(str(old['runtimeImage']['bytes'])+'ULL',str(session['runtimeImage']['bytes'])+'ULL')
        require(expected==Path(item['current']['path']).read_text(),'Wrong image/core header delta')
    before=read(old['actualAudioRuntimeBuild']);actual=read(session['actualAudioRuntimeBuild']);require(actual==dict(before,hotspotArchive=vm['hotspotArchive'],runtimeImage=image['runtimeImage'],strictLink=session['executable'],ecImageBuild=session['ecImageBuild'],ecVmBuild=session['ecVmBuild']) and session['actualAudioRuntimeBuild']==session['actualGlfwRuntimeBuild'],'Underlying runtime changed beyond EC image')
    expected=[replacements.get(s,s) for s in next(x['command'] for x in old['commands'] if '-pie' in x['command'])];expected.insert(expected.index(vm['hotspotArchive']['path']),session['ecSessionObject']['path']);require(expected==next(x['command'] for x in session['commands'] if '-pie' in x['command']),'Unexpected final link delta')
    require(session['sessionObjects']==[binding(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']]+[session['ecSessionObject']],'Wrong session object delta')
    require(set(report['runtimePayloads'])==set(historical['runtimePayloads'])|set(session['ecPayloads']),'Runtime payload set changed')
    for name,row in historical['runtimePayloads'].items():
        expected=image['runtimeImage'] if name=='runtime/lib/modules' else row['originalCompiledBinding'];require(report['runtimePayloads'][name]['originalCompiledBinding']==expected,'Wrong runtime payload delta '+name)
    compiled=artifact('gpu-stb-session-link-reference-1.52.json');require(compiled['sourceExecutable']==session['executable'] and compiled['actualJniMappingsVerified']==4424 and compiled['actualJniPointerRelocationsVerified']==8848,'Missing final ELF/JNI proof')
    for row in compiled['inputs']:verify(row)
    final=artifact('ec-final-reference-v152.json');require(final['status']=='passed_actual_ec_and_retained_dns_call_routes' and final['sourceExecutable']==session['executable'] and final['newUndefinedImports']==[] and len(final['routes'])==7 and final['actualEcBootstrapCallVerified'] and final['actualEcResultSerializationCallVerified'] and final['networkSessionObjectPreserved'] and final['registryBindings']==4424 and not final['consoleTested'],'Wrong actual EC link/routes')
    for row in final['inputs']:verify(row)
    correction=artifact('ec-runtime-count-stage-correction-v1.json');verify(correction['failedRecipe']);verify(correction['selectedRecipe']);verify(correction['failedTrace']);require(correction['allExistingChecksRetained'] and not correction['packageChanged'] and correction['requiredRuntimePayloads']==60,'Missing stage-count correction')
    inventory=artifact('gpu-runtime-inventory-1.52-erratum.json');require(inventory['packageReport']==binding(ROOT/'artifacts/gpu-java-package-1.52.json') and inventory['package']==report['package'] and inventory['reportedRuntimeFileCount']==59 and inventory['actualRuntimeFileCount']==inventory['authoritativePayloadCount']==60 and report['runtimeLayout']['runtimeFileCount']==59 and not inventory['packageBytesChanged'] and not inventory['completedReportChanged'],'Unqualified stale external runtime summary')
    require('runtimeLayout' not in embedded and 'runtimeFileCount' not in embedded,'Unexpected embedded count summary')
    for group in inventory['actualInventories'].values():
        require(set(group)==set(report['runtimePayloads']),'Qualified inventory set mismatch')
        for name,row in group.items():
            verify(row);require((row['bytes'],row['sha256'])==(report['runtimePayloads'][name]['originalCompiledBinding']['bytes'],report['runtimePayloads'][name]['originalCompiledBinding']['sha256']),'Qualified inventory bytes mismatch')
    for row in inventory['inputs']:verify(row)
    path_correction=artifact('runtime-inventory-extraction-root-correction-v1.json');verify(path_correction['failedRecipe']);verify(path_correction['selectedRecipe']);require(not path_correction['checksRemoved'] and not path_correction['packageChanged'],'Inventory path correction changed validation')
    require(report['privateFixturePackage'] and not report['publicBinaryRedistributionReady'] and session['workerDeadlineSeconds']==120,'Lost release/deadline scope')
