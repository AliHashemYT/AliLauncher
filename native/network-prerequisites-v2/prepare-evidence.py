"""Create exact1.49 collectors/derivations; do not run FTP or infer results."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OLD=ROOT/'native/network-evidence-v148';NEW=ROOT/'native/network-evidence-v149'

def identity(text):return text.replace('1.48','1.49').replace('v148','v149')
def once(text,a,b):assert text.count(a)==1,(a,text.count(a));return text.replace(a,b)
def put(name,text):
    path=NEW/name;assert not path.exists();path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)

for name in ('capture.py','capture-vm-error.py','record-partial.py'):
    put(name,identity((OLD/name).read_text()))
text=identity((OLD/'record-delivery.py').read_text())
anchor="    vm=json.loads(Path(session['heapVmBuild']['path']).read_text());"
text=once(text,anchor,"    setup=json.loads(Path(session['networkPrerequisiteReference']['path']).read_text());assert binding(session['networkPrerequisiteReference']['path'])==session['networkPrerequisiteReference'] and setup['caseCount']==19 and setup['nativeNetworkPoolBytes']==262144 and setup['nonzeroInitPreventsDns'] and not setup['nativeNetTermCalled']\n"+anchor)
text=once(text,"runtimePayloads=59,sourceClosureReverified=True", "runtimePayloads=59,nativeNetworkPoolBytes=262144,nativeSetupConsoleTested=False,sourceClosureReverified=True")
put('record-delivery.py',text)
text=identity((OLD/'record-success.py').read_text())
anchor="    oldp=ROOT/'artifacts/gpu-window-console-1.47-success.json'"
text=once(text,anchor,"    assert ref['caseCount']==19 and ref['nativeNetworkPoolBytes']==262144 and ref['nonzeroInitPreventsDns'] and not ref['nativeNetTermCalled']\n    setup=s['networkPrerequisites']['nativeNet'];assert setup['code']==setup['initCode']==0 and setup['poolId']>=0 and setup['poolReleaseIssued']\n"+anchor)
text=text.replace('passed_native_dns_and_explicit_random_source_operational_checks','passed_initialized_native_dns_and_explicit_random_source_operational_checks')
text=once(text,'dnsLookupVerifiedOnPs4=True,','nativeNetworkInitializationVerifiedOnPs4=True,ownedNetworkPoolCreatedOnPs4=True,ownedNetworkPoolReleaseCallReturnedOnPs4=True,poolDestroySuccessReturnCodeAvailable=False,globalNetTermCalled=False,dnsLookupVerifiedOnPs4=True,')
put('record-success.py',text)
print(str(NEW))
