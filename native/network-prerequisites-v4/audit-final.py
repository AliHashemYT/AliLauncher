"""Check final JNI-to-resolver and resolver-to-policy routing in the actual ELF."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,subprocess
ROOT=Path(__file__).resolve().parents[2];LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=sha)
def main():
    target=ROOT/'artifacts/network-setup-final-reference-v151.json';assert not target.exists()
    oldp=ROOT/'artifacts/gpu-java-window-build-1.50.json';newp=ROOT/'artifacts/gpu-java-window-build-1.51.json';old=json.loads(oldp.read_text());new=json.loads(newp.read_text());commands=[]
    def run(c):
        c=list(map(str,c));p=subprocess.run(c,capture_output=True,text=True,errors='strict',timeout=60);assert p.returncode==0,p.stderr;commands.append(dict(command=c,exitCode=0));return p.stdout
    imports=[]
    for v in (old,new):
        assert binding(v['executable']['path'])==v['executable'];text=run([LLVM/'llvm-nm.exe','--undefined-only',v['executable']['path']]);imports.append(set(re.findall(r'^\s*[Uw]\s+(\S+)$',text,re.M)))
    assert imports[0]==imports[1] and 'sceNetGetDnsInfo' in imports[1]
    assert not any(name.startswith('sceNetSet') or name=='sceNetTerm' for name in imports[1])
    routes={'Java_java_net_Inet4AddressImpl_lookupAllHostAddr':'__wrap_getaddrinfo','__get_resolv_conf':'__wrap_sceNetGetDnsInfo','__wrap_getaddrinfo':'getaddrinfo','__wrap_sceNetGetDnsInfo':'sceNetGetDnsInfo','ps4java_gpu_java_network_prerequisites':'ps4java_dns_configure'}
    observations=[]
    for source,destination in routes.items():
        text=run([LLVM/'llvm-objdump.exe','--disassemble-symbols='+source,new['executable']['path']])
        count=len(re.findall(r'\b(?:callq|jmpq?)\s+[^\n]*<'+re.escape(destination)+r'(?:@plt)?>',text));assert count>=1,(source,destination)
        observations.append(dict(caller=source,callee=destination,retainedTransfers=count))
    assert new['activeJvmArchive']==old['activeJvmArchive'] and new['runtimeImage']==old['runtimeImage'] and new['staticBindings']==old['staticBindings']==4424
    assert new['networkPrerequisitePayloads']==old['networkPrerequisitePayloads']
    value=dict(schema=1,status='passed_actual_application_dns_resolver_routing',recordedAtUtc=datetime.now(timezone.utc).isoformat(),previousSession=binding(oldp),session=binding(newp),sourceExecutable=new['executable'],newUndefinedImports=[],priorUndefinedImportsPreserved=True,routes=observations,oldVmImageAndJavaPayloadsPreserved=True,dnsTransportReimplemented=False,systemDnsSetterImported=False,globalNetTermImported=False,consoleTested=False,nativePlay=False,commands=commands,inputs=[binding(__file__),binding(oldp),binding(newp),old['executable'],new['executable'],binding(LLVM/'llvm-nm.exe'),binding(LLVM/'llvm-objdump.exe')],scope='Final compiled JNI uses the instrumented real SDK getaddrinfo, whose resolver obtains user-selected per-process server addresses through the wrapper. Genuine OS resolver implementation and system-mode firmware import remain. No DNS setter, transport reimplementation, console result or authentication claim.')
    target.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(status=value['status'],report=str(target),routes=len(observations))))
if __name__=='__main__':main()
