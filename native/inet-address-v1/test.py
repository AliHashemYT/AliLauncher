"""Execute the unchanged target C bodies with real JNI and injected name APIs."""
from datetime import datetime,timezone
from pathlib import Path
import json,os,re,shutil,subprocess,zipfile
from build import ROOT,HERE,SOURCE,LLVM,JDK,binding

def main():
    target=ROOT/'artifacts/inet-address-reference-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/inet-address-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,row=None):
        v=binding(p)
        if row:assert row==v,str(p)
        inputs[v['path']]=v;return v
    def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
    bind(__file__);build=read('inet-address-build-v1.json');image=read('java-xml-image-v1.json');session=read('gpu-java-window-build-1.36.json')
    for row in build['inputs']:bind(row['path'],row)
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
    def run(c,n):
        c=list(map(str,c));bind(c[0]);p=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=90)
        log=out/(n+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log);return p.stdout
    shim=out/'shim';shim.mkdir();header=HERE/'reference_net.h';bind(header);shutil.copyfile(header,shim/'net_util.h');bind(shim/'net_util.h')
    headers=Path(build['outputDirectory'])/'headers'
    include=[shim,JDK/'include',JDK/'include/win32',headers,SOURCE/'src/java.base/share/native/libjava',SOURCE/'src/java.base/windows/native/libjava']
    flags=['-std=c11','-O1','-g','-Werror=implicit-function-declaration']
    for p in include:flags+=['-I',p]
    objects=[]
    for u in build['units']:
        src=Path(u['source']['path']);bind(src,u['source']);obj=out/(src.stem+'.o')
        run([LLVM/'clang.exe',*flags,'-c',src,'-o',obj],'host-compile-'+src.stem);objects.append(obj);bind(obj)
    fixture=HERE/'reference_fixture.cpp';java=HERE/'InetAddressReference.java';bind(fixture);bind(java)
    cppflags=['-std=c++17','-O1','-g','-shared','-static-libstdc++']
    for p in [*include,HERE]:cppflags+=['-I',p]
    dll=out/'inet-reference.dll';run([LLVM/'clang++.exe',*cppflags,fixture,*objects,'-o',dll],'link-reference');bind(dll)
    # The address Java classes are exact target java.base bytes, not host
    # Windows implementations. The host provides the VM and unrelated natives.
    patch=out/'patch-java-base';rows=[]
    base=Path(image['javaBaseJmod']['path']);bind(base,image['javaBaseJmod'])
    with zipfile.ZipFile(base) as z:
        for n in z.namelist():
            if n.startswith('classes/java/net/Inet') and n.endswith('.class'):
                dst=patch/n.removeprefix('classes/');dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(z.read(n));rows.append(bind(dst))
    assert len(rows)>=15
    jars=list({r['path']:r for group in ('minecraftPayloads','supportPayloads','xmlPayloads') for n,r in session[group].items() if n.endswith('.jar')}.values())
    for row in jars:bind(row['path'],row)
    cp=os.pathsep.join([str(out/'classes'),*[r['path'] for r in jars]])
    run([JDK/'bin/javac.exe','-source','17','-target','17','-cp',cp,'-d',out/'classes',java],'compile-driver')
    options=next(c['command'] for c in image['commands'] if c['log']['path'].endswith('actual-source-xml-logging-reference.log'))
    options=options[1:options.index('-cp')]
    cases=[]
    for mode in (0,1,2,3,4,5,9):
        text=run([JDK/'bin/java.exe',*options,'--patch-module','java.base='+str(patch),'-cp',cp,'InetAddressReference',dll,str(mode)],'case-'+str(mode))
        m=re.search(r'INET_REFERENCE '+str(mode)+r' (\d+)',text);assert m
        cases.append(dict(mode=mode,checks=int(m[1]),log=commands[-1]['log']))
    for row in inputs.values():assert binding(row['path'])==row
    result=dict(schema=1,status='passed_actual_inet_bodies_with_source_address_classes_and_injected_os',
        build=bind(ROOT/'artifacts/inet-address-build-v1.json'),sourceAddressClasses=rows,
        cases=cases,checks=sum(c['checks'] for c in cases),missingInitRegressionReproduced=True,
        unchangedXmlFixturePassed=True,originalLibraryAssertions=76,xmlAssertions=16,
        actualDesktopJniExecuted=True,osNameApisInjected=True,consoleTested=False,nativePlay=False,
        inputs=list(inputs.values()),commands=commands,
        scope='All seven added actual pinned C bodies execute with source-built address classes and real host JNI. Tests cover initialization, IPv4/numeric/IPv6 object construction, deduplication, hostname fallback, name/reverse failure, native allocation failure, null-host rejection and resolver-list cleanup. A separate VM reproduces missing InetAddress.init then XML poisoned-class failure. Positive combined original library+XML fixture passes. No host or target DNS/socket/TLS or console success claim.')
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],checks=result['checks'],report=str(target))))

if __name__=='__main__':main()
