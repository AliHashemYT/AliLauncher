"""Retain original162 reader; add strict interactive schema and negative tests."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];folder=ROOT/'native/gpu/window-delivery-v162'
t=(folder/'record.py').read_text();start=t.index('def interactive_verified(');end=t.index('def callback_verified',start)
replacement='''def interactive_verified(value,game):
    fields={'mode','automaticMenuExit','gameplayDeadlineEnabled','renderLoopObserved','frameCompletions','firstFrameMs','firstTitleMs','worldAndPlayerObserved','worldClearedObserved','keyEvents','mouseEvents','scrollEvents','videoOutAckInference'}
    flags={'automaticMenuExit','gameplayDeadlineEnabled','renderLoopObserved','worldAndPlayerObserved','worldClearedObserved','videoOutAckInference'}
    if type(value) is not dict or set(value)!=fields or value['mode']!='interactive':return False
    if any(type(value[k]) is not bool for k in flags):return False
    if any(type(value[k]) is not int or value[k]<0 for k in fields-flags-{'mode'}):return False
    if value['automaticMenuExit'] or value['gameplayDeadlineEnabled'] or value['videoOutAckInference'] or not value['renderLoopObserved'] or value['frameCompletions']<5:return False
    if type(game) is not dict or set(game)!=GAME_FIELDS:return False
    bools={'invoked','returned','localFramePushed','localFramePopped','checkpointRegistered','checkpointUnregistered','phaseError','vmExitHookCalled','demo','authenticated','nativePlay'}
    if any(type(game[k]) is not bool for k in bools):return False
    if any(type(game[k]) is not int for k in GAME_FIELDS-bools-{'exceptionType'}):return False
    return game['code']==0 and game['preflightFiles']==game['expectedPreflightFiles']==48 and game['phase'] in (3,4,5) and game['invoked'] and not game['returned'] and game['result']==-1 and game['localFramePushed'] and not game['localFramePopped'] and game['checkpointRegistered'] and not game['checkpointUnregistered'] and not game['phaseError'] and game['vmExitHookCalled'] and game['vmExitCode']==0 and game['submitted']>=5 and game['videoOpened']==game['videoClosed']>=1 and game['videoErrors']==0 and game['exceptionType']=='' and game['demo'] and not game['authenticated'] and not game['nativePlay']


'''
t=t[:start]+replacement+t[end:];p=folder/'record-v2.py';assert not p.exists();p.write_text(t)
t=(folder/'test-reader.py').read_text().replace("HERE/'record.py'","HERE/'record-v2.py'").replace('minecraft-console-reader-reference-1.62.json','minecraft-console-reader-reference-1.62-v2.json')
marker='    result=dict(schema=1,status='
extra='''    fromcopy=json.loads((ROOT/'artifacts/minecraft-title-milestone-1.61.json').read_text())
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
'''
assert t.count(marker)==1;t=t.replace(marker,extra+marker);p=folder/'test-reader-v2.py';assert not p.exists();p.write_text(t)
t=(folder/'test-filenames.py').read_text().replace("HERE/'record.py'","HERE/'record-v2.py'").replace('minecraft-console-filename-reference-1.62.json','minecraft-console-filename-reference-1.62-v2.json');p=folder/'test-filenames-v2.py';assert not p.exists();p.write_text(t)
