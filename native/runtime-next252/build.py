"""AliLauncher by AliHashemYT. Isolated fix for the physical2.51 SIGFPE.

Compile the actual signal handler with a narrow native-BSD divide decoder,
replace one layout-identical C2 archive member, then strict-link/convert using
the preserved251 native recipe. No game/C1/provider bytes are overwritten.
"""
from pathlib import Path
from datetime import datetime,timezone
import importlib.util,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'native/runtime-next251'))
from build_c2_slice import LLVM,bind

def main():
    corePath=ROOT/'artifacts/alilauncher-c2-core251.json';core=json.loads(corePath.read_text());assert core['failed']==0
    assert bind(core['archive']['path'])==core['archive']
    out=Path('G:/OrbisCraft-Builds/c2-runtime252')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[]
    def run(c,label):
        c=list(map(str,c));p=subprocess.run(c,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=240);log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));print(label,p.returncode,flush=True);assert not p.returncode,str(log);return p.stdout
    exe=out/'fpe-reference.exe';run([LLVM/'clang++.exe','-std=c++17','-O2','-static',HERE/'fpe_reference.cpp','-o',exe],'compile-actual-signal-code-policy');summary=json.loads(run([exe],'execute-native-divide-code-and-opcode-matrix'))
    row=next(r for r in core['units']if r['member']=='os_cpu-orbis_x86-os_orbis_x86.o');assert bind(row['source']['path'])==row['source']
    source=Path(row['source']['path']).read_text(encoding='utf8');anchor='(info->si_code == FPE_INTDIV || info->si_code == FPE_FLTDIV'
    assert source.count(anchor)==1
    source=source.replace(anchor,'(ali252_implicit_idiv(info->si_code, reinterpret_cast<const unsigned char*>(pc), 3) || info->si_code == FPE_FLTDIV')
    source='#include "orbis_fpe.h"\n'+source
    generated=out/'os_orbis_x86.cpp';generated.write_text(source,encoding='utf8');obj=out/row['member'];command=list(row['command']);command[1:1]=['-I',str(HERE)];command[command.index('-c')+1]=str(generated);command[command.index('-o')+1]=str(obj);run(command,'compile-real-Orbis-HotSpot-signal-handler')
    import shutil
    archive=out/'libhotspot-orbis-c2-parallel.a';shutil.copyfile(core['archive']['path'],archive);run([LLVM/'llvm-ar.exe','r',archive,obj],'replace-only-C2-signal-handler-member')
    oldMembers=run([LLVM/'llvm-ar.exe','t',core['archive']['path']],'baseline-member-list');newMembers=run([LLVM/'llvm-ar.exe','t',archive],'patched-member-list');assert oldMembers==newMembers
    # Verify the complete unchanged member set; one native handler changes.
    rows=list(core['units']);rows=[dict(r,source=bind(generated),object=bind(obj),command=command,exitCode=0)if r is row else r for r in rows]
    recipe=out/'core252.json';recipe.write_text(json.dumps(dict(core,archive=bind(archive),units=rows,outputDirectory=str(out)),indent=2)+'\n',encoding='utf8')
    builder=ROOT/'native/runtime-next251/build_c2_prx.py';text=builder.read_text(encoding='utf8')
    text=text.replace("ROOT/'artifacts/alilauncher-c2-core251.json'",'Path('+repr(str(recipe))+')').replace("'G:/OrbisCraft-Builds/c2-prx251'","'G:/OrbisCraft-Builds/c2-prx252'").replace('alilauncher-c2-prx251.json','alilauncher-c2-prx252.json')
    exec(compile(text,str(builder),'exec'),{'__file__':str(builder),'__name__':'__main__'})
    prx=json.loads((ROOT/'artifacts/alilauncher-c2-prx252.json').read_text());assert prx['status']=='native_C2_Parallel_PRX_built_not_PS4_loaded'
    result=dict(schema=1,status='physical251_failure_repaired_native_rebuild_not_PS4_verified',baseline=bind(corePath),patchedCore=bind(recipe),prxReceipt=bind(ROOT/'artifacts/alilauncher-c2-prx252.json'),commands=commands,hostGuard=summary,signalHandlerOnlyChanged=True,upstreamFpeFloatBranchPreserved=True,javaThreadGuardPreserved=True,implicitExceptionContinuationPreserved=True,physicalPS4Tested=False,sources=[bind(p)for p in [Path(__file__),HERE/'orbis_fpe.h',HERE/'fpe_reference.cpp',generated]])
    target=ROOT/'artifacts/alilauncher-c2-runtime252.json';target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(target)
if __name__=='__main__':main()
