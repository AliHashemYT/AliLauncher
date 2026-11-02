"""Build the next automatic Java fixture and compare positive/missing-data cases.

The Java API checks use host OS/natives. Separate reports exercise the actual
new native bodies; neither result is described as PS4 execution.
"""
from datetime import datetime,timezone
import hashlib,json,os,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
JDK=ROOT/'.deps/jdk-17.0.16+8';SOURCE=ROOT/'.deps/openjdk17-bsd'
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=sha)

def main():
    target=ROOT/'artifacts/nio-java-probe-reference-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/nio-java-probe-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,expected=None):
        row=binding(p)
        if expected:assert row==expected,str(p)
        inputs[row['path']]=row;return row
    def read(name):
        p=ROOT/'artifacts'/name;bind(p);return json.loads(p.read_text())
    bind(__file__);session=read('gpu-java-window-build-1.33.json');read('java-tzdb-build-v1.json')
    old=read('minecraft-support-reference-v1.json');vm=read('hotspot-nio-fs-stream-v1.json')
    assert vm['staticBindings']==4371 and not vm['consoleTested']
    env=dict(os.environ)
    for name in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(name,None)
    def run(c,name):
        c=list(map(str,c));bind(c[0]);p=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=120)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)))
        assert p.returncode==0,str(log);return p.stdout
    source=HERE/'NioFilesystemProbe.java';crypto=ROOT/'native/runtime-data-audit-v1/RuntimeDataProbe.java';bind(source);bind(crypto)
    classes=out/'classes';run([JDK/'bin/javac.exe','-source','17','-target','17','-encoding','UTF-8','-d',classes,source,crypto],'compile-probe')
    for p in classes.rglob('*.class'):bind(p)
    jar=out/'ps4-nio-filesystem-probe.jar'
    run([JDK/'bin/jar.exe','--create','--file',jar,'--date=2026-01-01T00:00:00Z','-C',classes,'.'],'archive-probe');bind(jar)
    policies={}
    for name in ('default_local.policy','default_US_export.policy'):
        policies['conf/security/policy/unlimited/'+name]=bind(SOURCE/'src/java.base/share/conf/security/policy/unlimited'/name)
    policies['lib/security/default.policy']=bind(SOURCE/'src/java.base/share/lib/security/default.policy')
    command=next(c['command'] for c in old['commands'] if c['command'][-1]=='CombinedReference');options=command[1:command.index('-cp')]
    assert options[options.index('--limit-modules')+1]=='java.base,java.logging,java.management,jdk.unsupported' and '-Xmx32m' in options
    common={'lib/modules':bind(JDK/'lib/modules'),'lib/tzmappings':bind(JDK/'lib/tzmappings'),
            'lib/tzdb.dat':bind(session['timezoneData']['path'],session['timezoneData']),
            'conf/security/java.security':bind(session['securityFile']['path'],session['securityFile'])}
    cases=[]
    for name,omit,mask in (('complete',set(),7),('missing-crypto-policies',set(list(policies)[:2]),0),('missing-default-policy',{'lib/security/default.policy'},3)):
        home=out/name;staged={}
        for rel,row in dict(common,**policies).items():
            if rel in omit:continue
            dst=home/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(row['path'],dst);staged[rel]=bind(dst)
        output=out/(name+'-temporary.dat')
        command=[JDK/'bin/java.exe',*options,'-Djava.home='+str(home),'-cp',jar,'NioFilesystemProbe',home,output]
        text=run(command,'execute-'+name)
        rows=[json.loads(l.removeprefix('NIO_PROBE_RESULT ')) for l in text.splitlines() if l.startswith('NIO_PROBE_RESULT ')]
        assert len(rows)==1 and rows[0]['mask']==mask,(name,rows)
        if name=='complete':assert rows[0]==dict(mask=7,directories=7,streams=20,crypto=8,errors=['','',''])
        assert not output.exists(),'Probe must remove only its own temporary fixture'
        cases.append(dict(name=name,result=rows[0],javaHome=str(home),stagedFiles=staged,log=commands[-1]['log']))
    for row in inputs.values():assert binding(row['path'])==row
    result=dict(schema=1,status='passed_automatic_java_filesystem_and_source_crypto_policy_host_reference',outputDirectory=str(out),
                probeJar=binding(jar),probeSource=binding(source),cryptoSource=binding(crypto),runtimePayloads=policies,
                expectedMask=7,expectedDirectoryChecks=7,expectedStreamChecks=20,expectedCryptoChecks=8,cases=cases,
                vmBuild=binding(ROOT/'artifacts/hotspot-nio-fs-stream-v1.json'),inputs=list(inputs.values()),commands=commands,
                heapBytes=33554432,modules=['java.base','java.logging','java.management','jdk.unsupported'],
                hostJavaAndNativesUsed=True,sourceBaseRuntimeExecuted=False,consoleTested=False,secureEntropyVerified=False,
                keysOrCredentialsGenerated=False,networkTested=False,nativePlayEnabled=False,
                scope='Exact Java fixture for automatic directory/policy reads, bounded channel read/write/position/size/EOF and fixed AES/CFB8/default-policy checks. Host four-module32MiB reference plus missing-data rejection; no target runtime or real secure entropy/TLS/game result.')
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'reference-report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=result['status'],result=cases[0]['result'],report=str(target))))
if __name__=='__main__':main()
