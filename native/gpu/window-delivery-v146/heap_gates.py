"""Validate the real1.45 predecessor and the two-member bounded-heap repair."""
from pathlib import Path
import importlib.util,json
ROOT=Path(__file__).resolve().parents[3]
FIELDS=('heapVmBuild','heapPolicyReference','heapPreviousSession','heapPatch')
def validate(report,rows,binding,require):
    def verify(row):
        path=Path(row['path']).resolve()
        if path in rows:require(rows[path]==row,'Conflicting heap-policy input '+str(path))
        else:require(binding(path)==row,'Changed heap-policy input '+str(path));rows[path]=row
    def read(row):verify(row);return json.loads(Path(row['path']).read_text())
    def artifact(n):return read(binding(ROOT/'artifacts'/n))
    verify(binding(__file__));historical=artifact('gpu-java-package-1.45.json');old=read(historical['sessionReport']);session=read(report['sessionReport']);embedded=read(report['embeddedMetadata'])
    rejected=artifact('gpu-window-console-1.45-rejected.json')
    require(rejected['status']=='native_gpu_passed_but_vm_refused_heap_configuration' and rejected['vmCreateCode']==-1 and rejected['observedRuntimeStages']==[1,2] and rejected['buildId']==old['buildId'] and rejected['javaExecuted'] is False,'Missing actual prior refusal')
    verify(rejected['consoleReceipt'])
    path=ROOT/'native/gpu/window-delivery-v145/entry_gates.py';verify(binding(path));spec=importlib.util.spec_from_file_location('actual145_gate_before_heap_repair',path);gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate);gate.validate(historical,rows,binding,require)
    for key in FIELDS:require(report[key]==session[key]==embedded[key],'Heap metadata mismatch '+key)
    require(session['heapPreviousSession']==historical['sessionReport'] and old['appVersion']=='1.45' and session['appVersion']=='1.46','Wrong heap predecessor')
    vm=read(session['heapVmBuild']);previous=read(vm['previousFeatureBuild']);reference=read(session['heapPolicyReference']);patch=read(session['heapPatch']);vm_patch=read(vm['heapPolicyPatch'])
    require(vm['status']=='strict_linked_explicit_heap128_vm_preserving_other_members' and vm['preservedTargetMembers']==508 and vm['changedTargetMembers']==2 and vm['maxHeapMiB']==vm['mappingAuditMaximumMiB']==128 and vm['maxRamPolicyMiB']==256 and not vm['javaImageChanged'] and not vm['jitEnabled'],'Wrong bounded VM scope')
    require(vm['runtimeImage']==session['runtimeImage']==old['runtimeImage'] and session['activeJvmArchive']==session['preservedJvmArchive']==vm['hotspotArchive'] and session['managementFeatureBuild']==session['heapVmBuild'],'VM/image selection mismatch')
    require(previous['hotspotArchive']==old['activeJvmArchive'],'Wrong previous active VM')
    require(reference['status']=='passed_exact_heap_policy_gates_and_real_host_mapping' and reference['sourceBodiesExecuted'] and reference['windowsPageProtectionExecuted'] and reference['oldRejects145FlagCombination'] and reference['newRequiresExplicit128Heap256Ram'] and sum(g['checks'] for g in reference['gates'])==128 and reference['mappingChecks']==39 and reference['mappingSizesMiB']==[32,64,128] and not reference['consoleTested'],'Missing executed gate/mapping checks')
    flags=artifact('heap128-session-policy-reference-v1.json')
    require(flags['status']=='passed_actual_bootstrap_vm_heap_policy_contract' and flags['session']==report['sessionReport'] and flags['vmBuild']==session['heapVmBuild'] and flags['flagsMiB']==flags['vmPolicyMiB']==dict(heap=128,ram=256,classSpace=16,metaspace=64) and flags['old145MismatchDetected'] and flags['actualNewArchiveLinkedExactlyOnce'] and flags['rejectedFlagDrifts']==21,'Bootstrap and VM policy contract missing')
    linked=artifact('heap128-linked-policy-reference-v1.json')
    require(linked['status']=='passed_actual_final_elf_heap_policy_inspection' and linked['session']==report['sessionReport'] and linked['sourceExecutable']==session['executable'] and linked['heapVmBuild']==session['heapVmBuild'] and linked['compiledRamComparisonMiB']==256 and linked['compiledHeapComparisonMiB']==linked['compiledMappingCallMiB']==linked['compiledMappingLimitMiB']==128,'Actual linked heap/mapping policy missing')
    verify(linked['disassembly'])
    for data in (vm,reference,flags,linked):
        for row in data['inputs']:verify(row)
    for row in (vm['hotspotArchive'],previous['hotspotArchive']):verify(row)
    helper=ROOT/'native/openjdk/build-zero-runtime.py';verify(binding(helper));spec=importlib.util.spec_from_file_location('heap_gate_actual_archive_reader',helper);ar=importlib.util.module_from_spec(spec);spec.loader.exec_module(ar)
    before=ar.archive_member_hashes(previous['hotspotArchive']['path']);after=ar.archive_member_hashes(vm['hotspotArchive']['path'])
    changed=sorted(k for k in before if before[k]!=after.get(k));require(set(before)==set(after) and len(after)==510 and changed==vm['changedMembers']==['orbis_memory_audit.o','zero-hotspot-primitives.o'] and after==vm['archiveMemberHashes'],'Actual VM member preservation failed')
    allowed={
      'zero-hotspot-primitives.o':[
       ('const uint64_t probe_heap_bytes = 32ULL * 1024ULL * 1024ULL;','const uint64_t probe_heap_bytes = 128ULL * 1024ULL * 1024ULL;'),
       ('const uint64_t max_ram_policy_bytes = 128ULL * 1024ULL * 1024ULL;','const uint64_t max_ram_policy_bytes = 256ULL * 1024ULL * 1024ULL;'),
       ('requires explicit MaxRAM=128m/Xmx32m/','requires explicit MaxRAM=256m/Xmx128m/')],
      'orbis_memory_audit.o':[('const size_t maximum_bytes = 32U * 1024U * 1024U;','const size_t maximum_bytes = 128U * 1024U * 1024U;')]}
    require(len(vm_patch['sources'])==2,'Wrong VM source patch count')
    for item in vm_patch['sources']:
        verify(item['previous']);verify(item['current']);text=Path(item['previous']['path']).read_text()
        require(item['changes']==[dict(before=a,after=b) for a,b in allowed[item['member']]],'Unapproved VM edits')
        for a,b in allowed[item['member']]:require(text.count(a)==1,'Changed VM patch anchor');text=text.replace(a,b)
        require(text==Path(item['current']['path']).read_text(),'VM source edit exceeds policy changes')
    changed_fields={'appVersion','probe','buildId','outputDirectory','identityHeader','executable','mainObject','bootstrapSource','sessionObjects','actualAudioRuntimeBuild','actualGlfwRuntimeBuild','classLoadLogPath','classLoadLogOption','activeJvmArchive','preservedJvmArchive','managementFeatureBuild','commands','inputs','scope'}
    require(set(session)==set(old)|set(FIELDS),'Unexpected heap session fields')
    for key in old:
        if key not in changed_fields:require(session[key]==old[key],'Changed preserved entry/fixture field '+key)
    require(len(patch['sources'])==3,'Wrong identity/bootstrap source count');replacements={}
    for item in patch['sources']:
        verify(item['previous']);verify(item['current']);text=Path(item['previous']['path']).read_text().replace('1.45','1.46').replace('v145','v146').replace(old['buildId'],session['buildId'])
        if Path(item['current']['path']).name=='zero_bootstrap_gpu.cpp':require(text.count('"-XX:MaxRAM=128m"')==1,'Wrong old RAM option');text=text.replace('"-XX:MaxRAM=128m"','"-XX:MaxRAM=256m"')
        require(text==Path(item['current']['path']).read_text(),'Workload change beyond RAM policy/identity')
        a=next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==item['previous']['path']);b=next(c['command'] for c in session['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==item['current']['path'])
        normalized=[old['outputDirectory'] if x==session['outputDirectory'] else x for x in b];normalized[normalized.index('-c')+1]=a[a.index('-c')+1];normalized[normalized.index('-o')+1]=a[a.index('-o')+1];require(a==normalized,'Session compiler flags changed');replacements[a[a.index('-o')+1]]=b[b.index('-o')+1]
    actual=read(session['actualAudioRuntimeBuild']);prior_runtime=read(old['actualAudioRuntimeBuild'])
    require(actual==dict(prior_runtime,hotspotArchive=vm['hotspotArchive'],strictLink=session['executable'],heapPolicyBuild=session['heapVmBuild']) and session['actualAudioRuntimeBuild']==session['actualGlfwRuntimeBuild'],'Unexpected native runtime edit')
    replacements[old['activeJvmArchive']['path']]=vm['hotspotArchive']['path'];replacements[old['executable']['path']]=session['executable']['path']
    require(next(c['command'] for c in session['commands'] if '-pie' in c['command'])==[replacements.get(x,x) for x in next(c['command'] for c in old['commands'] if '-pie' in c['command'])],'Link changes exceed VM/identity')
    require(session['sessionObjects']==[binding(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']],'Session object preservation differs')
    compiled=artifact('gpu-stb-session-link-reference-1.46.json');require(compiled['sourceExecutable']==session['executable'] and compiled['actualJniMappingsVerified']==4424 and compiled['actualJniPointerRelocationsVerified']==8848,'Actual compiled registry/CFG proof missing')
    for row in compiled['inputs']:verify(row)
    require(report['runtimeLayout']==historical['runtimeLayout'] and set(report['runtimePayloads'])==set(historical['runtimePayloads']),'Java runtime payload layout changed')
    for name,row in historical['runtimePayloads'].items():require(report['runtimePayloads'][name]['originalCompiledBinding']==row['originalCompiledBinding'],'Changed Java payload '+name)
    require(report['privateFixturePackage'] and not report['publicBinaryRedistributionReady'],'Lost license scope')
