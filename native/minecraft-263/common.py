from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess,os
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).parent
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
SDK=ROOT/'.deps/openorbis-0.5.4'
JDK=ROOT/'.deps/jdk25-host/jdk-25.0.1+8/bin'
SOURCE=ROOT/'.deps/openjdk25-freebsd'
SDL=ROOT/'.deps/SDL-3.4.14'
def bind(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def output(name):
    p=Path('G:/OrbisCraft-Builds')/name/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    p.mkdir(parents=True);return p
def run(c,out,label,timeout=180):
    c=list(map(str,c));env=dict(os.environ)
    for k in ['JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','_JAVA_OPTIONS']:env.pop(k,None)
    p=subprocess.run(c,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=timeout,env=env)
    log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf8')
    print(label,p.returncode,flush=True)
    return dict(command=c,exitCode=p.returncode,log=bind(log))
def report(name,data):
    p=ROOT/'artifacts'/name;p.write_text(json.dumps(data,indent=2)+'\n',encoding='utf8');print(p,flush=True);return p
def verify_sources():
    lock=json.loads((HERE/'source.lock.json').read_text(encoding='utf8'))
    for row in lock['criticalFiles']:
        actual=bind(ROOT/row['path'])
        assert actual['bytes']==row['bytes'] and actual['sha256']==row['sha256'],'Pinned source changed: '+row['path']
    # SDL compilation uses a separate extraction on G:. Check its exact ABI too.
    for row in lock['criticalFiles']:
        if row['path'].startswith('.deps/SDL-3.4.14/'):
            actual=bind(Path('G:/OrbisCraft-Builds/sources/SDL-3.4.14')/row['path'].split('.deps/SDL-3.4.14/',1)[1])
            assert actual['sha256']==row['sha256'],'SDL extraction differs from pin'
