"""Compile a bounded selector fixture against the exact source-built modules."""
from datetime import datetime,timezone
from pathlib import Path
import json,os,subprocess
import hashlib
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
JDK=ROOT/'.deps/jdk-17.0.16+8'
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/nio-tcp-java-probe-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/nio-tcp-java-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,row=None):
        v=binding(p)
        if row:assert v==row,str(p)
        inputs[v['path']]=v;return v
    env=dict(os.environ)
    for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
    def run(c,n):
        c=list(map(str,c));bind(c[0]);p=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=120)
        log=out/(n+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log);return p.stdout
    bind(__file__);source=HERE/'TcpRuntimeProbe.java';bind(source)
    p=ROOT/'artifacts/java-xml-image-v1.json';bind(p);image=json.loads(p.read_text());jmods=Path(image['javaBaseJmod']['path']).parent
    for n in ('java.base','java.xml','java.desktop','java.logging','java.management','jdk.unsupported'):bind(jmods/(n+'.jmod'))
    classes=out/'classes';run([JDK/'bin/javac.exe','--system','none','--module-path',jmods,'--add-modules','java.base','-source','17','-target','17','-d',classes,source],'compile-target-fixture')
    for p in classes.rglob('*.class'):bind(p)
    jar=out/'ps4-tcp-runtime-probe.jar';run([JDK/'bin/jar.exe','--create','--file',jar,'--date=2026-01-01T00:00:00Z','-C',classes,'.'],'jar');bind(jar)
    # Host run checks fixture logic only. The production default still insists
    # on the actual BSD provider; that part needs PS4 execution.
    text=run([JDK/'bin/java.exe','-Xms32m','-Xmx32m','-Dps4java.tcp.requireKqueue=false','-cp',jar,'TcpRuntimeProbe'],'host-fixture-logic')
    assert text.strip()=='TCP_JAVA_PASS checks=32'
    p=subprocess.run([str(JDK/'bin/java.exe'),'-Xms32m','-Xmx32m','-cp',str(jar),'TcpRuntimeProbe'],env=env,capture_output=True,text=True,errors='replace',timeout=30)
    log=out/'host-wrong-provider-rejected.log';log.write_text(p.stdout+p.stderr);assert p.returncode!=0 and 'tcp check 0' in p.stderr
    commands.append(dict(command=[str(JDK/'bin/java.exe'),'-Xms32m','-Xmx32m','-cp',str(jar),'TcpRuntimeProbe'],exitCode=p.returncode,expectedFailure=True,log=bind(log)))
    value=dict(schema=1,status='compiled_target_tcp_fixture_and_checked_host_loopback_logic',source=bind(source),probeJar=bind(jar),expectedChecks=32,
        hostFixtureLogicPassed=True,hostWrongProviderRejected=True,targetProviderExecuted=False,consoleTested=False,hostLoopbackUsed=True,externalNetworkUsed=False,
        inputs=list(inputs.values()),commands=commands,outputDirectory=str(out),
        scope='Two nonblocking IPv4 loopback channel cycles with bounded connect/accept, local/peer address identity, bidirectional data, scatter/gather, empty read, half-close EOF, cancellation and close. PC uses host socket implementations and explicitly disables only the BSD provider assertion. No target TCP/DNS/TLS or physical input claim.')
    target.write_text(json.dumps(value,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=value['status'],checks=32,report=str(target))))
if __name__=='__main__':main()
