"""Retain real1.46 failure and prove the narrow full-hash/checkpoint repair."""
from pathlib import Path
import importlib.util,json
ROOT=Path(__file__).resolve().parents[3]
FIELDS=('entryHashReference','entryHashPreviousSession','entryHashPatch')
def validate(report,rows,binding,require):
    def verify(row):
        p=Path(row['path']).resolve()
        if p in rows:require(rows[p]==row,'Conflicting entry-hash input '+str(p))
        else:require(binding(p)==row,'Changed entry-hash input '+str(p));rows[p]=row
    def read(row):verify(row);return json.loads(Path(row['path']).read_text())
    def artifact(n):return read(binding(ROOT/'artifacts'/n))
    verify(binding(__file__));historical=artifact('gpu-java-package-1.46.json');old=read(historical['sessionReport']);session=read(report['sessionReport']);embedded=read(report['embeddedMetadata'])
    timeout_ref=artifact('entry-timeout-reader-reference-v147.json')
    require(timeout_ref['status']=='actual_unjoined_record_preserved_and_success_rejected' and timeout_ref['checks']==10 and timeout_ref['rawIdentityUnchanged'] and not timeout_ref['hardwarePositiveConstructed'] and not timeout_ref['console147Tested'] and timeout_ref['reader']==binding(Path(__file__).parent/'record.py'),'Missing negative deadline parser checks')
    for row in timeout_ref['inputs']:verify(row)
    rejected=artifact('gpu-window-console-1.46-rejected.json')
    require(rejected['status']=='vm_started_entry_invoked_worker_deadline' and rejected['runId']=='2159565' and rejected['buildId']==old['buildId'] and rejected['workerJoined'] is False and rejected['workerCode']==60 and rejected['observedRuntimeStages']==list(range(1,11)) and rejected['entryInvocationObserved'] and not rejected['entryReturnObserved'],'Missing real1.46 timeout')
    verify(rejected['consoleReceipt'])
    p=ROOT/'native/gpu/window-delivery-v146/heap_gates.py';verify(binding(p));spec=importlib.util.spec_from_file_location('actual146_heap_history_before_entry_hash',p);gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate);gate.validate(historical,rows,binding,require)
    for key in FIELDS:require(report[key]==session[key]==embedded[key],'Entry-hash metadata mismatch '+key)
    require(session['entryHashPreviousSession']==historical['sessionReport'] and session['appVersion']=='1.47','Wrong actual predecessor')
    ref=read(session['entryProbeReference']);hashref=read(session['entryHashReference']);patch=read(session['entryHashPatch'])
    require(ref['status']=='target_compiled_fixture_and_host_native_hash_entry_verified' and len(ref['cases'])==11 and ref['expectedChecks']==8 and ref['nativeHashRecomputedDuringJavaInvocation'] and ref['nativeHashAlgorithm']=='SHA-256' and ref['nativeHashBytes']==23028853 and not ref['consoleTested'] and not ref['clientPackaged'] and not ref['credentialsUsed'],'Wrong native hash/entry host proof')
    require(hashref['status']=='passed_production_native_file_hash_and_io_failure_cases' and hashref['checks']==23 and hashref['actualClientHashed'] and hashref['independentHashlibComparison'] and not hashref['consoleTested'],'Missing full hash error cases')
    require(session['entrySessionReference']==session['entryProbeReference'] and session['entrySessionSource']==ref['sessionSource'] and session['entryPayloads']=={'runtime/ps4-minecraft-entry-probe.jar':ref['fixtureJar']} and session['entryClient']==ref['officialClient']==old['entryClient'],'Wrong compiled fixture/client')
    for data in (ref,hashref):
        for row in data['inputs']:verify(row)
    for row in (ref['fixtureJar'],ref['sessionSource'],ref['hashSource'],session['entrySessionObject']):verify(row)
    changed={'appVersion','probe','buildId','outputDirectory','identityHeader','executable','mainObject','bootstrapSource','sessionObjects','actualAudioRuntimeBuild','actualGlfwRuntimeBuild','classLoadLogPath','classLoadLogOption','entryProbeReference','entrySessionReference','entrySessionSource','entrySessionObject','entryPayloads','commands','inputs','scope'}
    require(set(session)==set(old)|set(FIELDS),'Unexpected entry-hash session fields')
    for key in old:
        if key not in changed:require(session[key]==old[key],'Changed preserved workload '+key)
    require(len(patch['sources'])==3,'Wrong source identity patch count');replacements={}
    for item in patch['sources']:
        verify(item['previous']);verify(item['current']);require(Path(item['previous']['path']).parent==Path(old['outputDirectory']),'Wrong source ancestor')
        text=Path(item['previous']['path']).read_text().replace('1.46','1.47').replace('v146','v147').replace(old['buildId'],session['buildId'])
        if Path(item['current']['path']).name=='zero_bootstrap_gpu.cpp':
            before=old['entryPayloads']['runtime/ps4-minecraft-entry-probe.jar'];after=ref['fixtureJar']
            a='check_file("/app0/runtime/ps4-minecraft-entry-probe.jar",'+str(before['bytes'])+',"'+before['sha256']+'"';b='check_file("/app0/runtime/ps4-minecraft-entry-probe.jar",'+str(after['bytes'])+',"'+after['sha256']+'"';require(text.count(a)==1,'Fixture hash anchor changed');text=text.replace(a,b)
        require(text==Path(item['current']['path']).read_text(),'Unexpected bootstrap change')
        a=next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==item['previous']['path']);b=next(c['command'] for c in session['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==item['current']['path']);normalized=[old['outputDirectory'] if x==session['outputDirectory'] else x for x in b];normalized[normalized.index('-c')+1]=a[a.index('-c')+1];normalized[normalized.index('-o')+1]=a[a.index('-o')+1];require(a==normalized,'Compiler policy changed');replacements[a[a.index('-o')+1]]=b[b.index('-o')+1]
    previous_runtime=read(old['actualAudioRuntimeBuild']);actual=read(session['actualAudioRuntimeBuild']);require(actual==dict(previous_runtime,strictLink=session['executable']) and session['actualAudioRuntimeBuild']==session['actualGlfwRuntimeBuild'],'Changed underlying128MiB runtime')
    c=next(c['command'] for c in session['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==ref['sessionSource']['path']);require(c[c.index('-o')+1]==session['entrySessionObject']['path'],'Wrong compiled entry object')
    base=next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==old['bootstrapSource']['path']);normalized=[old['outputDirectory'] if x==session['outputDirectory'] else x for x in c];normalized[normalized.index('-c')+1]=base[base.index('-c')+1];normalized[normalized.index('-o')+1]=base[base.index('-o')+1];require(normalized==base,'Entry compiler flags differ')
    replacements[old['entrySessionObject']['path']]=session['entrySessionObject']['path'];replacements[old['executable']['path']]=session['executable']['path']
    require(next(c['command'] for c in session['commands'] if '-pie' in c['command'])==[replacements.get(a,a) for a in next(c['command'] for c in old['commands'] if '-pie' in c['command'])],'Unexpected link changes')
    require(session['sessionObjects']==[binding(replacements.get(r['path'],r['path'])) for r in old['sessionObjects']],'Object preservation differs')
    compiled=artifact('gpu-stb-session-link-reference-1.47.json');require(compiled['sourceExecutable']==session['executable'] and compiled['actualJniMappingsVerified']==4424 and compiled['actualJniPointerRelocationsVerified']==8848,'Missing compiled registry/CFG proof')
    for row in compiled['inputs']:verify(row)
    require(report['runtimeLayout']==historical['runtimeLayout'] and set(report['runtimePayloads'])==set(historical['runtimePayloads']),'Runtime layout changed')
    for name,row in historical['runtimePayloads'].items():require(report['runtimePayloads'][name]['originalCompiledBinding']==(ref['fixtureJar'] if name=='runtime/ps4-minecraft-entry-probe.jar' else row['originalCompiledBinding']),'Unexpected Java payload change '+name)
    require(session['workerDeadlineSeconds']==120 and report['privateFixturePackage'] and not report['publicBinaryRedistributionReady'],'Lost deadline/license scope')
