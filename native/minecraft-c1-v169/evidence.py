"""Read real game C1 evidence without inventing a standalone VM lifecycle."""
from pathlib import Path
import importlib.util,math
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('preserved_v168_rules',ROOT/'native/c1-session-v168/evidence.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous)
strict=previous.strict_json_loads
# Reuse exactly the tested seven-phase semantic rules, including the v8 young
# GC/no-full-GC-masking and thread identity extensions. The game intentionally
# keeps its VM alive, so standalone shutdown predicates must not be fabricated.
text=previous._text.replace(previous._marker,previous._extra+previous._marker)
start=text.index("    records=bundle.get('validation')")
end=text.index('    compiled=header_ok and not errors',start)
head='''def suite(records,expected):
    errors=[]
    expected_ok=type(expected)is dict and expected.get('appVersion')=='1.69' and all(type(expected.get(k))is str and expected[k]for k in ('appVersion','buildId','runId'))
    def need(condition,message):
        if not condition:errors.append(message)
        return bool(condition)
    def identity(obj,label):
        return need(type(obj)is dict and expected_ok and all(type(obj.get(k))is str and obj.get(k)==expected[k]for k in ('appVersion','buildId','runId')),label+' identity mismatch or missing')
    bundle={'validation':records}
'''
namespace=dict(previous.__dict__)
exec(compile(head+text[start:end]+"    return dict(suiteVerified=header_ok and not errors,errors=errors)\n",__file__,'exec'),namespace)
suite=namespace['suite']

def game_sample(row):
    if type(row)is not dict:return False
    ints=('methodStatus','osrMethodStatus','osrEntryBci','nmethodCount','codeCacheCommittedBytes','codeCacheFreeBytes','codeCacheMaximumBytes','compilations','bailouts','osrCompilations','compilerStops','compilerAccumulatedMsApproximate')
    if any(type(row.get(k))is not int for k in ints):return False
    if row.get('source')!='actual_HotSpot_metadata'or row.get('method')!='enn.f(Z)V'or row.get('countersAreApproximate')is not True:return False
    if row.get('actualGameMethodCompiledByC1')is not True:return False
    if not(row['methodStatus']==31 or(row['osrMethodStatus']==31 and row['osrEntryBci']>=0)):return False
    return row['nmethodCount']>0 and row['compilations']>0 and 0<=row['codeCacheFreeBytes']<=row['codeCacheMaximumBytes'] and 0<row['codeCacheCommittedBytes']<=row['codeCacheMaximumBytes']==67108864

def evaluate(raw,delivery,run):
    prefix='v169-'+run;expected=dict(appVersion='1.69',buildId=delivery['buildId'],runId=run);errors=[]
    def parse(suffix,lines=False):
        data=raw.get(prefix+'-'+suffix)
        if data is None:return []if lines else None
        try:return [strict(l)for l in data.splitlines()if l.strip()]if lines else strict(data)
        except (ValueError,UnicodeError)as e:errors.append(suffix+': '+str(e));return []if lines else None
    trace=parse('trace.jsonl',True);validation=parse('c1-validation.jsonl',True);metrics=parse('telemetry.jsonl',True)
    def identity(value):return type(value)is dict and all(type(value.get(k))is str and value[k]==v for k,v in expected.items())
    if not trace or not identity(trace[0]):errors.append('trace identity invalid')
    results={}
    for name in ('pregame.json','summary.json','minecraft-exit.json'):
        value=parse(name)
        if value is not None:
            if not identity(value):errors.append(name+' identity invalid')
            results[name]=value
    cache=parse('codecache.json')
    def pair(row,key,value):
        items=row.get(key)
        return type(items)is list and len(items)==2 and all(type(x)is int and x==value for x in items)
    cache_ok=identity(cache)and all(type(cache.get(k))is int and cache[k]==0 for k in ('code','protectCode','restoreCode','releaseCode'))and type(cache.get('bytes'))is int and cache['bytes']==67108864 and pair(cache,'queryCodes',0)and pair(cache,'observedModes',7)and cache.get('canaries')is True and cache.get('containsQueriedPages')is True and cache.get('javaHeapExecutable')is False
    preflight=suite(validation,expected)
    log=raw.get(prefix+'-minecraft.log',b'').decode('utf-8',errors='replace');samples=[];phases=[]
    for line in log.splitlines():
        for label,values in [('REAL_MINECRAFT_C1 ',samples),('REAL_MINECRAFT_PHASE ',phases)]:
            if line.startswith(label):
                try:values.append(strict(line[len(label):]))
                except ValueError:errors.append('malformed '+label)
    title='REAL_MINECRAFT actual_title_first_seen_no_loading_overlay'in log
    world='REAL_MINECRAFT actual_client_world_and_player_present'in log
    # Old per-group validators remain scoped to their own exact results.
    v=ROOT/'native/gpu/window-delivery-v163/record.py';s=importlib.util.spec_from_file_location('original_game_prerequisites',v);p=importlib.util.module_from_spec(s);s.loader.exec_module(p)
    pre=results.get('pregame.json',{});prior=p.previous_groups_verified(pre)and p.socket_verified(pre.get('javaSocket'))and p.durability_verified(pre.get('javaDurability'))and p.world_io_verified(pre.get('javaWorldIo'))
    exitrow=results.get('minecraft-exit.json',{});normal=identity(exitrow)and type(exitrow.get('requestedExitCode'))is int and exitrow['requestedExitCode']==0 and exitrow.get('status')=='actual_jvm_exit_hook'and bool(trace)and trace[-1]==dict(operation='shell-exit-request',stage=6,code=0)and 'Stopping!'in log
    fatal=raw.get('hs_err_gpu1.69.log',b'');associated=bool(fatal)and('v169-'+delivery['buildId']+'-'+run+'-class-load.log').encode()in fatal
    fault=raw.get(prefix+'-fault.json');safe=fault==b''and not associated
    bound=not errors and safe
    return dict(errors=errors,expandedSuiteVerified=preflight['suiteVerified']and bound,expandedSuiteErrors=preflight['errors'],codeCachePolicyVerified=cache_ok,previousGamePrerequisitesVerified=prior,actualGameC1MethodObserved=bound and any(game_sample(s)for s in samples),gameC1Samples=samples,phases=phases,telemetry=metrics,titleObserved=title and bound,worldAndPlayerObserved=world and bound,normalExitEvidence=normal and bound,faultFilePresent=fault is not None,faultBytes=len(fault or b''),associatedFatalError=associated,records=results,gameLogTail=log.splitlines()[-100:],minecraftSpeedupClaimed=False,playableWorldCertified=False,scope='Native frame intervals and actual loaded game C1 metadata. World presence alone does not establish controls, save/reload, playable FPS or a performance improvement. Missing, changing or partial records remain incomplete.')
