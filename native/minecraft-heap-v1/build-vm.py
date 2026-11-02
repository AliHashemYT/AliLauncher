"""Build a separate game-budget Zero VM; preserve all other archive members."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,importlib.util,json,os,re,shlex,subprocess
ROOT=Path(__file__).resolve().parents[2];LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/hotspot-minecraft-heap-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/hotspot-minecraft-heap-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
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
    bind(__file__);old=read('hotspot-ec-image-v1.json');session=read('gpu-java-window-build-1.54.json');image=read('java-minecraft-text-image-v2.json')
    assert old['imageBuild']['path'].endswith('java-ec-image-v1.json')
    for row in image['inputs']:bind(row['path'],row)
    bind(image['runtimeImage']['path'],image['runtimeImage'])
    assert session['activeJvmArchive']==old['hotspotArchive'] and old['selected']==old['compiled']==510
    for row in old['inputs']:inputs.setdefault(str(Path(row['path']).resolve()),row)
    units=[dict(u) for u in old['units']];assert len(units)==508
    for u in units:bind(u['object']['path'],u['object'])
    for row in (old['extraCpuForwarders']['object'],old['legacyVerifierObject'],old['hotspotArchive']):bind(row['path'],row)
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    def run(c,name):
        c=list(map(str,c));bind(c[0]);execution=c;response=None
        if '-pie' in c or len(subprocess.list2cmdline(c))>24000:
            response=out/(name+'.rsp');args=[s.replace('\\','/') for s in c[1:]];response.write_text('\n'.join(subprocess.list2cmdline([a]) for a in args)+'\n');assert shlex.split(response.read_text())==args;bind(response);execution=[c[0],'@'+str(response)]
        p=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=240);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,executionCommand=execution,responseFile=bind(response) if response else None,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log)
        for line in p.stderr.splitlines():
            m=re.fullmatch(r'\.+ (.+)',line)
            if m and Path(m[1]).is_file():bind(m[1])
        return p.stdout
    replacements={
        'zero-hotspot-primitives.o': [
            ('const uint64_t pinned_image_bytes = '+str(old['imageGateBytes'])+'ULL;', 'const uint64_t pinned_image_bytes = '+str(image['runtimeImage']['bytes'])+'ULL;'),
            ('const uint64_t probe_heap_bytes = 128ULL * 1024ULL * 1024ULL;', 'const uint64_t probe_heap_bytes = 1024ULL * 1024ULL * 1024ULL;'),
            ('const uint64_t max_ram_policy_bytes = 256ULL * 1024ULL * 1024ULL;', 'const uint64_t max_ram_policy_bytes = 2048ULL * 1024ULL * 1024ULL;'),
            ('const uint64_t max_metaspace_policy_bytes = 64ULL * 1024ULL * 1024ULL;', 'const uint64_t max_metaspace_policy_bytes = 128ULL * 1024ULL * 1024ULL;'),
            ('MaxRAM=256m/Xmx128m/CompressedClassSpaceSize=16m/MaxMetaspaceSize=64m', 'MaxRAM=2048m/Xmx1024m/CompressedClassSpaceSize=16m/MaxMetaspaceSize=128m')],
        'orbis_memory_audit.o': [
            ('const size_t maximum_bytes = 128U * 1024U * 1024U;', 'const size_t maximum_bytes = 1024U * 1024U * 1024U;')]
    }
    patches=[]
    for member,changes in replacements.items():
        unit=next(u for u in units if u['member']==member);previous=bind(unit['source']['path'],unit['source']);text=Path(previous['path']).read_text()
        for before,after in changes:assert text.count(before)==1,before;text=text.replace(before,after)
        source=out/Path(previous['path']).name;source.write_text(text);bind(source);obj=out/member
        c=list(unit['command']);c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(obj);run(c,'compile-'+member)
        unit.update(source=bind(source),object=bind(obj),command=c,exitCode=0,log=commands[-1]['log']);patches.append(dict(member=member,previous=previous,current=bind(source),changes=[dict(before=a,after=b) for a,b in changes]))
    patch=out/'ec-image-gate-patches.json';patch.write_text(json.dumps(dict(sources=patches),indent=2)+'\n');bind(patch)
    archive=out/'libhotspot-zero-ec-image.a';run([LLVM/'llvm-ar.exe','rcs',archive,*[u['object']['path'] for u in units],old['extraCpuForwarders']['object']['path'],old['legacyVerifierObject']['path']],'archive-preserved-vm');bind(archive)
    helper=ROOT/'native/openjdk/build-zero-runtime.py';bind(helper);spec=importlib.util.spec_from_file_location('heap128_archive_parser',helper);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    before=module.archive_member_hashes(old['hotspotArchive']['path']);after=module.archive_member_hashes(archive)
    changed=sorted(k for k in before if before[k]!=after.get(k));assert set(before)==set(after) and len(after)==510 and changed==sorted(replacements) and len(changed)==2
    c=list(next(r['command'] for r in session['commands'] if '-pie' in r['command']));assert c.count(old['hotspotArchive']['path'])==1;c[c.index(old['hotspotArchive']['path'])]=str(archive)
    elf=out/'ec-image-vm-link-only.elf';c[c.index('-o')+1]=str(elf)
    for arg in c:
        if Path(arg).is_file():bind(arg)
    run(c,'strict-current-session-link');bind(elf)
    result={k:v for k,v in old.items() if k not in ('inputs','commands')}
    result.update(status='strict_linked_minecraft_budget_vm_pending_policy_tests_and_console',outputDirectory=str(out),units=units,hotspotArchive=bind(archive),strictLink=bind(elf),previousFeatureBuild=bind(ROOT/'artifacts/hotspot-heap128-v1.json'),preservedTargetMembers=508,changedTargetMembers=2,changedMembers=changed,archiveMemberHashes=after,imageGatePatch=bind(patch),runtimeImage=image['runtimeImage'],imageGateBytes=image['runtimeImage']['bytes'],imageBuild=bind(ROOT/'artifacts/java-minecraft-text-image-v2.json'),maxHeapMiB=1024,maxRamPolicyMiB=2048,mappingAuditMaximumMiB=1024,maxMetaspaceMiB=128,metadataLimitsUnchanged=False,javaImageChanged=True,jitEnabled=False,onlyVmSourceChange='New source text image size, explicit heap1024/RAM2048/metaspace128 and bounded mapping ceiling1024MiB; verifiers, management, signals and508 other members preserved',commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,scope='Separate510-member Zero VM for actual game startup. Two changed members;508 preserved byte-identical. Strict154 link checks ABI only and retains old bootstrap flags, so it must not be run as a console candidate. New policy tests/bootstrap/image checks are required.')
    for key in verified:assert binding(key)==inputs[key],key
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],report=str(target),preservedMembers=508)))
if __name__=='__main__':main()
