"""Inventory actual target address/transport/selector JNI gaps, without running it.

Class bytes come from the source-built target jmod. Registry-name presence is
only a static lookup observation, never proof of a working native operation.
"""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,re,subprocess,zipfile
ROOT=Path(__file__).resolve().parents[2];JDK=ROOT/'.deps/jdk-17.0.16+8'
CLASSES=('java/net/InetAddress','java/net/Inet4Address','java/net/Inet6Address',
 'java/net/InetAddressImplFactory','java/net/Inet4AddressImpl','java/net/Inet6AddressImpl',
 'java/net/NetworkInterface','sun/nio/ch/Net','sun/nio/ch/SocketDispatcher',
 'sun/nio/ch/NativeSocketAddress','sun/nio/ch/SocketChannelImpl',
 'sun/nio/ch/ServerSocketChannelImpl','sun/nio/ch/DefaultSelectorProvider',
 'sun/nio/ch/KQueue','sun/nio/ch/EPoll','sun/nio/ch/PollSelectorImpl')
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def mangle(s):
    out=''
    for c in s:
        if c=='/':out+='_' 
        elif c=='_':out+='_1'
        elif c==';':out+='_2'
        elif c=='[':out+='_3'
        elif c.isascii() and c.isalnum():out+=c
        else:out+='_0'+format(ord(c),'04x')
    return out
def main():
    target=ROOT/'artifacts/target-network-native-inventory-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/network-audit-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,row=None):
        v=binding(p)
        if row:assert v==row,str(p)
        inputs[v['path']]=v;return v
    def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
    bind(__file__);image=read('java-xml-image-v1.json');session=read('gpu-java-window-build-1.37.json')
    actual=json.loads(Path(session['actualAudioRuntimeBuild']['path']).read_text());bind(session['actualAudioRuntimeBuild']['path'],session['actualAudioRuntimeBuild'])
    table=Path(actual['tableSource']['path']);bind(table,actual['tableSource']);names=set(re.findall(r'\{"([^\"]+)"',table.read_text()));assert len(names)==4378
    base=Path(image['javaBaseJmod']['path']);bind(base,image['javaBaseJmod'])
    env=dict(os.environ)
    for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
    rows=[];missing=[]
    with zipfile.ZipFile(base) as z:
        for clazz in CLASSES:
            entry='classes/'+clazz+'.class'
            if entry not in z.namelist():missing.append(clazz);continue
            p=out/(clazz.replace('/','-')+'.class');p.write_bytes(z.read(entry));bind(p)
            c=[str(JDK/'bin/javap.exe'),'-p','-s','-c',str(p)];bind(c[0]);r=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=60)
            log=out/(p.stem+'.javap.txt');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert r.returncode==0,str(log)
            methods=[];lines=r.stdout.splitlines()
            for i,line in enumerate(lines):
                if ' native ' not in line:continue
                method=re.search(r'(\w+)\(',line);assert method,line
                descriptor=lines[i+1].strip().removeprefix('descriptor: ');assert descriptor.startswith('('),descriptor
                short='Java_'+mangle(clazz)+'_'+mangle(method[1]);long=short+'__'+mangle(descriptor[1:descriptor.index(')')])
                methods.append(dict(method=method[1],descriptor=descriptor,lookupCandidates=[short,long],presentRegistryCandidates=[n for n in (short,long) if n in names]))
            rows.append(dict(clazz=clazz,sourceBuiltClass=bind(p),disassembly=bind(log),nativeMethods=methods))
    provider=next(r for r in rows if r['clazz']=='sun/nio/ch/DefaultSelectorProvider')
    text=Path(provider['disassembly']['path']).read_text()
    selected=sorted(set(re.findall(r'// (?:class|Method) (sun/nio/ch/[A-Za-z]+SelectorProvider)',text)))
    for v in inputs.values():assert binding(v['path'])==v
    result=dict(schema=1,status='static_target_network_jni_inventory_not_execution',
        sourceSession=bind(ROOT/'artifacts/gpu-java-window-build-1.37.json'),sourceImageBuild=bind(ROOT/'artifacts/java-xml-image-v1.json'),
        registry=bind(table),staticBindings=4378,targetClasses=rows,absentTargetClasses=missing,
        defaultSelectorProviderBytecodeReferences=selected,
        inspectedNativeMethods=sum(len(r['nativeMethods']) for r in rows),
        methodsWithNoStaticRegistryCandidate=sum(not m['presentRegistryCandidates'] for r in rows for m in r['nativeMethods']),
        commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,
        scope='Disassembly of exact target source-built class bytes plus static JNI-name coverage. Presence does not establish implementation semantics or execution. Absence can also require investigation of dynamic RegisterNatives; this audit does not claim all absent names are needed on the selected game path. No host-class substitution, networking, target execution or game launch is performed.')
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],report=str(target),nativeMethods=result['inspectedNativeMethods'],withoutStaticCandidate=result['methodsWithNoStaticRegistryCandidate'],selectorProviderReferences=selected)))
if __name__=='__main__':main()
