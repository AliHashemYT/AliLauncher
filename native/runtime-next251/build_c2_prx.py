"""AliLauncher by AliHashemYT. Strict-link an isolated genuine C2/Parallel VM.

Uses the pinned upstream Orbis PRX adapters with their existing notices.
Never installs this experimental JVM in the working game runtime.
"""
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,sys,os
from build_c2_slice import ROOT,SOURCE,CYRENE,LLVM,PIN,bind

def main():
    corePath=ROOT/'artifacts/alilauncher-c2-core251.json';core=json.loads(corePath.read_text());assert not core['failed']
    assert bind(core['archive']['path'])==core['archive']
    sdk=ROOT/'.deps/openorbis-0.5.4';out=Path('G:/OrbisCraft-Builds/c2-prx251')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    commands=[];sources=[];objects=[]
    def run(c,label):
        c=list(map(str,c));p=subprocess.run(c,cwd=out,env=dict(os.environ,OO_PS4_TOOLCHAIN=str(sdk)),capture_output=True,text=True,encoding='utf8',errors='replace',timeout=180)
        log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));print(label,p.returncode,flush=True);return p.returncode
    hs=SOURCE/'src/hotspot';common=CYRENE/'common/orbis-export/tools';version=CYRENE/'versions/17/orbis-export/tools'
    flags=[LLVM/'clang.exe','--target=x86_64-pc-freebsd12-elf','-fPIC','-O2','-isysroot',sdk,'-isystem',sdk/'include','-I',common,'-include',ROOT/'native/openjdk/include/orbis_declared_compat.h']
    for src in [hs/'os_cpu/orbis_x86/bsd_orbis_x86_64.S',hs/'os_cpu/orbis_x86/safefetch_orbis_x86_64.S',common/'native_dlfcn.c',common/'orbis_tls.c',common/'orbis_initializers.c',version/'orbis_runtime.c']:
        unitFlags=flags[:-2] if src.suffix=='.S' else flags
        obj=out/(src.stem+'.o');sources.append(bind(src));code=run([*unitFlags,'-c',src,'-o',obj],'compile-'+src.stem)
        if code:break
        objects.append(obj)
    else:
        script=out/'jvm-link.x';code=run([sys.executable,common/'prepare_jvm_link.py',sdk/'link.x',script],'prepare-upstream-constructor-linker-script')
        if not code:
            elf=out/'libjvm-c2.so'
            c=[LLVM/'ld.lld.exe','--shared','--no-undefined','-soname','libjvm.so','-e','module_start','-Bsymbolic','--script',script,'-o',elf,'--whole-archive',core['archive']['path'],'--no-whole-archive',*objects,sdk/'lib/crtlib.o',*['--wrap='+f for f in ['dlopen','dlsym','dlclose','dlerror','sceKernelDebugOutText','_exit']],'-L'+str(sdk/'lib'),'--start-group','-lc++','-lc++abi','-lc','-lm','-lcompiler_rt','--end-group','-lkernel']
            # The local OpenOrbis archive is compiler-rt, named by its own
            # verified toolchain receipt rather than a foreign SDK filename.
            if not (sdk/'lib/libcompiler_rt.a').is_file():c[c.index('-lcompiler_rt')]='-lclang_rt.builtins-x86_64'
            code=run(c,'strict-no-undefined-C2-Parallel-VM-link')
    result=dict(schema=1,status='strict_link_passed_not_PS4' if not code else 'native_link_blocked',core=bind(corePath),commands=commands,sources=sources,outputDirectory=str(out),physicalPS4Tested=False,workingC1Changed=False)
    if not code:
        result['elf']=bind(elf)
        code=run([LLVM/'llvm-nm.exe','--defined-only','--extern-only','--demangle',elf],'verify-genuine-C2-Parallel-exports')
        symbols=Path(commands[-1]['log']['path']).read_text(encoding='utf8')
        for symbol in ['JNI_CreateJavaVM','orbis_configure_runtime_v2','orbis_run_initializers','C2Compiler::compile_method','PSScavenge::invoke','ParallelScavengeHeap::initialize']:assert symbol in symbols,symbol
        oelf=out/'libjvm.oelf';prx=out/'libjvm.prx'
        code=run([sdk/'bin/windows/create-fself.exe','-in',elf,'-out',oelf,'-lib',prx,'-libname','libjvm','-paid','0x3800000000000011'],'convert-native-C2-PRX')
        if not code:
            assert prx.read_bytes()[:4]==bytes.fromhex('4f153d1d');result.update(prx=bind(prx),oelf=bind(oelf),status='native_C2_Parallel_PRX_built_not_PS4_loaded')
        else:result['status']='SELF_conversion_blocked'
    if not code:
        from verify_c2_boundaries import verify
        result['boundaryAudit']=verify(elf,out)
    p=ROOT/'artifacts/alilauncher-c2-prx251.json';p.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(p)
if __name__=='__main__':main()
