"""Resolve the actual target selector constructor from its bootstrap metadata."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,re,subprocess
ROOT=Path(__file__).resolve().parents[2];JDK=ROOT/'.deps/jdk-17.0.16+8'
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/target-selector-provider-inventory-v1.json';assert not target.exists()
    prior=ROOT/'artifacts/target-network-native-inventory-v1.json';inventory=json.loads(prior.read_text())
    provider=next(r for r in inventory['targetClasses'] if r['clazz']=='sun/nio/ch/DefaultSelectorProvider')
    source=provider['sourceBuiltClass'];assert binding(source['path'])==source
    out=Path('D:/PS4-Java-Builds/selector-provider-audit-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    env=dict(os.environ)
    for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
    c=[str(JDK/'bin/javap.exe'),'-p','-v',source['path']];p=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=60)
    log=out/'default-selector-provider-verbose.txt';log.write_text(p.stdout+p.stderr);assert p.returncode==0
    names=sorted(set(re.findall(r'REF_newInvokeSpecial (sun/nio/ch/[A-Za-z]+SelectorProvider)\.',p.stdout)))
    assert len(names)==1,names
    require_queue='sun/nio/ch/KQueue' if names[0]=='sun/nio/ch/KQueueSelectorProvider' else 'sun/nio/ch/EPoll'
    queue=next(r for r in inventory['targetClasses'] if r['clazz']==require_queue)
    result=dict(schema=1,status='static_target_default_selector_constructor_identified',networkInventory=binding(prior),
        sourceBuiltProviderClass=source,actualConstructorReference=names[0],queueClass=require_queue,queueNativeMethods=queue['nativeMethods'],
        constructorReferenceFoundInBootstrapMetadata=True,providerInstantiated=False,consoleTested=False,nativePlay=False,
        commands=[dict(command=c,exitCode=p.returncode,log=binding(log))],inputs=[binding(__file__),binding(prior),source,binding(c[0]),binding(log)],
        scope='Reads the target class constant-pool/bootstrap method handle hidden behind its constructor reference. No host selector substitution, Java provider instantiation, queue syscall or console networking execution is performed. The earlier nonverbose inventory remains unchanged and inconclusive about the constructor.')
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],provider=names[0],queueMethods=len(queue['nativeMethods']),report=str(target))))
if __name__=='__main__':main()
