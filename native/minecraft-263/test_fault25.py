"""Actual observer code, supplied context, real PC file writes; no PS4 claims."""
from common import *
out=output('java25-fault-reference');commands=[]
def checked(c,label):
    r=run(c,out,label);commands.append(r);assert not r['exitCode'],r['log']['path'];return Path(r['log']['path']).read_text(encoding='utf8')
exe=out/'fault-reference.exe'
checked([LLVM/'clang++.exe','-std=c++17','-O2','-static','-DALI25_FAULT_REFERENCE','-Dfsync=_commit','-I',ROOT/'native/openjdk',
    HERE/'fault_reference.cpp',HERE/'java25_fault.cpp',ROOT/'native/openjdk/orbis_signal_context.cpp','-o',exe],'compile-observer-and-actual-context-decoder')
log=out/'records.jsonl';text=checked([exe,log],'execute-real-bounded-observer');assert text.startswith('FAULT_REFERENCE_OK')
rows=[json.loads(x) for x in log.read_text(encoding='utf8').splitlines()]
assert len(rows)==35 and sum(x['kind']==1 for x in rows)==32 and sum(x['kind']==2 for x in rows)==2
for x in rows:
    assert x['lastStage']==45 and x['recoveryAttempted'] is False
    if x['kind']!=3:
        assert x['contextCode']==0 and int(x['pc'],16)==0x123456 and int(x['pcOffset'],16)==0x23456 and int(x['faultAddress'],16)==0xdeadbeef
assert rows[-1]['kind']==3 and int(rows[-1]['callerOffset'],16)==0x23450 and rows[-1]['detailBits']==17
report('java25-fault-reference-v1.json',dict(schema=1,status='PC_observer_and_decoder_with_supplied_context_passed',
    outputDirectory=str(out),commands=commands,records=bind(log),recordCount=len(rows),entryBudget=32,fatalRecordsAfterEntryBudgetObserved=2,
    contextUnchanged=True,errnoPreserved=True,actualPS4FaultGenerated=False,nativeCrashRecoveryAttempted=False,
    sources=[bind(HERE/'java25_fault.cpp'),bind(ROOT/'native/openjdk/orbis_signal_context.cpp'),bind(HERE/'fault_reference.cpp')]))
