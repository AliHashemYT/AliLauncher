"""Read exact source-built networking class natives; do not infer active calls."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,re,subprocess,zipfile
ROOT=Path(__file__).resolve().parents[2]
CLASSES=('sun/nio/ch/Net','sun/nio/ch/SocketDispatcher','sun/nio/ch/FileDispatcherImpl',
 'sun/nio/ch/IOUtil','sun/nio/ch/KQueue','sun/nio/ch/NativeThread',
 'java/net/InetAddress','java/net/Inet4AddressImpl','java/net/Inet6AddressImpl',
 'java/net/NetworkInterface','java/net/PlainSocketImpl','java/net/SocketInputStream',
 'java/net/SocketOutputStream')

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def mangle(value):
    # JNI escaping over UTF-16 code units, including surrogate pairs.
    result=[]
    data=value.encode('utf-16-be')
    for i in range(0,len(data),2):
        n=int.from_bytes(data[i:i+2],'big');c=chr(n)
        if c=='/':result.append('_')
        elif c=='_':result.append('_1')
        elif c==';':result.append('_2')
        elif c=='[':result.append('_3')
        elif c.isascii() and c.isalnum():result.append(c)
        else:result.append('_0'+format(n,'04x'))
    return ''.join(result)

def main():
    target=ROOT/'artifacts/network-closure-static-audit-v1.json';assert not target.exists()
    imagepath=ROOT/'artifacts/java-xml-image-v1.json';image=json.loads(imagepath.read_text())
    sessionpath=ROOT/'artifacts/gpu-java-window-build-1.39.json';session=json.loads(sessionpath.read_text())
    runtimepath=Path(session['tcpRuntimeBuild']['path']);assert binding(runtimepath)==session['tcpRuntimeBuild']
    runtime=json.loads(runtimepath.read_text());assert runtime['staticBindings']==session['staticBindings']==4415
    jmod=Path(image['javaBaseJmod']['path']);assert binding(jmod)==image['javaBaseJmod']
    table=Path(runtime['tableSource']['path']);assert binding(table)==runtime['tableSource']
    text=table.read_text();start=text.index('static const Ps4jvmBuiltinSymbol table[] = {');end=text.index('\n};',start)
    names=re.findall(r'\{"([^"]+)"',text[start:end]);assert len(names)==len(set(names))==4415;names=set(names)
    tool=ROOT/'.deps/jdk-17.0.16+8/bin/javap.exe'
    out=Path('D:/PS4-Java-Builds/network-closure-static-audit-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    rows=[];outputs=[];missing=[];commands=[]
    with zipfile.ZipFile(jmod) as z:
        for cls in CLASSES:
            entry='classes/'+cls+'.class'
            if entry not in z.namelist():missing.append(cls);continue
            path=out/(cls.replace('/','-')+'.class');raw=z.read(entry);path.write_bytes(raw);assert raw[:4]==b'\xca\xfe\xba\xbe'
            command=[str(tool),'-p','-s',str(path)];p=subprocess.run(command,env=env,capture_output=True,text=True,errors='strict',timeout=30);assert p.returncode==0,p.stderr
            log=path.with_suffix('.javap.txt');log.write_text(p.stdout+p.stderr);commands.append(dict(command=command,exitCode=p.returncode,log=binding(log)));outputs.append(binding(path))
            declarations=re.findall(r'^\s+([^\n]*\bnative\b[^\n]+)\n\s+descriptor: (\S+)',p.stdout,re.M)
            for declaration,descriptor in declarations:
                found=re.search(r'([A-Za-z0-9_$]+)\([^)]*\)(?: throws [^;]+)?;',declaration);assert found,declaration
                method=found[1];assert descriptor.startswith('(') and ')' in descriptor
                short='Java_'+mangle(cls)+'_'+mangle(method);long=short+'__'+mangle(descriptor[1:descriptor.index(')')])
                matches=sorted(names&{short,long})
                rows.append(dict(clazz=cls,method=method,descriptor=descriptor,staticJniCandidates=[short,long],presentStaticJniNames=matches,staticNamePresent=bool(matches)))
    assert rows and len({(r['clazz'],r['method'],r['descriptor']) for r in rows})==len(rows)
    value=dict(schema=1,status='read_exact_network_class_native_declarations_against_current_static_registry',recordedAtUtc=datetime.now(timezone.utc).isoformat(),
        sessionBuild=binding(sessionpath),runtimeBuild=binding(runtimepath),javaImageBuild=binding(imagepath),javaBaseJmod=image['javaBaseJmod'],registry=runtime['tableSource'],
        sourceCommit='4393b4c31a406bdf46aea1c092c1828846a5b962',staticRegistryEntries=4415,selectedClasses=list(CLASSES),absentSelectedClasses=missing,
        nativeDeclarations=len(rows),staticNamesPresent=sum(r['staticNamePresent'] for r in rows),staticNamesAbsent=sum(not r['staticNamePresent'] for r in rows),
        methods=rows,classFiles=outputs,commands=commands,inputs=[binding(__file__),binding(tool),binding(sessionpath),binding(runtimepath),binding(imagepath),image['javaBaseJmod'],runtime['tableSource']],
        actualTargetCodeExecuted=False,consoleTested=False,nativePlay=False,missingStaticNameProvesRuntimeFailure=False,gameCallGraphAnalyzed=False,
        scope='javap reads exact source-jmod class bytes, not host system classes. Native declaration short/long JNI candidates are compared with the real4415-row source table. Absent names may be dynamically registered or unused; this is a planning inventory, not a complete runtime/native closure, DNS/transport/TLS result or proof any game path calls these methods.')
    target.write_text(json.dumps(value,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=value['status'],declarations=len(rows),present=value['staticNamesPresent'],absent=value['staticNamesAbsent'],report=str(target))))
if __name__=='__main__':main()
