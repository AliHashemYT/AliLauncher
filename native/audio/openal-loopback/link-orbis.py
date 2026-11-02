"""Strict-link the real Orbis mixer with the existing public CRT/compatibility layer."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess,os,re
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
def bind(p):
    p=Path(p).resolve();return {'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def main():
    native_path=ROOT/'artifacts/openal-orbis-mixer-build.json';native=json.loads(native_path.read_text())
    assert native['status']=='compiled_native_openal_mixer_archive' and bind(native['archive']['path'])==native['archive']
    gpu_path=ROOT/'artifacts/gpu-prototype-link.json';gpu=json.loads(gpu_path.read_text())
    for row in gpu['inputs']:assert bind(row['path'])==row
    fetch=json.loads((ROOT/'artifacts/gpu-source-fetch.json').read_text());compat=Path(next(x['directory'] for x in fetch['sources'] if x['name']=='orbis-compat'))
    lock=json.loads((HERE/'sources.lock.json').read_text());source=Path(lock['source'])
    sdk=ROOT/'.deps/openorbis-0.5.4';llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
    out=Path('D:/PS4-Java-Builds/openal-orbis-link')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs=[bind(__file__),bind(HERE/'test.c'),bind(native_path),native['archive'],bind(gpu_path),*gpu['inputs']]
    commands=[];env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
    report={'schema':1,'status':'native_openal_strict_link_pending','inputs':inputs,'commands':commands,'outputDirectory':str(out),'consoleTested':False,'nativeMixerExecuted':False,'nativeAudioOutBackendImplemented':False,'javaOpenALVerified':False,'nativePlay':False,'scope':'Strict link of real OpenAL Soft with public Orbis CRT/libraries and existing loopback reference. Not packaged or executed on console; no audio output or Java result.'}
    def run(argv,name):
        argv=list(map(str,argv));p=subprocess.run(argv,env=env,capture_output=True,text=True,errors='replace',timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':argv,'exitCode':p.returncode,'log':bind(log)})
        if p.returncode:raise ValueError(name+' failed: '+str(log))
        return p.stdout
    try:
        obj=out/'loopback.o';elf=out/'ps4java-openal-loopback.elf'
        run([llvm/'clang.exe','--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-fPIC','-fno-stack-protector','-D__ORBIS__=1','-D__PS4__=1','-D_BSD_SOURCE=1','-DAL_ALEXT_PROTOTYPES','-isysroot',sdk,'-isystem',compat/'include','-isystem',sdk/'include','-I',source/'include','-c',HERE/'test.c','-o',obj],'compile')
        inputs.append(bind(obj))
        old=next(c['command'] for c in gpu['commands'] if '--no-undefined' in c['command'])
        discard={x['path'] for x in json.loads(Path(gpu['buildReport']['path']).read_text())['probeObjects']}
        discard.update(x['path'] for x in gpu['inputs'] if Path(x['path']).name in ['vkloader.o','vkthunks.o'])
        driver_path=json.loads((ROOT/'artifacts/gpu-prototype-build.json').read_text())['driverArchive']['path']
        command=[str(obj)]
        for arg in old:
            if arg in discard:continue
            if arg==driver_path:arg=native['archive']['path']
            if arg==gpu['probeExecutable']['path']:arg=str(elf)
            command.append(arg)
        # The linker executable must be first; the extra object precedes archives.
        command[0],command[1]=command[1],command[0]
        run(command,'strict-link')
        dynamic=run([llvm/'llvm-readelf.exe','--dynamic',elf],'dynamic');undefined=run([llvm/'llvm-nm.exe','-D','-u',elf],'undefined')
        libs=re.findall(r'Shared library: \[([^]]+)\]',dynamic);providers=set()
        for lib in libs:
            text=run([llvm/'llvm-nm.exe','-D','--defined-only',sdk/'lib'/lib],'provider-'+lib)
            providers.update(line.split()[-1] for line in text.splitlines() if len(line.split())>=3)
        names={line.split()[-1] for line in undefined.splitlines() if line.split()}
        # Strong imports must have public SDK stubs; preserve the existing optional weak query.
        symbols=run([llvm/'llvm-readelf.exe','--dyn-syms',elf],'symbols')
        weak={line.split()[-1] for line in symbols.splitlines() if 'WEAK' in line and 'UND' in line}
        assert not names-providers-weak and weak<={'sceKernelInternalMemoryGetAvailableSize'}
        report.update(status='strict_linked_native_openal_loopback',executable=bind(elf),dynamicImports=len(names),neededLibraries=libs,missingStrongProviders=[],optionalWeakUndefined=sorted(weak))
    except Exception as error:report.update(status='native_openal_strict_link_blocked',error=str(error))
    for row in inputs:assert bind(row['path'])==row
    p=ROOT/'artifacts/openal-orbis-mixer-link.json';p.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(p.read_bytes());print(json.dumps({'status':report['status'],'report':str(p),**({'error':report['error']} if 'error' in report else {})}))
    return 0 if report['status']=='strict_linked_native_openal_loopback' else 1
if __name__=='__main__':raise SystemExit(main())
