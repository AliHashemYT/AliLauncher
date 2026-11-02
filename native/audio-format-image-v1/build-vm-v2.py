"""Replace only the current VM's exact image-size gate for source-built XML."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,re,shlex,subprocess
ROOT=Path(__file__).resolve().parents[2];LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/hotspot-audio-format-vm-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/hotspot-audio-format-vm-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};verified=set();commands=[]
    def bind(p,row=None):
        key=str(Path(p).resolve())
        if key not in verified:
            value=binding(p)
            if key in inputs:assert inputs[key]==value,key
            inputs[key]=value;verified.add(key)
        if row:assert inputs[key]==row,key
        return inputs[key]
    def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
    bind(__file__);old=read('hotspot-xml-vm-v1.json');image=read('java-audio-format-image-v2.json');session=read('gpu-java-window-build-1.40.json')
    for r in old['inputs']:inputs.setdefault(str(Path(r['path']).resolve()),r)
    for r in image['inputs']:bind(r['path'],r)
    assert old['selected']==old['compiled']==510 and old['runtimeImage']==image['previousRuntimeImage']
    units=[dict(u) for u in old['units']];primitive=next(u for u in units if u['member']=='zero-hotspot-primitives.o')
    for u in units:bind(u['object']['path'],u['object'])
    for k in ('legacyVerifierObject',):bind(old[k]['path'],old[k])
    bind(old['extraCpuForwarders']['object']['path'],old['extraCpuForwarders']['object'])
    original=Path(primitive['source']['path']);bind(original,primitive['source']);text=original.read_text()
    before='const uint64_t pinned_image_bytes = '+str(old['imageGateBytes'])+'ULL;';after='const uint64_t pinned_image_bytes = '+str(image['runtimeImage']['bytes'])+'ULL;'
    assert text.count(before)==1;source=out/'zero-hotspot-primitives-audio-format.cpp';source.write_text(text.replace(before,after));bind(source)
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    def run(c,n):
        c=list(map(str,c));bind(c[0]);execution=c;response=None
        if '-pie' in c or len(subprocess.list2cmdline(c))>24000:
            response=out/(n+'.rsp');args=[s.replace('\\','/') for s in c[1:]];response.write_text('\n'.join(subprocess.list2cmdline([a]) for a in args)+'\n');assert shlex.split(response.read_text())==args
            bind(response);execution=[c[0],'@'+str(response)]
        p=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=240)
        log=out/(n+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,executionCommand=execution,responseFile=bind(response) if response else None,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log)
        for l in p.stderr.splitlines():
            m=re.fullmatch(r'\.+ (.+)',l)
            if m and Path(m[1]).is_file():bind(m[1])
        return p.stdout
    obj=out/primitive['member'];c=list(primitive['command']);c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(obj);run(c,'compile-exact-image-gate')
    primitive.update(source=bind(source),object=bind(obj),command=c,exitCode=0,log=commands[-1]['log'])
    archive=out/'libhotspot-zero-audio-format.a'
    run([LLVM/'llvm-ar.exe','rcs',archive,*[u['object']['path'] for u in units],old['extraCpuForwarders']['object']['path'],old['legacyVerifierObject']['path']],'archive-preserved-vm')
    members=run([LLVM/'llvm-ar.exe','t',archive],'archive-members').splitlines();assert len(members)==len(set(members))==510
    c=list(next(r['command'] for r in session['commands'] if '-pie' in r['command']));assert c.count(old['hotspotArchive']['path'])==1;c[c.index(old['hotspotArchive']['path'])]=str(archive)
    elf=out/'audio-format-vm-candidate.elf';c[c.index('-o')+1]=str(elf)
    for a in c:
        if Path(a).is_file():bind(a)
    run(c,'strict-current-session-link');bind(elf)
    result={k:v for k,v in old.items() if k not in ('inputs','commands')}
    result.update(outputDirectory=str(out),units=units,hotspotArchive=bind(archive),strictLink=bind(elf),runtimeImage=image['runtimeImage'],imageGateBytes=image['runtimeImage']['bytes'],imageBuild=bind(ROOT/'artifacts/java-audio-format-image-v2.json'),previousFeatureBuild=bind(ROOT/'artifacts/hotspot-xml-vm-v1.json'),preservedTargetMembers=509,changedTargetMembers=1,onlyVmSourceChange='Exact image-size constant; modern/legacy verifiers, management, signals and native implementations unchanged',commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,status='strict_linked_audio_format_image_gate_with_preserved_vm',scope='Same510-member Zero VM with exact source audio-format image size. Single primitives source constant changed,509 target members preserved. Current1.40 registry/native/GPU/input/audio link retained. No target image execution, JIT or gameplay claim.')
    for key in verified:assert binding(key)==inputs[key],key
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],report=str(target),vmMembers=510)))
if __name__=='__main__':main()
