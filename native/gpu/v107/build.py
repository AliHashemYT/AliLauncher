"""Compile the smaller traced probe and strict-link the unchanged native driver."""
from datetime import datetime,timezone
import hashlib,json,os,re,subprocess,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
SDK=ROOT/'.deps/openorbis-0.5.4';LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def bind(path):
    p=Path(path).resolve()
    with p.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    return {'path':str(p),'bytes':p.stat().st_size,'sha256':sha}
def main():
    prior_path=ROOT/'artifacts/gpu-prototype-link.json';prior=json.loads(prior_path.read_text())
    driver_report=ROOT/'artifacts/gpu-prototype-build.json';driver=json.loads(driver_report.read_text())
    inputs={};commands=[]
    def checked(row):
        actual=bind(row['path'])
        if actual!=row:raise ValueError('Changed strict-link input: '+row['path'])
        inputs[row['path']]=row
    for row in prior['inputs']:checked(row)
    for row in [*[bind(SDK/'include'/h) for h in ['orbis/Sysmodule.h','orbis/_types/sysmodule.h','orbis/SystemService.h','orbis/libkernel.h','orbis/_types/kernel.h']],driver['driverArchive'],bind(driver_report),bind(prior_path),bind(__file__),bind(HERE/'main.c'),bind(HERE/'probe.c'),bind(HERE/'trace.h'),bind(HERE/'fault.c'),bind(HERE/'fault.h'),bind(HERE/'submission.c'),bind(HERE/'module_shape.h'),bind(ROOT/'native/openjdk/orbis_signal_context.cpp'),bind(ROOT/'native/openjdk/orbis_signal_context.h')]:checked(row)
    fetch=json.loads((ROOT/'artifacts/gpu-source-fetch.json').read_text());sources={r['name']:Path(r['directory']) for r in fetch['sources']}
    compat=sources['orbis-compat'];mesa=sources['mesa-ps4'];kit=sources['orbis-porting-kit']
    out=Path('D:/PS4-Java-Builds/gpu-v107')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    build_id=str(uuid.uuid4());header=out/'identity.h'
    header.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+driver['driverArchive']['sha256']+'"\n')
    checked(bind(header))
    old_probe_paths={r['path'] for r in driver['probeObjects']}
    old_probe_header=next(Path(r['path']) for r in driver['inputs'] if Path(r['path']).name=='probe_shaders.h');checked(bind(old_probe_header))
    def run(argv,name):
        argv=list(map(str,argv));checked(bind(argv[0]));env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
        p=subprocess.run(argv,env=env,capture_output=True,text=True,errors='replace',timeout=180);log=out/(name+'.log');log.write_text(p.stdout+p.stderr)
        commands.append({'command':argv,'exitCode':p.returncode,'log':bind(log)})
        if p.returncode:raise ValueError(name+' failed: '+str(log))
        return p.stdout
    report={'schema':1,'status':'gpu_v107_build_pending','appVersion':'1.07','buildId':build_id,'driverBuildReport':bind(driver_report),'baselineLinkReport':bind(prior_path),
      'driverArchive':driver['driverArchive'],'inputs':[],'commands':commands,'outputDirectory':str(out),'requestedWorkerStackBytes':8388608,
      'extensionScratchOnHeap':True,'nativeDriverUnchanged':True,'consoleTested':False,'gpuAccelerated':False,'nativePlay':False}
    try:
        objs=[]
        for name in ['main.c','probe.c','fault.c','submission.c','context.cpp']:
            target=out/(name+'.o')
            run([LLVM/('clang++.exe' if name=='context.cpp' else 'clang.exe'),'--target=x86_64-pc-freebsd12-elf',('-std=c++17' if name=='context.cpp' else '-std=gnu11'),'-O2','-g','-fPIC','-fno-stack-protector','-Wframe-larger-than=8192','-Werror','-fstack-usage',
              '-D__ORBIS__=1','-D__PS4__=1','-D_BSD_SOURCE=1','-D_GNU_SOURCE=1','-isysroot',SDK,'-isystem',compat/'include','-isystem',SDK/'include',
              '-I',mesa/'include','-I',ROOT/'native/gpu','-I',old_probe_header.parent,'-I',out,'-c',(ROOT/'native/openjdk/orbis_signal_context.cpp' if name=='context.cpp' else HERE/name),'-o',target],'compile-'+name)
            objs.append(bind(target));checked(objs[-1])
        old_link=next(c['command'] for c in prior['commands'] if '-pie' in c['command'] and '--no-undefined' in c['command'])
        link=[]
        elf=out/'ps4-java-gpu-v107.elf'
        for value in old_link:
            if value in old_probe_paths:continue
            if value==prior['probeExecutable']['path']:value=str(elf)
            link.append(value)
        link.insert(link.index('-o'),'-lSceSysmodule')
        checked(bind(SDK/'lib/libSceSysmodule.so'))
        link[1:1]=['--wrap=sceGnmFlushGarlic','--wrap=sceGnmSubmitCommandBuffers','--wrap=mesa_log','--wrap=sceGnmAreSubmitsAllowed']+[r['path'] for r in objs]
        run(link,'strict-link')
        undefined=run([LLVM/'llvm-nm.exe','-D','-u',elf],'undefined')
        dynsym=run([LLVM/'llvm-readelf.exe','--dyn-syms',elf],'dynamic-symbols')
        dynamic=run([LLVM/'llvm-readelf.exe','--dynamic',elf],'dynamic-modules')
        libs=re.findall(r'Shared library: \[([^]]+)\]',dynamic)
        if set(libs)!=set(prior['importAudit']['neededLibraries'])|{'libSceSysmodule.so'}:raise ValueError('Changed native dependency modules')
        providers=set()
        for lib in libs:
            text=run([LLVM/'llvm-nm.exe','-D','--defined-only',SDK/'lib'/lib],'provider-'+lib)
            providers.update(line.split()[-1] for line in text.splitlines() if len(line.split())>=3)
        names=[line.split()[-1] for line in undefined.splitlines() if line.split()]
        weak=[line.split()[-1] for line in dynsym.splitlines() if 'WEAK' in line and 'UND' in line]
        if sorted(weak)!=['sceKernelInternalMemoryGetAvailableSize'] or set(names)-providers-set(weak):raise ValueError('Unexpected weak or missing import provider')
        usage=[]
        for path in out.glob('*.su'):
            checked(bind(path));usage.append({'file':bind(path),'text':path.read_text()})
        if len(usage)!=5:raise ValueError('Missing compiler stack-usage reports')
        report.update(status='strict_linked_native_gpu_trace_probe',linkExitCode=0,probeExecutable=bind(elf),probeObjects=objs,identityHeader=bind(header),stackUsage=usage,
          importAudit={'neededLibraries':libs,'dynamicUndefinedCount':len(names),'optionalWeakUndefined':weak,'missingStrongProviders':[]},
          publicCrtUsed=True,softwareFallbackAllowed=False,videoOutPresented=False,openGL32Verified=False)
        checked(bind(elf))
    except Exception as error:report.update(status='gpu_v107_build_blocked',error=str(error))
    report['inputs']=list(inputs.values())
    for row in report['inputs']:checked(row)
    path=ROOT/'artifacts/gpu-trace-link-1.07.json';path.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(path.read_bytes())
    print(json.dumps({'status':report['status'],'report':str(path),**({'error':report['error']} if 'error' in report else {})}))
    return 0 if report['status']=='strict_linked_native_gpu_trace_probe' else 1
if __name__=='__main__':raise SystemExit(main())
