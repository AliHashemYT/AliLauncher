"""Negative-only156 reader checks using real154/host-game records as inputs."""
from pathlib import Path
import copy,hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/minecraft-console-reader-reference-1.63.json';assert not target.exists()
    spec=importlib.util.spec_from_file_location('game156_negative_reader',HERE/'record.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    baselinepath=ROOT/'artifacts/gpu-window-console-1.54-success.json';baseline=json.loads(baselinepath.read_text())['summary']
    hostpath=ROOT/'artifacts/minecraft-real-native-session-reference-v1.json';host=json.loads(hostpath.read_text())['observed'];checks=0
    assert m.previous_groups_verified(baseline);checks+=1
    assert not m.game_verified(host);checks+=1
    for name in ['javaManagement','javaXml','javaSelector','javaTcp','javaOptions','javaAudioFormat','javaZipfs','javaMinecraftEntry','javaEc','minecraftLibraries','minecraftSupport','nioFilesystem','javaTls','networkPrerequisites','javaWindow','javaStb','javaAudio']:
        for bad in [None,{},dict(baseline[name],code=1)]:
            row=copy.deepcopy(baseline);row[name]=bad
            try:accepted=m.previous_groups_verified(row)
            except (ValueError,KeyError,TypeError,AttributeError):accepted=False
            assert not accepted,(name,bad);checks+=1
    for name in ('javaManagement','javaXml','javaSelector','javaTcp','javaOptions','javaAudioFormat','javaZipfs','javaMinecraftEntry','javaEc','minecraftLibraries','minecraftSupport','nioFilesystem','javaTls'):
        for field in ('code','result' if name!='nioFilesystem' else 'mask'):
            row=copy.deepcopy(baseline);row[name][field]=False;assert not m.previous_groups_verified(row);checks+=1
        for field in ('invoked','returned','localFramePushed','localFramePopped'):
            row=copy.deepcopy(baseline);row[name][field]=False;assert not m.previous_groups_verified(row);checks+=1
    for key in list(host):
        row=dict(host);row.pop(key);assert not m.game_verified(row);checks+=1
    for value in (b'{"code":0,"code":0}',b'{"x":NaN}',b'{"x":Infinity}'):
        try:m.strict(value)
        except ValueError:checks+=1
        else:raise AssertionError('Malformed JSON accepted')
    # Real target filenames are fixtures; malformed escapes must not hide a run.
    text=(HERE/'record.py').read_text();import ast,re
    tree=ast.parse(text);pattern=None
    for node in ast.walk(tree):
        if isinstance(node,ast.Assign) and any(isinstance(target,ast.Name) and target.id=='pattern' for target in node.targets):pattern=re.compile(ast.literal_eval(node.value.args[0]))
    assert pattern is not None
    for suffix in ('trace.jsonl','summary.json','fault.json','driver.log','minecraft-exit.json','minecraft.log','memory.jsonl'):assert pattern.fullmatch('v163-2115413-'+suffix);checks+=1
    for name in ('../v163-1-trace.jsonl','v155-2115413-trace.jsonl','v163-2115413-traceXjsonl','v163-2115413-trace\\jsonl'):assert not pattern.fullmatch(name);checks+=1
    # Actual host production-glue snapshots may prove its host policy, never
    # Orbis hardware. Reuse that snapshot for schema/failure mutations only.
    gluepath=ROOT/'artifacts/minecraft-direct-glue-reference-v1.json';glue=json.loads(gluepath.read_text())
    def snapshots(value):
        if isinstance(value,dict):
            if 'auditCode' in value and 'auditBytes' in value:yield value
            for v in value.values():yield from snapshots(v)
        elif isinstance(value,list):
            for v in value:yield from snapshots(v)
    actuals=list(snapshots(glue))
    # Load JSON lines emitted by the compiled real glue, if nested as raw text.
    for cmd in glue.get('commands',[]):
        if 'execute' in str(cmd):
            path=Path(cmd['log']['path'])
            for line in path.read_text().splitlines():
                try:actuals+=list(snapshots(json.loads(line)))
                except ValueError:pass
    for bad in (None,{},host,baseline):assert not m.direct_verified(bad);checks+=1
    for item in actuals:
        for key in m.DIRECT_FIELDS:
            row=dict(item);row.pop(key,None);assert not m.direct_verified(row);checks+=1
        for key in ('auditCode','auditBytes','quarantinedRegions','firstNativeError'):
            row=dict(item);row[key]=False;assert not m.direct_verified(row);checks+=1
    # Actual host JNI wrapper results verify typed socket outcomes, not hardware.
    socketpath=ROOT/'artifacts/minecraft-socket-session-reference-v1.json';socket=json.loads(socketpath.read_text())
    for case in socket['cases']:
        assert m.socket_verified(case['result']['javaSocket'])==(case['name']=='success');checks+=1
    good=socket['cases'][0]['result']['javaSocket']
    for field in list(good):
        bad=dict(good);bad.pop(field);assert not m.socket_verified(bad);checks+=1
    for field in ('code','result','invoked','returned','localFramePushed','localFramePopped'):
        bad=dict(good);bad[field]=False;assert not m.socket_verified(bad);checks+=1
    for value,expected in [(None,False),({},False),(dict(calls=1,restored=1,mismatches=0),True),(dict(calls=True,restored=1,mismatches=0),False),(dict(calls=1,restored=0,mismatches=1),False),(dict(calls=2,restored=2,mismatches=0),False)]:
        assert m.callback_verified(value)==expected;checks+=1
    assert pattern.fullmatch('v163-2121076-pregame.json');checks+=1
    durabilitypath=ROOT/'artifacts/minecraft-durability-session-reference-v1.json';durability=json.loads(durabilitypath.read_text())
    for case in durability['cases']:
        assert m.durability_verified(case['result']['javaDurability'])==(case['name']=='success');checks+=1
    good=durability['cases'][0]['result']['javaDurability']
    for key in good:
        row=dict(good);row.pop(key);assert not m.durability_verified(row);checks+=1
        row=dict(good);row[key]=False;assert not m.durability_verified(row);checks+=1
    for row in (None,{},dict(good,extra=1),dict(good,code=True),dict(good,result=38)):
        assert not m.durability_verified(row);checks+=1
    for value in (None,{},host,baseline):
        assert not m.interactive_verified(value,host);checks+=1
    assert not m.interactive_verified(dict(mode='interactive',automaticMenuExit=True),host);checks+=1
    fromcopy=json.loads((ROOT/'artifacts/minecraft-title-milestone-1.61.json').read_text())
    received=json.loads(Path(fromcopy['receipt']['path']).read_text());actual=next(row['minecraftStartup'] for row in received['runs'] if row['record']=='minecraft-exit.json')
    # Synthetic schema fixture only: never accepted as hardware/title evidence.
    schema=dict(mode='interactive',automaticMenuExit=False,gameplayDeadlineEnabled=False,renderLoopObserved=True,frameCompletions=120,firstFrameMs=1,firstTitleMs=2,worldAndPlayerObserved=False,worldClearedObserved=False,keyEvents=0,mouseEvents=0,scrollEvents=0,videoOutAckInference=False)
    state=dict(actual,code=0)
    assert m.interactive_verified(schema,state);checks+=1
    for key in schema:
        row=dict(schema);row.pop(key);assert not m.interactive_verified(row,state);checks+=1
        row=dict(schema);row[key]=None;assert not m.interactive_verified(row,state);checks+=1
    for key in state:
        row=dict(state);row.pop(key);assert not m.interactive_verified(schema,row);checks+=1
    for key in ('code','preflightFiles','expectedPreflightFiles','phase','vmExitCode','submitted','videoOpened','videoClosed','videoErrors'):
        row=dict(state);row[key]=False;assert not m.interactive_verified(schema,row);checks+=1
    good=dict(code=0,result=57,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='')
    assert m.world_io_verified(good);checks+=1
    for key in good:
        row=dict(good);del row[key];assert not m.world_io_verified(row);checks+=1
        for bad in (None,False,{},'bad'):
            row=dict(good);row[key]=bad;assert not m.world_io_verified(row);checks+=1
    assert not m.world_io_verified(dict(good,result=56));checks+=1
    result=dict(schema=1,status='negative_only_game_console_reader_reference_passed',validator=binding(HERE/'record.py'),source=binding(__file__),baseline=binding(baselinepath),directGlueReference=binding(gluepath),directHostSnapshotsExamined=len(actuals),
        actualHostNativeReference=binding(hostpath),checks=checks,actualPriorGroupsAccepted=True,actualHostTitleRejectedAsNative=True,
        completeNativePositiveConstructed=False,hardwarePositiveAccepted=False,realFtpUsed=False,consoleTested=False,nativePlay=False)
    target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(report=str(target),checks=checks)))
if __name__=='__main__':main()
