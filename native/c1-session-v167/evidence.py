"""Strict expanded-C1 evidence rules; pure functions, no FTP or invented results."""
import json

PHASES=('baseline','numbers','exceptions','objects','gc','threads','benchmark')
RESULTS=(1,1,1,1,31,1,1)
CHECKS=(288,496,9,258,5,8,5)
AFTER_CHECKS=(144,496,9,258,5,8,5)
METHODS=(((0,31),),((1,31),(2,31),(3,31),(14,31)),((4,31),(5,31),(6,31),(7,31)),((8,31),(10,31)),((8,31),(9,31),(10,31)),((0,31),(10,31),(11,31),(12,31)),((13,31),(15,1)))
KNOWN={'C1_expanded_phase','C1_gc_barrier','C1_concurrent_gc','C1_paired_loop_timing','C1_expanded_summary'}

def strict_json_loads(value):
    def pairs(items):
        result={}
        for key,item in items:
            if key in result:raise ValueError('duplicate JSON key: '+key)
            result[key]=item
        return result
    def bad_constant(value):raise ValueError('non-finite JSON number: '+value)
    return json.loads(value,object_pairs_hook=pairs,parse_constant=bad_constant)

def integer(value):return type(value) is int
def exact_int(value,expected):return integer(value) and value==expected
def natural(value):return integer(value) and 0<=value<2**63
def positive(value):return integer(value) and 0<value<180_000_000_000

def evaluate_bundle(bundle):
    errors=[]
    def need(condition,message):
        if not condition:errors.append(message)
        return bool(condition)
    if type(bundle) is not dict:return dict(suiteVerified=False,compiledMethodsVerified=False,errors=['bundle is not an object'],stageProgress=[])
    expected=bundle.get('expectedIdentity')
    expected_ok=type(expected) is dict and expected.get('appVersion')=='1.67' and all(type(expected.get(k)) is str and expected[k] for k in ['appVersion','buildId','runId'])
    need(expected_ok,'expected identity invalid')
    def identity(obj,label):
        return need(type(obj) is dict and expected_ok and all(type(obj.get(k)) is str and obj.get(k)==expected[k] for k in ['appVersion','buildId','runId']),label+' identity mismatch or missing')
    collection=bundle.get('collectionErrors')
    need(type(collection) is list and len(collection)==0,'collection or parse errors present')
    need(bundle.get('stableReads') is True,'raw records not fully double-read stable')
    need(bundle.get('faultFilePresent') is True and exact_int(bundle.get('faultBytes'),0),'fault record missing or nonempty')
    need(exact_int(bundle.get('fatalBytes'),0),'nonempty or malformed fatal evidence')

    cache=bundle.get('codecache');cache=cache if type(cache) is dict else {}
    identity(cache,'codecache')
    need(cache.get('probe')=='isolated_C1_codecache_policy','code-cache probe identity invalid')
    need(all(exact_int(cache.get(k),0) for k in ['code','protectCode','restoreCode','releaseCode']),'code-cache operation failed or malformed')
    need(exact_int(cache.get('bytes'),16*1024*1024),'wrong code-cache size')
    for key,value in [('queryCodes',0),('observedModes',7)]:
        items=cache.get(key)
        need(type(items) is list and len(items)==2 and all(exact_int(x,value) for x in items),'code-cache '+key+' invalid')
    need(cache.get('canaries') is True and cache.get('containsQueriedPages') is True and cache.get('javaHeapExecutable') is False,'code-cache canaries/containment/heap invariant failed')

    boot=bundle.get('bootstrap');boot=boot if type(boot) is dict else {}
    identity(boot,'bootstrap')
    need(exact_int(boot.get('standaloneC1Code'),0),'standalone result failed or missing')
    runtime=boot.get('jvmZeroBootstrap');runtime=runtime if type(runtime) is dict else {}
    need(all(exact_int(runtime.get(k),0) for k in ['code','createReturnCode','destroyCode']),'VM creation, validation or destruction failed')
    need(all(runtime.get(k) is True for k in ['attempted','createReturned','vmPresent','envPresent','jniVmCreated','javaExecuted','destroyAttempted','destroyReturned']),'VM lifecycle incomplete')
    need(exact_int(runtime.get('runtimeStage'),10),'runtime gate sequence incomplete')
    limits=boot.get('runtimeLimits');limits=limits if type(limits) is dict else {}
    need(exact_int(limits.get('code'),0) and exact_int(limits.get('maxRamBytes'),2147483648) and exact_int(limits.get('maxHeapBytes'),67108864) and limits.get('maxRamExplicit') is True and limits.get('maxHeapExplicit') is True,'explicit standalone memory policy invalid')
    output=boot.get('vmOutput');output=output if type(output) is dict else {}
    need(exact_int(output.get('code'),0) and natural(output.get('bytes')) and output.get('bytes',262145)<=262144 and exact_int(output.get('droppedMessages'),0),'VM output incomplete or malformed')
    need(bundle.get('vmOutputFilePresent') is True and natural(bundle.get('vmOutputBytes')) and output.get('bytes')==bundle.get('vmOutputBytes'),'VM output raw bytes missing or mismatched')
    clock=boot.get('nativeWallClock');clock=clock if type(clock) is dict else {}
    stamps=[clock.get(k) for k in ['createStartNs','createEndNs','validationStartNs','validationEndNs','destroyStartNs','destroyEndNs']]
    need(exact_int(clock.get('code'),0) and all(natural(x) and x>0 for x in stamps) and all(a<=b for a,b in zip(stamps,stamps[1:])),'native lifecycle clock missing or unordered')

    summary=bundle.get('summary');summary=summary if type(summary) is dict else {}
    identity(summary,'summary')
    need(summary.get('status')=='standalone_c1_worker_returned' and exact_int(summary.get('code'),0) and summary.get('workerCreated') is True and summary.get('workerJoined') is True,'worker did not complete successfully')
    trace=bundle.get('trace');trace=trace if type(trace) is list else []
    identity(trace[0] if trace else None,'trace header')
    need(all(type(x) is dict for x in trace),'trace record is not an object')
    trace=[x for x in trace if type(x) is dict]
    need(sum('appVersion' in x or 'buildId' in x or 'runId' in x for x in trace)==1,'duplicate trace identity')
    gates=[x.get('javaStage') for x in trace if type(x.get('javaStage')) is str and x['javaStage'].startswith('Zero runtime gate ')]
    need(gates==['Zero runtime gate '+str(i) for i in range(1,11)],'trace runtime gates missing, duplicated or unordered')
    joins=[(i,x) for i,x in enumerate(trace) if x.get('operation')=='worker-joined']
    exits=[(i,x) for i,x in enumerate(trace) if x.get('operation')=='shell-exit-request']
    need(len(joins)==1 and exact_int(joins[0][1].get('code'),0),'worker join trace failed or duplicated')
    need(len(exits)==1 and exact_int(exits[0][1].get('code'),0) and exits[0][0]==len(trace)-1,'shell exit missing, failed, duplicated or nonfinal')
    if len(joins)==len(exits)==1:need(joins[0][0]<exits[0][0],'exit precedes worker join')
    lifecycle=['Zero JNI_CreateJavaVM returned','C1 expanded staged validation begin','C1 expanded staged validation finished','Zero DestroyJavaVM begin','Zero DestroyJavaVM returned']
    positions=[]
    for event in lifecycle:
        found=[i for i,x in enumerate(trace) if x.get('javaStage')==event]
        need(len(found)==1,'missing or duplicate lifecycle event '+event)
        if len(found)==1:positions.append(found[0])
    if len(positions)==len(lifecycle):
        gate_positions=[i for i,x in enumerate(trace) if type(x.get('javaStage')) is str and x['javaStage'].startswith('Zero runtime gate ')]
        need(positions==sorted(positions) and bool(gate_positions) and gate_positions[-1]<positions[0] and (not joins or positions[-1]<joins[0][0]),'VM lifecycle trace order invalid')

    records=bundle.get('validation');records=records if type(records) is list else []
    header_ok=identity(records[0] if records else None,'validation header')
    need(all(type(x) is dict for x in records),'validation record is not an object')
    typed=[x for x in records if type(x) is dict]
    need(sum('appVersion' in x or 'buildId' in x or 'runId' in x for x in typed)==1,'duplicate validation identity')
    for row in typed:
        if 'hostReference' in row:need(row['hostReference'] is False,'host reference output cannot prove target execution')
    selected=[x for x in typed if type(x.get('probe')) is str and x['probe'] in KNOWN]
    expected_order=[]
    for index in range(7):
        expected_order.extend([('C1_expanded_phase','begin',index),('C1_expanded_phase','result',index)])
        if index==4:expected_order.append(('C1_gc_barrier',None,None))
        if index==5:expected_order.append(('C1_concurrent_gc',None,None))
        if index==6:expected_order.append(('C1_paired_loop_timing',None,None))
    expected_order.append(('C1_expanded_summary',None,None))
    actual_order=[(x.get('probe'),x.get('event') if x.get('probe')=='C1_expanded_phase' else None,x.get('index') if x.get('probe')=='C1_expanded_phase' else None) for x in selected]
    need(actual_order==expected_order,'critical records missing, duplicated or out of order')
    progress=[];previous_gc=None;previous_native=None
    for index,name in enumerate(PHASES):
        phase_rows=[x for x in selected if x.get('probe')=='C1_expanded_phase' and exact_int(x.get('index'),index)]
        begin=[x for x in phase_rows if x.get('event')=='begin'];results=[x for x in phase_rows if x.get('event')=='result']
        need(len(begin)==len(results)==1,'phase '+name+' begin/result missing or duplicated')
        for row in phase_rows:need(type(row.get('phase')) is str and row.get('phase')==name,'phase name/index mismatch '+name)
        if len(results)!=1:
            progress.append(dict(phase=name,beginObserved=bool(begin),resultObserved=False));continue
        row=results[0];before=len(errors)
        need(exact_int(row.get('code'),0) and exact_int(row.get('result'),RESULTS[index]) and row.get('exception') is False,'phase '+name+' failed or malformed')
        need(exact_int(row.get('checks'),CHECKS[index]) and exact_int(row.get('checksAfterCompilation'),AFTER_CHECKS[index]),'phase '+name+' check count mismatch')
        statuses=row.get('methodStatuses')
        need(type(statuses) is list and len(statuses)==len(METHODS[index]),'phase '+name+' status coverage missing')
        if type(statuses) is list and len(statuses)==len(METHODS[index]):
            for status,(method_id,value) in zip(statuses,METHODS[index]):
                need(type(status) is dict and exact_int(status.get('id'),method_id) and exact_int(status.get('status'),value),'phase '+name+' compiled/interpreted method status mismatch')
        gb,ga=row.get('gcCollectionsBefore'),row.get('gcCollectionsAfter');nb,na=row.get('nativeCallsBefore'),row.get('nativeCallsAfter')
        good_gc=natural(gb) and natural(ga) and ga>=gb
        good_native=natural(nb) and natural(na) and na>=nb
        need(good_gc,'phase '+name+' GC counters invalid')
        need(good_native,'phase '+name+' native counters invalid')
        if good_gc:
            if previous_gc is not None:need(gb>=previous_gc,'GC counter regressed between phases')
            previous_gc=ga
        if good_native:
            if previous_native is not None:need(nb>=previous_native,'native counter regressed between phases')
            previous_native=na
        if index in (4,5):need(good_gc and ga>gb,'phase '+name+' has no actual GC delta')
        if index in (3,4,5):need(good_native and na>nb,'phase '+name+' has no native transition progress')
        thread_count=row.get('nativeThreadCount')
        minimum_threads=0 if index<3 else 1 if index<5 else 3
        need(integer(thread_count) and minimum_threads<=thread_count<=8,'phase '+name+' native thread evidence missing')
        progress.append(dict(phase=name,beginObserved=bool(begin),resultObserved=True,result=row.get('result'),checks=row.get('checks'),verified=len(errors)==before))

    def unique(probe):
        rows=[x for x in selected if x.get('probe')==probe]
        need(len(rows)==1,probe+' missing or duplicated')
        return rows[0] if len(rows)==1 else {}
    barrier=unique('C1_gc_barrier')
    need(exact_int(barrier.get('code'),0),'minor-GC barrier record failed')
    need(exact_int(barrier.get('ownerOld'),1) and exact_int(barrier.get('storedValueYoung'),1),'old-owner/young-value barrier precondition missing')
    yb,ya=barrier.get('youngBefore'),barrier.get('youngAfter');pressure=barrier.get('pressureBytes')
    need(natural(yb) and natural(ya) and ya>yb and integer(pressure) and 0<pressure<=33554432,'actual minor-GC barrier evidence missing')
    concurrent=unique('C1_concurrent_gc')
    need(exact_int(concurrent.get('code'),0),'concurrent-GC record failed')
    gb,ga=concurrent.get('gcBefore'),concurrent.get('gcAfter')
    need(natural(gb) and natural(ga) and ga>gb,'concurrent GC counter delta missing')
    for worker in (0,1):
        before,after=concurrent.get('workerBefore'+str(worker)),concurrent.get('workerAfter'+str(worker))
        need(natural(before) and before>0 and natural(after) and after>before,'worker '+str(worker)+' made no observed progress across GC')
    timing=unique('C1_paired_loop_timing')
    need(exact_int(timing.get('code'),0),'paired-loop record failed')
    need(exact_int(timing.get('iterations'),65536) and exact_int(timing.get('rounds'),5) and exact_int(timing.get('checksum'),531600759969),'paired-loop workload/checksum mismatch')
    need(timing.get('identicalWorkloadBytecode') is True and exact_int(timing.get('outerLoopMethodStatus'),31) and exact_int(timing.get('interpretedLoopMethodStatus'),1) and timing.get('gameplayImprovementClaimed') is False,'paired-loop compiler/interpreter distinction invalid')
    for prefix in ('compiled','interpreted'):
        total,small,large=timing.get(prefix+'Ns'),timing.get(prefix+'MinNs'),timing.get(prefix+'MaxNs')
        need(all(positive(x) for x in [total,small,large]) and small<=large and small*5<=total<=large*5,'paired-loop '+prefix+' timing invalid')
    final=unique('C1_expanded_summary')
    need(all(exact_int(final.get(k),v) for k,v in dict(code=0,expectedStages=7,completedStages=7,expectedMethodCount=15,beforeCaseMethodMask=32767,afterMethodMask=32767).items()),'final stage/method coverage mismatch')
    need('failedStage' in final and final['failedStage'] is None and final.get('exception') is False,'summary contains failure or lacks completion fields')
    need(integer(final.get('nativeThreadCount')) and 3<=final['nativeThreadCount']<=8,'final native thread count invalid')
    compiled=header_ok and not errors
    ratio=None
    if not errors and positive(timing.get('compiledNs')) and positive(timing.get('interpretedNs')):ratio=timing['interpretedNs']/timing['compiledNs']
    return dict(suiteVerified=not errors,compiledMethodsVerified=compiled,errors=errors,stageProgress=progress,pairedSameVmInterpretedToCompiledRatio=ratio,zeroComparisonClaimed=False,minecraftPerformanceMeasured=False,compiledPollingPageFaultBranchProven=False)
