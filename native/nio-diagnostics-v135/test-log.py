"""Verify the diagnostic option captures a first missing-native/init failure."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
JDK=ROOT/'.deps/jdk-17.0.16+8'
SELECTORS='class+load=info,class+init=info,exceptions=info'
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/nio-init-log-reference-v135.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/nio-init-log-reference-v135')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p):row=binding(p);inputs[row['path']]=row;return row
    bind(__file__);source=HERE/'InitFailureReference.java';bind(source)
    env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    def run(c,name):
        c=list(map(str,c));bind(c[0]);p=subprocess.run(c,env=env,cwd=out,capture_output=True,text=True,errors='replace',timeout=90)
        path=out/(name+'.log');path.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(path)));assert not p.returncode,str(path);return p.stdout
    classes=out/'classes';run([JDK/'bin/javac.exe','-d',classes,source],'compile')
    for p in classes.glob('*.class'):bind(p)
    log=out/'vm.log';option='-Xlog:'+SELECTORS+':file=vm.log::filecount=0'
    output=run([JDK/'bin/java.exe','-Xmx32m',option,'-cp',classes,'InitFailureReference'],'execute')
    text=log.read_text();assert 'INIT_FAILURE_REFERENCE_PASS checks=2' in output
    assert 'UnsatisfiedLinkError' in text and 'missingNative' in text and 'NoClassDefFoundError' in text
    thrown=[line for line in text.splitlines() if '[exceptions]' in line]
    assert any('UnsatisfiedLinkError' in line and 'missingNative' in line for line in thrown)
    assert any('NoClassDefFoundError' in line and 'Could not initialize class InitFailureReference$Poison' in line for line in thrown)
    assert text.index('Initializing \'InitFailureReference$Poison\'')<text.index('missingNative')
    assert log.stat().st_size<2097152;bind(log)
    for row in inputs.values():assert binding(row['path'])==row
    report=dict(schema=1,status='passed_first_native_failure_and_class_initialization_log_reference',selectors=SELECTORS,inputs=list(inputs.values()),commands=commands,checks=2,vmLog=bind(log),maxCollectionBytes=2097152,hostOnly=True,consoleTested=False,productionJavaProbeModified=False,credentialsOrRemoteDataUsed=False)
    target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(str(target))
if __name__=='__main__':main()
