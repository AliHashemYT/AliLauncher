"""Synthetic local fixtures only. No console results, FTP, or target execution."""
from pathlib import Path
from copy import deepcopy
from datetime import datetime,timezone
import hashlib,io,json,unittest
from evidence import PHASES,RESULTS,CHECKS,AFTER_CHECKS,METHODS,evaluate_bundle,strict_json_loads
from collect import decode_record

ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
EVALUATIONS=0

def evaluate(value):
    global EVALUATIONS
    EVALUATIONS+=1
    return evaluate_bundle(value)

def fixture():
    identity=dict(appVersion='1.67',buildId='synthetic-fixture-not-a-console-build',runId='1')
    cache=dict(**identity,probe='isolated_C1_codecache_policy',code=0,protectCode=0,restoreCode=0,releaseCode=0,bytes=16777216,queryCodes=[0,0],observedModes=[7,7],canaries=True,containsQueriedPages=True,javaHeapExecutable=False)
    runtime=dict(code=0,attempted=True,createReturned=True,createReturnCode=0,vmPresent=True,envPresent=True,jniVmCreated=True,javaExecuted=True,destroyAttempted=True,destroyReturned=True,destroyCode=0,runtimeStage=10)
    boot=dict(**identity,standaloneC1Code=0,jvmZeroBootstrap=runtime,runtimeLimits=dict(code=0,maxRamBytes=2147483648,maxHeapBytes=67108864,maxRamExplicit=True,maxHeapExplicit=True),vmOutput=dict(code=0,bytes=91,droppedMessages=0),nativeWallClock=dict(code=0,createStartNs=10,createEndNs=20,validationStartNs=21,validationEndNs=30,destroyStartNs=31,destroyEndNs=40))
    summary=dict(**identity,status='standalone_c1_worker_returned',code=0,workerCreated=True,workerJoined=True)
    trace=[dict(identity)]+[dict(javaStage='Zero runtime gate '+str(i)) for i in range(1,11)]
    trace += [dict(javaStage=x) for x in ['Zero JNI_CreateJavaVM returned','C1 expanded staged validation begin','C1 expanded staged validation finished','Zero DestroyJavaVM begin','Zero DestroyJavaVM returned']]
    trace += [dict(operation='worker-joined',code=0),dict(operation='shell-exit-request',code=0)]
    records=[dict(identity)];gc=native=0
    for i,name in enumerate(PHASES):
        records.append(dict(probe='C1_expanded_phase',event='begin',index=i,phase=name))
        gb=gc;nb=native
        if i==4:gc+=2
        if i==5:gc+=1
        if i in (3,4,5):native+=100
        records.append(dict(probe='C1_expanded_phase',event='result',index=i,phase=name,code=0,result=RESULTS[i],checks=CHECKS[i],checksAfterCompilation=AFTER_CHECKS[i],exception=False,gcCollectionsBefore=gb,gcCollectionsAfter=gc,nativeCallsBefore=nb,nativeCallsAfter=native,nativeThreadCount=3 if i>=5 else 1 if i>=3 else 0,methodStatuses=[dict(id=m,status=s) for m,s in METHODS[i]]))
        if i==4:records.append(dict(probe='C1_gc_barrier',code=0,ownerOld=1,storedValueYoung=1,youngBefore=0,youngAfter=1,pressureBytes=131072))
        if i==5:records.append(dict(probe='C1_concurrent_gc',code=0,gcBefore=2,gcAfter=3,workerBefore0=1,workerBefore1=2,workerAfter0=3,workerAfter1=4))
        if i==6:records.append(dict(probe='C1_paired_loop_timing',code=0,iterations=65536,rounds=5,checksum=531600759969,compiledNs=5000,interpretedNs=10000,compiledMinNs=800,compiledMaxNs=1200,interpretedMinNs=1800,interpretedMaxNs=2200,identicalWorkloadBytecode=True,outerLoopMethodStatus=31,interpretedLoopMethodStatus=1,gameplayImprovementClaimed=False))
    records.append(dict(probe='C1_expanded_summary',code=0,expectedStages=7,completedStages=7,expectedMethodCount=15,beforeCaseMethodMask=32767,afterMethodMask=32767,failedStage=None,exception=False,nativeThreadCount=3))
    return dict(expectedIdentity=identity,codecache=cache,bootstrap=boot,summary=summary,trace=trace,validation=records,collectionErrors=[],stableReads=True,faultFilePresent=True,faultBytes=0,fatalBytes=0,vmOutputFilePresent=True,vmOutputBytes=91)

def leaves(value,path=()):
    if type(value) is dict:
        for key,item in value.items():yield from leaves(item,path+(key,))
    elif type(value) is list:
        for index,item in enumerate(value):yield from leaves(item,path+(index,))
    else:yield path,value

def set_path(value,path,new):
    for key in path[:-1]:value=value[key]
    value[path[-1]]=new

class EvidenceTests(unittest.TestCase):
    def assert_rejects(self,bundle):
        result=evaluate(bundle)
        self.assertIs(result['suiteVerified'],False)
        self.assertIs(result['compiledMethodsVerified'],False)
        self.assertTrue(result['errors'])

    def test_complete_and_unknown_extras(self):
        positive=fixture();r=evaluate(positive);self.assertIs(r['suiteVerified'],True);self.assertEqual(r['pairedSameVmInterpretedToCompiledRatio'],2.0)
        extra=dict(probe='opaque_extra',opaque={'uninterpreted':[1,True,None]});positive['validation'].insert(3,extra)
        self.assertTrue(evaluate(positive)['suiteVerified']);self.assertEqual(positive['validation'][3],extra)
        positive['validation'].insert(2,dict(probe=['opaque'],future=True))
        self.assertTrue(evaluate(positive)['suiteVerified'])

    def test_all_missing_fields(self):
        original=fixture()
        for path,_ in leaves(original):
            # Expected identity is independently supplied; deliberately missing
            # optional unknown keys are exercised by the extras test.
            with self.subTest(path=path):
                bundle=deepcopy(original);parent=bundle
                for key in path[:-1]:parent=parent[key]
                if type(parent) is list:continue
                del parent[path[-1]]
                self.assert_rejects(bundle)

    def test_bool_for_each_integer(self):
        original=fixture()
        for path,value in leaves(original):
            if type(value) is not int:continue
            for corrupt in [False,True]:
                with self.subTest(path=path,bad=corrupt):
                    bundle=deepcopy(original);set_path(bundle,path,corrupt);self.assert_rejects(bundle)

    def test_known_scalar_corruption(self):
        original=fixture()
        for path,value in leaves(original):
            for corrupt in [None,'0',{},[],False,True,-1,2**63]:
                if type(corrupt) is type(value) and corrupt==value:continue
                # A different positive timestamp/count may remain valid. This
                # test uses only corruptions universally outside our contract.
                if path==('expectedIdentity','buildId') and type(corrupt) is str:continue
                if path==('expectedIdentity','runId') and type(corrupt) is str:continue
                with self.subTest(path=path,bad=repr(corrupt)):
                    bundle=deepcopy(original);set_path(bundle,path,corrupt);self.assert_rejects(bundle)

    def test_each_record_missing_duplicated_or_reordered(self):
        original=fixture()
        for field in ['validation','trace']:
            for i in range(len(original[field])):
                with self.subTest(field=field,index=i,action='missing'):
                    bundle=deepcopy(original);del bundle[field][i];self.assert_rejects(bundle)
                with self.subTest(field=field,index=i,action='duplicate'):
                    bundle=deepcopy(original);bundle[field].insert(i,deepcopy(bundle[field][i]));self.assert_rejects(bundle)
                if i+1<len(original[field]):
                    with self.subTest(field=field,index=i,action='swap'):
                        bundle=deepcopy(original);bundle[field][i],bundle[field][i+1]=bundle[field][i+1],bundle[field][i];self.assert_rejects(bundle)

    def test_host_wrong_methods_gc_and_workers(self):
        for stage in range(7):
            bundle=fixture();row=next(x for x in bundle['validation'] if x.get('probe')=='C1_expanded_phase' and x.get('index')==stage and x.get('event')=='result')
            for i in range(len(row['methodStatuses'])):
                bad=deepcopy(bundle);r=next(x for x in bad['validation'] if x.get('probe')=='C1_expanded_phase' and x.get('index')==stage and x.get('event')=='result');r['methodStatuses'][i]['status']=1 if stage!=6 or i!=1 else 31;self.assert_rejects(bad)
            row['hostReference']=True;self.assert_rejects(bundle)
        for phase in [4,5]:
            bundle=fixture();row=next(x for x in bundle['validation'] if x.get('probe')=='C1_expanded_phase' and x.get('index')==phase and x.get('event')=='result');row['gcCollectionsAfter']=row['gcCollectionsBefore'];self.assert_rejects(bundle)
        for field in ['beforeCaseMethodMask','afterMethodMask']:
            bundle=fixture();bundle['validation'][-1][field]=0;self.assert_rejects(bundle)
        bundle=fixture();gc=next(x for x in bundle['validation'] if x.get('probe')=='C1_gc_barrier');gc['youngAfter']=gc['youngBefore'];self.assert_rejects(bundle)
        for worker in [0,1]:
            bundle=fixture();gc=next(x for x in bundle['validation'] if x.get('probe')=='C1_concurrent_gc');gc['workerAfter'+str(worker)]=gc['workerBefore'+str(worker)];self.assert_rejects(bundle)

    def test_timing_comparison_is_not_required_to_be_fast(self):
        bundle=fixture();timing=next(x for x in bundle['validation'] if x.get('probe')=='C1_paired_loop_timing')
        timing.update(compiledNs=20000,compiledMinNs=3800,compiledMaxNs=4200)
        result=evaluate(bundle);self.assertTrue(result['suiteVerified']);self.assertEqual(result['pairedSameVmInterpretedToCompiledRatio'],0.5)
        for field in ['compiledNs','interpretedNs','compiledMinNs','compiledMaxNs','interpretedMinNs','interpretedMaxNs']:
            for corrupt in [0,-1,180_000_000_000,2**63]:
                bad=deepcopy(bundle);next(x for x in bad['validation'] if x.get('probe')=='C1_paired_loop_timing')[field]=corrupt;self.assert_rejects(bad)

    def test_parser_and_partial_records(self):
        for text in ['{"x":1,"x":2}','{"nested":{"x":1,"x":2}}','{"x":NaN}','{"x":Infinity}']:
            with self.assertRaises(ValueError):strict_json_loads(text)
        self.assertEqual(strict_json_loads('{"extra":[1,true,null]}'),{'extra':[1,True,None]})
        for data,jsonl in [(b'{',False),(b'{"x":1}\n{',True),(b'\xff',True),(b'[]',False),(b'[1]\n',True),(b'{"x":1,"x":2}',False)]:
            errors=[];decode_record(data,'fixture',jsonl,errors);self.assertTrue(errors)
        for field,value in [('stableReads',False),('collectionErrors',['partial read']),('faultFilePresent',False),('faultBytes',1),('fatalBytes',1),('vmOutputFilePresent',False),('vmOutputBytes',90)]:
            bad=fixture();bad[field]=value;self.assert_rejects(bad)
        for malformed in [None,False,True,0,'',[],[{}]]:self.assert_rejects(malformed)

def main():
    stream=io.StringIO();suite=unittest.defaultTestLoader.loadTestsFromTestCase(EvidenceTests);result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    print(stream.getvalue())
    if not result.wasSuccessful():raise SystemExit(1)
    def bind(p):
        p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
    target=ROOT/'artifacts/c1-reader-reference-1.67-v1.json';assert not target.exists()
    target.write_text(json.dumps(dict(schema=1,status='expanded_C1_strict_reader_local_fixture_tests_passed',createdUtc=datetime.now(timezone.utc).isoformat(),tests=result.testsRun,evaluations=EVALUATIONS,output=stream.getvalue(),sources=[bind(HERE/name) for name in ['collect.py','collect-v2.py','evidence.py','test_evidence.py']],syntheticFixturesOnly=True,ftpOpened=False,ps4ExecutionClaimed=False,comparisonScope='Identical bytecode loops in the same x86/C1 VM; no Zero or Minecraft performance result.'),indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(report=str(target),tests=result.testsRun,evaluations=EVALUATIONS)))

if __name__=='__main__':main()
