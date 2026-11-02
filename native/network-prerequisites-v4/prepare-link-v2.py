"""Preserve the failed compiler-driver spelling; select direct-LLD options."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def binding(p):
    p=Path(p).resolve();b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def put(p,t):assert not p.exists(),str(p);p.write_text(t)
failed=Path('D:/PS4-Java-Builds/gpu-network-setup-1.51/run-20261020T102159009866Z/strict-initialized-network-link.log')
assert "unknown argument '-Wl,--wrap=sceNetGetDnsInfo'" in failed.read_text()
correction=ROOT/'artifacts/dns-policy-link-option-correction-v1.json'
put(correction,json.dumps(dict(schema=1,status='direct_lld_requires_wrap_without_compiler_driver_prefix',failedRecipe=binding(HERE/'build-session.py'),failedLog=binding(failed),driverOptions=['-Wl,--wrap=sceNetGetDnsInfo','-Wl,--wrap=getaddrinfo'],selectedLinkerOptions=['--wrap=sceNetGetDnsInfo','--wrap=getaddrinfo'],productionSourceChanged=False,hostTestsChanged=False,consoleTested=False),indent=2)+'\n')
text=(HERE/'build-session.py').read_text().replace('-Wl,--wrap=','--wrap=')
anchor="    bind(__file__);old=read("
assert text.count(anchor)==1;text=text.replace(anchor,"    bind(HERE/'build-session.py');read('dns-policy-link-option-correction-v1.json')\n"+anchor)
put(HERE/'build-session-v2.py',text)
tools=ROOT/'native/gpu/window-delivery-v151'
text=(tools/'network_gates.py').read_text();anchor="selected['wrapOptions']==delta['wrapOptions']==['-Wl,--wrap=sceNetGetDnsInfo','-Wl,--wrap=getaddrinfo']"
assert text.count(anchor)==1;text=text.replace(anchor,"selected['wrapOptions']==[part.removeprefix('-Wl,') for part in delta['wrapOptions']]==['--wrap=sceNetGetDnsInfo','--wrap=getaddrinfo']")
anchor="    for row in ref['inputs']:verify(row)";assert text.count(anchor)==1
text=text.replace(anchor,"    correction=artifact('dns-policy-link-option-correction-v1.json');verify(correction['failedRecipe']);verify(correction['failedLog']);require(not correction['productionSourceChanged'] and correction['selectedLinkerOptions']==['--wrap=sceNetGetDnsInfo','--wrap=getaddrinfo'],'Wrong direct-link option correction')\n"+anchor)
put(tools/'network_gates-v2.py',text)
text=(tools/'stage.py').read_text();assert text.count("HERE/'network_gates.py'")==1
put(tools/'stage-v2.py',text.replace("HERE/'network_gates.py'","HERE/'network_gates-v2.py'"))
print('Selected build-session-v2.py and stage-v2.py; no production code/test changes.')
