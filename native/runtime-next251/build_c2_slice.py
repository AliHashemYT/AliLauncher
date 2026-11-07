"""AliLauncher — created and maintained by AliHashemYT.

Compile genuine Cyrene/OpenJDK C2 and ParallelGC sources in an isolated tree.
Never mixes new-layout objects into the working C1 archive. Upstream GPLv2
notices remain in the source checkout. A compiled slice is NOT a running JVM.
"""
from pathlib import Path
from datetime import datetime,timezone
from concurrent.futures import ThreadPoolExecutor
import hashlib,json,subprocess

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).parent
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
SOURCE=Path('G:/OrbisCraft-Builds/alilauncher-c2-upstream17')
CYRENE=Path('G:/OrbisCraft-Builds/cyrene-jdk-study')
PIN='82edc43c2020f675d44d133d6f27f5d28e675be9'

def bind(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=CYRENE,text=True).strip()==PIN
    lock=json.loads((CYRENE/'versions.lock.json').read_text());patch=CYRENE/lock['versions']['17']['patches'][0]['file']
    canonicalPatch=subprocess.check_output(['git','show','HEAD:'+lock['versions']['17']['patches'][0]['file']],cwd=CYRENE)
    assert hashlib.sha256(canonicalPatch).hexdigest()==lock['versions']['17']['patches'][0]['sha256']
    out=Path('G:/OrbisCraft-Builds/alilauncher-c2-source-slice')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    commands=[]
    def run(c,label,timeout=300):
        c=list(map(str,c));p=subprocess.run(c,cwd=out,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=timeout)
        log=out/(label+'.log');log.write_bytes((p.stdout+p.stderr).encode('utf8'));row=dict(command=c,exitCode=p.returncode,log=bind(log));commands.append(row)
        print(label,p.returncode,flush=True);return row
    hs=SOURCE/'src/hotspot';adlc=out/'adlc.exe'
    hostSources=[*sorted((hs/'share/adlc').glob('*.cpp')),hs/'share/opto/opcodes.cpp']
    host=run([LLVM/'clang++.exe','-std=c++14','-O2','-static','-DAMD64','-DASSERT','-I',hs/'share',*hostSources,'-o',adlc],'compile-genuine-host-adlc')
    result=dict(schema=1,cyreneCommit=PIN,upstreamBase=lock['versions']['17']['base'],patch=bind(patch),sourceLicense=bind(SOURCE/'LICENSE'),outputDirectory=str(out),commands=commands,sourceOnly=True,linkedVM=False,physicalPS4Tested=False,workingRuntimeChanged=False)
    def save():
        path=ROOT/'artifacts/alilauncher-c2-source-slice251.json';path.write_bytes((json.dumps(result,indent=2)+'\n').encode('utf8'));print(path,flush=True)
    if host['exitCode']:save();return
    generated=out/'generated/adfiles';generated.mkdir(parents=True)
    combined=generated/'all.ad'
    adSources=[hs/'cpu/x86/x86_64.ad',hs/'cpu/x86/x86.ad',hs/'os_cpu/orbis_x86/orbis_x86.ad']
    adSources=[p for p in adSources if p.exists()]
    combined.write_bytes(b'\n'.join(p.read_bytes() for p in adSources))
    row=run([adlc,'-q','-T','-D_ALLBSD_SOURCE=1','-D_BSDONLY_SOURCE','-DAMD64=1','-D_LP64=1',combined,'-c'+str(generated/'ad_x86.cpp'),'-h'+str(generated/'ad_x86.hpp'),'-a'+str(generated/'dfa_x86.cpp'),'-v'+str(generated/'adGlobals_x86.hpp')],'generate-genuine-amd64-c2-tables')
    if row['exitCode']:save();return
    baseline=json.loads((ROOT/'artifacts/hotspot-c1-orbis-core-v5.json').read_text())
    c=baseline['units'][0]['command'];flags=c[:c.index('-c')]
    flags=[s for s in flags if s not in ['-DCOMPILER1','-DCLIENT','-DBSD','-DINCLUDE_PARALLELGC=0']]
    flags=[s.replace(str(ROOT/'.deps/openjdk17-bsd'),str(SOURCE)).replace('FAMILY_bsd','FAMILY_orbis').replace('ARCH_bsd_x86','ARCH_orbis_x86').replace('CPU_bsd_x86','CPU_orbis_x86').replace('OS=_bsd','OS=_orbis').replace('os\\bsd','os\\orbis').replace('os/bsd','os/orbis').replace('bsd_x86','orbis_x86') for s in flags]
    flags+=['-DORBIS','-DCOMPILER2','-DINCLUDE_PARALLELGC=1','-I',str(out/'generated'),'-I',str(generated)]
    selected=['share/opto/c2compiler.cpp','share/opto/compile.cpp','share/opto/loopTransform.cpp','share/gc/parallel/parallelScavengeHeap.cpp','share/gc/parallel/psScavenge.cpp','share/gc/parallel/psParallelCompact.cpp','cpu/x86/c2_MacroAssembler_x86.cpp','os/orbis/os_orbis.cpp','os_cpu/orbis_x86/os_orbis_x86.cpp']
    def compile_unit(relative):
        src=hs/relative;obj=out/(relative.replace('/','-')+'.o');row=run([*flags,'-c',src,'-o',obj],relative.replace('/','-'))
        row.update(source=bind(src));
        if not row['exitCode']:row['object']=bind(obj)
        return row
    with ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(compile_unit,selected))
    result.update(units=rows,compiled=sum(not r['exitCode'] for r in rows),failed=sum(bool(r['exitCode']) for r in rows),generated=[bind(p)for p in generated.iterdir() if p.is_file()])
    save()

if __name__=='__main__':main()
