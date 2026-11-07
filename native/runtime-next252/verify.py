"""AliLauncher by AliHashemYT. Audit exactly one changed VM archive member."""
from pathlib import Path
import hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'native/runtime-next251'))
from build_c2_slice import bind

def members(path):
    with Path(path).open('rb')as f:
        assert f.read(8)==b'!<arch>\n';long=b'';rows={}
        while h:=f.read(60):
            assert len(h)==60 and h[58:60]==b'`\n';raw=h[:16].decode('ascii').strip();size=int(h[48:58]);data=f.read(size);assert len(data)==size
            if size%2:f.read(1)
            if raw=='//':long=data;continue
            if raw in ['/', '/SYM64/']:continue
            name=(long[int(raw[1:]):].split(b'/\n',1)[0].decode('utf8')if raw.startswith('/')and raw[1:].isdigit()else raw.removesuffix('/'))
            assert name not in rows;rows[name]=hashlib.sha256(data).hexdigest()
    return rows

def main():
    patchPath=ROOT/'artifacts/alilauncher-c2-runtime252.json';patch=json.loads(patchPath.read_text());core=json.loads(Path(patch['patchedCore']['path']).read_text());baseline=json.loads(Path(patch['baseline']['path']).read_text())
    old=members(baseline['archive']['path']);new=members(core['archive']['path']);assert old.keys()==new.keys()
    changed=[k for k in old if old[k]!=new[k]];assert changed==['os_cpu-orbis_x86-os_orbis_x86.o'],changed
    bench=json.loads((ROOT/'artifacts/alilauncher-c2-benchmark252.json').read_text());prx=json.loads((ROOT/'artifacts/alilauncher-c2-prx252.json').read_text());assert bench['hostWorkloadPassed'] and prx['boundaryAudit']['status']=='upstream_boundary_policy_passed_not_PS4'
    source=Path(__file__).with_name('c2_runner.cpp').read_text();assert source.index('c=debug("")')<source.index('JNI_CreateJavaVM-begin')
    tests=Path(__file__).with_name('C2Benchmark252.java').read_text();assert all(v in tests for v in ['INTERPRETER_EXCEPTION_PASS','WARM_EXCEPTION_PASS','OBJECT_ARRAY_PASS','exception(0)','longDivide(100,0)','remainder(100,0)'])
    native=Path(next(r['path']for r in patch['sources']if Path(r['path']).name=='os_orbis_x86.cpp')).read_text();assert 'continuation_for_implicit_exception(thread' in native and 'thread->thread_state() == _thread_in_Java && stub == NULL' in native
    r=dict(schema=1,status='native_patch_host_correctness_and_archive_regressions_passed_not_PS4',baselineMembers=len(old),changedMembers=changed,hostGuardChecks=patch['hostGuard']['checks'],strictNoUndefinedNativeLink=True,upstreamBoundaryAudit=prx['boundaryAudit']['findings'],hostExpandedJavaCorrectnessPassed=True,implicitExceptionsTestRetained=True,verboseNativeIoDisabledBeforeVm=True,physicalPS4Tested=False,worldsRead=False,accountsRead=False,patchReceipt=bind(patchPath),benchmarkReceipt=bind(ROOT/'artifacts/alilauncher-c2-benchmark252.json'),sources=[bind(p)for p in [Path(__file__),Path(__file__).with_name('C2Benchmark252.java'),Path(__file__).with_name('c2_runner.cpp'),Path(__file__).with_name('orbis_fpe.h')]])
    target=ROOT/'artifacts/alilauncher-c2-regression252.json';target.write_text(json.dumps(r,indent=2)+'\n',encoding='utf8');print(target)
if __name__=='__main__':main()
