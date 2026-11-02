"""Compile scoped game-heap hooks; preserve509 of510 accepted VM members."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,importlib.util,json,os,re,shlex,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def edit(text,a,b):
    assert text.count(a)==1,(a,text.count(a));return text.replace(a,b)
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main():
    target=ROOT/'artifacts/hotspot-game-direct-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/hotspot-game-direct-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};verified=set();commands=[]
    def bind(p,expected=None):
        key=str(Path(p).resolve())
        if key not in verified:
            row=binding(p);assert key not in inputs or inputs[key]==row,key;inputs[key]=row;verified.add(key)
        if expected:assert inputs[key]==expected,key
        return inputs[key]
    def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
    bind(__file__);old=read('hotspot-ec-image-v1.json');session=read('gpu-java-window-build-1.55.json');image=read('java-minecraft-text-image-v2.json')
    core=read('minecraft-direct-heap-reference-v1.json');glue=read('minecraft-direct-glue-reference-v1.json')
    assert core['checks']==101 and glue['unchangedProductionFunctionBodies'] and glue['firstNativeFailurePreservedAcrossCleanup']
    for row in old['inputs']:inputs.setdefault(str(Path(row['path']).resolve()),row)
    units=[dict(u) for u in old['units']];assert len(units)==508
    for u in units:bind(u['object']['path'],u['object'])
    for row in [core['source'],core['header'],glue['source'],glue['header'],old['extraCpuForwarders']['object'],old['legacyVerifierObject'],old['hotspotArchive'],image['runtimeImage']]:bind(row['path'],row)
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    def run(c,name):
        c=list(map(str,c));bind(c[0]);execution=c;response=None
        if '-pie' in c or len(subprocess.list2cmdline(c))>24000:
            response=out/(name+'.rsp');values=[x.replace('\\','/') for x in c[1:]];response.write_text('\n'.join(subprocess.list2cmdline([x]) for x in values)+'\n');assert shlex.split(response.read_text())==values;bind(response);execution=[c[0],'@'+str(response)]
        p=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=240);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,executionCommand=execution,responseFile=bind(response) if response else None,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log)
        for line in p.stderr.splitlines():
            m=re.fullmatch(r'\.+ (.+)',line)
            if m and Path(m[1]).is_file():bind(m[1])
    backend=[]
    template=next(row['command'] for row in session['commands'] if '-c' in row['command'] and Path(row['command'][row['command'].index('-c')+1]).name=='session.cpp')
    for name in ('direct_heap.cpp','orbis_heap.cpp'):
        src=HERE/name;obj=out/(src.stem+'.o');c=list(template);c[1:1]=['-I',str(HERE),'-I',str(ROOT/'native/ps4')];c[c.index('-c')+1]=str(src);c[c.index('-o')+1]=str(obj);bind(src);run(c,'compile-'+src.stem);backend.append(dict(source=bind(src),object=bind(obj),command=c))
    unit=next(u for u in units if u['member']=='zero-hotspot-primitives.o');previous=bind(unit['source']['path'],unit['source']);text=Path(previous['path']).read_text()
    text='#include "orbis_heap.h"\nextern "C" __attribute__((weak,noinline)) void ps4java_game_heap_stage(const char*) {}\n'+text
    changes=[('const uint64_t pinned_image_bytes = '+str(old['imageGateBytes'])+'ULL;','const uint64_t pinned_image_bytes = '+str(image['runtimeImage']['bytes'])+'ULL;'),
        ('const uint64_t probe_heap_bytes = 128ULL * 1024ULL * 1024ULL;','const uint64_t probe_heap_bytes = 1024ULL * 1024ULL * 1024ULL;\nconst uint64_t probe_audit_bytes = 128ULL * 1024ULL * 1024ULL;'),
        ('const uint64_t max_ram_policy_bytes = 256ULL * 1024ULL * 1024ULL;','const uint64_t max_ram_policy_bytes = 2048ULL * 1024ULL * 1024ULL;'),
        ('const uint64_t max_metaspace_policy_bytes = 64ULL * 1024ULL * 1024ULL;','const uint64_t max_metaspace_policy_bytes = 128ULL * 1024ULL * 1024ULL;'),
        ('MaxRAM=256m/Xmx128m/CompressedClassSpaceSize=16m/MaxMetaspaceSize=64m','MaxRAM=2048m/Xmx1024m/CompressedClassSpaceSize=16m/MaxMetaspaceSize=128m')]
    for a,b in changes:text=edit(text,a,b)
    extract=load(ROOT/'native/openjdk/prepare-source.py','direct_heap_source_extract');bind(ROOT/'native/openjdk/prepare-source.py')
    before=extract.extract_function(text,'bool bounded_mapping_passed(');after=before.replace('probe_heap_bytes','probe_audit_bytes');assert before!=after;text=edit(text,before,after)
    text=edit(text,'ps4jvm_audit_bounded_mapping(probe_heap_bytes,','ps4jvm_audit_bounded_mapping(probe_audit_bytes,')
    text=edit(text,'  if (zero_state.mapping_code) return JNI_ERR;\n  enter_zero_stage(4);','  if (zero_state.mapping_code) return JNI_ERR;\n  ps4java_game_heap_stage("Game direct-memory audit begin");\n  const int direct_heap_code = ps4java_game_heap_audit(probe_heap_bytes);\n  ps4java_game_heap_stage("Game direct-memory audit returned");\n  if (direct_heap_code) { startup_state.memory_code = direct_heap_code; return JNI_ERR; }\n  enter_zero_stage(4);')
    text=edit(text,'static_cast<char*>(ps4j_reserve(bytes))','static_cast<char*>(ps4java_game_reserve(bytes))')
    assert text.count('ps4j_protect(')==2;text=text.replace('ps4j_protect(','ps4java_game_protect(')
    text=edit(text,'return ps4j_release(addr, bytes) == 0;','return ps4java_game_release(addr, bytes) == 0;')
    before=extract.extract_function(text,'char* os::pd_attempt_reserve_memory_at(')
    after='''char* os::pd_attempt_reserve_memory_at(char* addr, size_t bytes, bool executable) {
    return static_cast<char*>(ps4java_game_attempt_reserve_at(addr, bytes));
}''';text=edit(text,before,after)
    before=extract.extract_function(text,'bool os::pd_uncommit_memory(')
    after='''bool os::pd_uncommit_memory(char* addr, size_t bytes, bool executable) {
    const int code = ps4java_game_uncommit(addr, bytes);
    if (code) errno = code;
    return code == 0;
}''';text=edit(text,before,after)
    source=out/'zero-hotspot-primitives-game-direct.cpp';source.write_text(text);bind(source);obj=out/unit['member']
    c=list(unit['command']);c[1:1]=['-I',str(HERE)];c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(obj);run(c,'compile-owned-game-vm-hooks')
    unit.update(source=bind(source),object=bind(obj),command=c,exitCode=0,log=commands[-1]['log'])
    archive=out/'libhotspot-zero-game-direct.a';run([LLVM/'llvm-ar.exe','rcs',archive,*[u['object']['path'] for u in units],old['extraCpuForwarders']['object']['path'],old['legacyVerifierObject']['path']],'archive-preserved-vm');bind(archive)
    parser=load(ROOT/'native/openjdk/build-zero-runtime.py','direct_heap_archive_parser');bind(ROOT/'native/openjdk/build-zero-runtime.py')
    before=parser.archive_member_hashes(old['hotspotArchive']['path']);after=parser.archive_member_hashes(archive);changed=[k for k in before if before[k]!=after.get(k)];assert set(before)==set(after) and len(after)==510 and changed==['zero-hotspot-primitives.o']
    link=list(next(row['command'] for row in session['commands'] if '-pie' in row['command']));assert link.count(session['activeJvmArchive']['path'])==1;link[link.index(session['activeJvmArchive']['path'])]=str(archive)
    for row in backend:link.insert(link.index(str(archive)),row['object']['path'])
    elf=out/'game-direct-vm-link-only.elf';link[link.index('-o')+1]=str(elf)
    for x in link:
        if Path(x).is_file():bind(x)
    run(link,'strict-game-direct-link');bind(elf)
    patch=out/'game-direct-patch.json';patch.write_text(json.dumps(dict(previousSource=previous,currentSource=bind(source),constantChanges=changes),indent=2)+'\n');bind(patch)
    result={k:v for k,v in old.items() if k not in ('inputs','commands')}
    result.update(status='strict_linked_scoped_direct_game_heap_vm_pending_gate_tests_and_console',outputDirectory=str(out),units=units,hotspotArchive=bind(archive),strictLink=bind(elf),
        previousFeatureBuild=bind(ROOT/'artifacts/hotspot-ec-image-v1.json'),runtimeImage=image['runtimeImage'],imageGateBytes=image['runtimeImage']['bytes'],imageBuild=bind(ROOT/'artifacts/java-minecraft-text-image-v2.json'),
        maxHeapMiB=1024,maxRamPolicyMiB=2048,maxMetaspaceMiB=128,mappingAuditMaximumMiB=128,anonymousAuditMiB=128,directAuditMiB=1024,
        directBackendObjects=backend,directCoreReference=bind(ROOT/'artifacts/minecraft-direct-heap-reference-v1.json'),directGlueReference=bind(ROOT/'artifacts/minecraft-direct-glue-reference-v1.json'),
        directSourcePatch=bind(patch),preservedTargetMembers=509,changedTargetMembers=1,changedMembers=changed,archiveMemberHashes=after,
        metadataLimitsUnchanged=False,javaImageChanged=True,jitEnabled=False,onlyVmSourceChange='Explicit game budget/image, independent128MiB anonymous audit plus1024MiB owned direct audit, scoped reserve/commit/uncommit/release/guard hooks. All509 other VM archive members preserved.',
        commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,
        scope='Compile/strict ABI link only. One accepted VM member changed,509 preserved. Two separate direct backend objects use only public kernel interfaces; no global mmap/malloc override. Existing55 bootstrap is used for link shape only and does not expose new heap evidence. A new156 session/gates/console run are required.')
    for key in verified:assert binding(key)==inputs[key],key
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),preservedVmMembers=509,backendObjects=2)),flush=True)
if __name__=='__main__':main()
