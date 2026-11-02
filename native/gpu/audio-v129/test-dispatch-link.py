"""Prove dispatch-table relocation and direct-call interception in the real ELF."""
import hashlib,json,struct,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
def binding(path):
    p=Path(path).resolve()
    with p.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    return {'path':str(p),'bytes':p.stat().st_size,'sha256':sha}
receipt=ROOT/'artifacts/gpu-java-window-build-1.29.json';r=json.loads(receipt.read_text());p=Path(r['executable']['path']);b=p.read_bytes();assert binding(p)==r['executable']
h=struct.unpack_from('<16sHHIQQQIHHHHHH',b);assert h[0][:5]==b'\x7fELF\x02' and h[12]>0
secs=[struct.unpack_from('<IIQQQQIIQQ',b,h[6]+i*64) for i in range(h[12])]
names=set(r['nativeDispatchObservationWrappers']);wanted=names|{'__wrap_'+n for n in names}|{'wsi_instance_entrypoints','wsi_physical_device_entrypoints','wsi_device_entrypoints','dri2_make_current'};syms={}
for s in secs:
    if s[1]!=2:continue
    assert s[9]==24;t=secs[s[6]];st=b[t[4]:t[4]+t[5]]
    for x in struct.iter_unpack('<IBBHQQ',b[s[4]:s[4]+s[5]]):
        end=st.find(b'\0',x[0]);assert 0<=x[0]<=end<len(st)
        n=st[x[0]:end].decode('ascii')
        if n in wanted:syms[n]={'address':x[4],'bytes':x[5],'section':x[3]}
wrappers={syms['__wrap_'+n]['address']:'__wrap_'+n for n in names};tables={n:s for n,s in syms.items() if n.endswith('_entrypoints')};hits=[]
assert len(wrappers)==9 and len(tables)==3 and all(x['section']!=0 for x in syms.values())
for s in secs:
    if s[1]!=4:continue
    assert s[9]==24
    for addr,info,addend in struct.iter_unpack('<QQq',b[s[4]:s[4]+s[5]]):
        if info&0xffffffff!=8 or addend not in wrappers:continue
        for n,t in tables.items():
            if t['address']<=addr<t['address']+t['bytes']:hits.append({'table':n,'offset':addr-t['address'],'target':wrappers[addend]})
assert {'__wrap_'+n for n in names if n.startswith('wsi_') and n[4].isupper()}=={x['target'] for x in hits} and len(hits)==6
llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin/llvm-objdump.exe'
d=subprocess.check_output([str(llvm),'--disassemble-symbols=dri2_make_current',str(p)],text=True);assert '<__wrap_driBindContext>' in d
internal=subprocess.check_output([str(llvm),'--disassemble-symbols=wsi_headless_surface_create_swapchain',str(p)],text=True)
assert '<__wrap_wsi_swapchain_init>' in internal and '<__wrap_wsi_create_image>' in internal
d+='\n'+internal
log=Path(r['outputDirectory'])/'dispatch-interception-disassembly.txt';log.write_text(d)
proof={'schema':1,'status':'passed_actual_native_dispatch_interception','sourceExecutable':r['executable'],'dispatchTableRelativeRelocations':hits,'contextBindDirectCallIntercepted':True,'internalImageCallsIntercepted':True,'consoleTested':False,'faultCauseConfirmed':False,'inputs':[binding(__file__),binding(receipt),binding(llvm),binding(log)]}
target=ROOT/'artifacts/gpu-window-dispatch-interception-1.29.json';target.write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps({'status':proof['status'],'report':str(target)}))
