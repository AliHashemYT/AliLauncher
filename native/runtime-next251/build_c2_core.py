"""AliLauncher by AliHashemYT: full isolated C2/Parallel HotSpot compile.

All VM translation units use a consistent COMPILER2/Parallel layout. No object
from the working C1 VM is reused or overwritten. GPL upstream notices retained.
"""
from pathlib import Path
from datetime import datetime,timezone
from concurrent.futures import ThreadPoolExecutor
import argparse,hashlib,json,subprocess
from build_c2_slice import ROOT,SOURCE,CYRENE,PIN,LLVM,bind

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--resume-receipt',type=Path);args=parser.parse_args()
    slicePath=ROOT/'artifacts/alilauncher-c2-source-slice251.json';s=json.loads(slicePath.read_text())
    assert s['compiled']==9 and not s['failed']
    for r in s['units']:assert bind(r['source']['path'])==r['source']
    hs=SOURCE/'src/hotspot';generated=Path(s['outputDirectory'])/'generated'
    base=json.loads((ROOT/'artifacts/hotspot-c1-orbis-core-v5.json').read_text());old=base['units'][0]['command'];flags=old[:old.index('-c')]
    flags=[v for v in flags if v not in ['-DCOMPILER1','-DCLIENT','-DBSD','-DINCLUDE_PARALLELGC=0']]
    flags=[v.replace(str(ROOT/'.deps/openjdk17-bsd'),str(SOURCE)).replace('FAMILY_bsd','FAMILY_orbis').replace('ARCH_bsd_x86','ARCH_orbis_x86').replace('CPU_bsd_x86','CPU_orbis_x86').replace('OS=_bsd','OS=_orbis').replace('os\\bsd','os\\orbis').replace('os/bsd','os/orbis').replace('bsd_x86','orbis_x86') for v in flags]
    flags=[v if not v.startswith('-DVERSION_VM_INFO=') else '-DVERSION_VM_INFO="C2 ParallelGC experimental"' for v in flags]
    flags+=['-DORBIS','-DCOMPILER2','-DINCLUDE_PARALLELGC=1','-I',str(generated),'-I',str(generated/'adfiles')]
    out=Path('G:/OrbisCraft-Builds/alilauncher-c2-core')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    units={}
    oldRoot=ROOT/'.deps/openjdk17-bsd/src/hotspot'
    for row in base['units']:
        src=Path(row['source']['path']);rel=src.relative_to(oldRoot).as_posix() if src.is_relative_to(oldRoot) else ''
        if not rel or rel.startswith(('share/c1/','cpu/zero/','os_cpu/bsd_zero/')) or 'x86_32' in rel:continue
        if rel.startswith('os/bsd/'):rel=rel.replace('os/bsd/','os/orbis/').replace('_bsd','_orbis')
        if rel.startswith('os_cpu/bsd_x86/'):rel=rel.replace('os_cpu/bsd_x86/','os_cpu/orbis_x86/').replace('_bsd','_orbis')
        if rel.startswith('cpu/x86/c1_') or src.name.startswith('jvmci'):continue
        if (hs/rel).is_file():units[rel]=hs/rel
    for folder in ['share/opto','share/libadt','share/gc/parallel','os/orbis','os_cpu/orbis_x86','cpu/x86']:
        for src in (hs/folder).glob('*.cpp'):
            if src.name.startswith(('c1_','jvmci')) or 'x86_32' in src.name:continue
            units[src.relative_to(hs).as_posix()]=src
    # JvmFeatures.gmk excludes these two from C1, but the C2 build requires them.
    for rel in ['share/ci/bcEscapeAnalyzer.cpp','share/ci/ciTypeFlow.cpp']:
        units[rel]=hs/rel
    for src in (hs/'cpu/x86/gc/shared').glob('*.cpp'):units[src.relative_to(hs).as_posix()]=src
    # The preserved C1 "core" receipt deliberately omitted platform/bootstrap
    # units supplied by its separate adapters. A new Orbis C2 VM must compile
    # those genuine upstream units too, rather than reuse C1-layout objects.
    disabledDirs=('adlc/','c1/','cds/','jfr/','jvmci/','gc/g1/','gc/z/','gc/shenandoah/','gc/epsilon/')
    disabledFiles=set('jvmtiGetLoadedClasses.cpp jvmtiThreadState.cpp jvmtiExtensions.cpp jvmtiImpl.cpp jvmtiManageCapabilities.cpp jvmtiRawMonitor.cpp jvmtiUtil.cpp jvmtiTrace.cpp jvmtiCodeBlobEvents.cpp jvmtiEnv.cpp jvmtiRedefineClasses.cpp jvmtiEnvBase.cpp jvmtiEnvThreadState.cpp jvmtiTagMap.cpp jvmtiEventController.cpp evmCompat.cpp jvmtiExport.cpp jvmtiClassFileReconstituter.cpp jvmtiTagMapTable.cpp vmStructs.cpp jniCheck.cpp classLoaderDataShared.cpp classLoaderExt.cpp systemDictionaryShared.cpp memBaseline.cpp memReporter.cpp mallocTracker.cpp virtualMemoryTracker.cpp nmtCommon.cpp memTracker.cpp nmtDCmd.cpp mallocSiteTable.cpp threadStackTracker.cpp compilerEvent.cpp semaphore_posix.cpp'.split())
    for folder in ['share','os/posix','cpu/x86/gc/parallel','cpu/x86/gc/serial']:
        for src in (hs/folder).rglob('*.cpp'):
            rel=src.relative_to(hs).as_posix()
            if folder=='share' and rel[6:].startswith(disabledDirs):continue
            if '/c1/' in rel or '/zero/' in rel or '/gc/z/' in rel:continue
            if src.name in disabledFiles:continue
            units[rel]=src
    originalManagement=hs/'share/services/management.cpp'
    management=out/'management-no-nmt.cpp'
    text=originalManagement.read_text(encoding='utf8')
    registration='  DCmdFactory::register_DCmdFactory(new DCmdFactoryImpl<NMTDCmd>(full_export, true, false));'
    assert text.count(registration)==1
    # Keep all upstream notices. NMT is deliberately off in this consistent
    # VM; its diagnostic command must follow the same feature guard.
    management.write_text(text.replace(registration,'#if INCLUDE_NMT\n'+registration+'\n#endif'),encoding='utf8')
    units['share/services/management.cpp']=management
    for src in (generated/'adfiles').glob('*.cpp'):units['generated/'+src.name]=src
    reused={}
    if args.resume_receipt:
        oldReport=json.loads(args.resume_receipt.read_text());assert oldReport['cyreneCommit']==PIN
        for row in oldReport['units']:
            if not row['exitCode'] and row['source']['path'] in {str(p.resolve()) for p in units.values()}:
                assert bind(row['source']['path'])==row['source'] and bind(row['object']['path'])==row['object']
                assert row['command'][:row['command'].index('-c')]==flags
                reused[row['source']['path']]=row
    def compile_unit(item):
        rel,src=item;obj=out/(rel.replace('/','-')[:-4]+'.o');cmd=[*flags,'-c',str(src),'-o',str(obj)]
        if str(src.resolve()) in reused:return reused[str(src.resolve())]
        try:p=subprocess.run(cmd,cwd=out,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=240);code=p.returncode;text=p.stdout+p.stderr
        except subprocess.TimeoutExpired:code=124;text='Target compile timeout'
        log=obj.with_suffix('.log');log.write_bytes(text.encode('utf8'));row=dict(member=obj.name,source=bind(src),command=cmd,exitCode=code,log=bind(log))
        if not code:row['object']=bind(obj)
        print(json.dumps(dict(unit=rel,code=code)),flush=True);return row
    with ThreadPoolExecutor(max_workers=6) as pool:rows=list(pool.map(compile_unit,sorted(units.items())))
    failed=[r for r in rows if r['exitCode']];archive=None
    if not failed:
        ar=out/'libhotspot-orbis-c2-parallel.a';rsp=out/'archive.rsp';rsp.write_text('\n'.join('"'+r['object']['path'].replace('\\','/')+'"'for r in rows),encoding='utf8')
        subprocess.run([LLVM/'llvm-ar.exe','rcs',ar,'@'+str(rsp)],check=True);archive=bind(ar)
    result=dict(schema=1,status='actual_isolated_C2_ParallelGC_compilation_not_console_execution',cyreneCommit=PIN,sourceBase=s['upstreamBase'],slice=bind(slicePath),outputDirectory=str(out),units=rows,compiled=len(rows)-len(failed),failed=len(failed),archive=archive,
        sourceLicense=bind(SOURCE/'LICENSE'),workingC1ArchiveChanged=False,linkedExecutable=False,physicalPS4Tested=False)
    target=ROOT/'artifacts/alilauncher-c2-core251.json';target.write_bytes((json.dumps(result,indent=2)+'\n').encode('utf8'));print(target,flush=True)

if __name__=='__main__':main()
