"""Inspect actual final EC invocation/serialization and retained DNS routes/imports."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,subprocess
ROOT=Path(__file__).resolve().parents[2];LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/ec-final-reference-v152.json';assert not target.exists()
    oldp=ROOT/'artifacts/gpu-java-window-build-1.51.json';newp=ROOT/'artifacts/gpu-java-window-build-1.52.json';old=json.loads(oldp.read_text());new=json.loads(newp.read_text());commands=[];inputs=[binding(__file__),binding(oldp),binding(newp)]
    out=Path('D:/PS4-Java-Builds/ec-final-reference-v152')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    def run(c,name):
        c=list(map(str,c));p=subprocess.run(c,capture_output=True,text=True,errors='strict',timeout=60);assert p.returncode==0,p.stderr;log=out/(name+'.log');log.write_text(p.stdout+p.stderr);inputs.append(binding(log));commands.append(dict(command=c,exitCode=0,log=binding(log)));return p.stdout
    imports=[]
    for i,v in enumerate((old,new)):
        assert binding(v['executable']['path'])==v['executable'];inputs.append(v['executable']);text=run([LLVM/'llvm-nm.exe','--undefined-only',v['executable']['path']],'imports-'+str(i));imports.append(set(re.findall(r'^\s*[Uw]\s+(\S+)$',text,re.M)))
    assert imports[0]==imports[1] and not any(n.startswith('sceNetSet') or n=='sceNetTerm' for n in imports[1])
    routes={'Java_java_net_Inet4AddressImpl_lookupAllHostAddr':'__wrap_getaddrinfo','__get_resolv_conf':'__wrap_sceNetGetDnsInfo','__wrap_getaddrinfo':'getaddrinfo','__wrap_sceNetGetDnsInfo':'sceNetGetDnsInfo','ps4java_gpu_java_network_prerequisites':'ps4java_dns_configure','ps4jvm_zero_bootstrap_probe':'ps4java_gpu_java_ec','main':'ps4java_gpu_java_ec_json'}
    observations=[]
    for source,destination in routes.items():
        text=run([LLVM/'llvm-objdump.exe','--disassemble-symbols='+source,new['executable']['path']],source)
        count=len(re.findall(r'\b(?:callq|jmpq?)\s+[^\n]*<'+re.escape(destination)+r'(?:@plt)?>',text));assert count>=1,(source,destination);observations.append(dict(caller=source,callee=destination,retainedTransfers=count))
    assert new['staticBindings']==old['staticBindings']==4424 and new['networkPrerequisiteObject']==old['networkPrerequisiteObject'] and new['networkPrerequisitePayloads']==old['networkPrerequisitePayloads'] and new['driverArchive']==old['driverArchive']
    for p in (LLVM/'llvm-nm.exe',LLVM/'llvm-objdump.exe'):inputs.append(binding(p))
    value=dict(schema=1,status='passed_actual_ec_and_retained_dns_call_routes',session=binding(newp),previousSession=binding(oldp),sourceExecutable=new['executable'],newUndefinedImports=[],priorUndefinedImportsPreserved=True,routes=observations,actualEcBootstrapCallVerified=True,actualEcResultSerializationCallVerified=True,networkSessionObjectPreserved=True,registryBindings=4424,globalNetTermImported=False,systemDnsSetterImported=False,consoleTested=False,tlsVerified=False,nativePlay=False,inputs=inputs,commands=commands,scope='Actual152 ELF contains reachable EC invocation/result serialization and all five accepted process-DNS routes. Existing network object, registry and firmware imports preserved. This does not execute EC, TLS, entropy, game or JIT on PS4.')
    target.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(status=value['status'],routes=len(observations))))
if __name__=='__main__':main()
