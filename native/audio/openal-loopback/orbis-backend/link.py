"""Strict Orbis link of real registered backend and compile-only smoke harness."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess,os,re
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).parent
def bind(p):
    p=Path(p).resolve()
    with p.open('rb') as f:s=hashlib.file_digest(f,'sha256').hexdigest()
    return {'path':str(p),'bytes':p.stat().st_size,'sha256':s}
def main():
    buildPath=ROOT/'artifacts/openal-audioout-orbis-build.json';build=json.loads(buildPath.read_text());assert build['status']=='compiled_native_openal_audioout_backend' and bind(build['archive']['path'])==build['archive']
    for row in build['inputs']+build['upstreamSourceFiles']:assert bind(row['path'])==row
    priorPath=ROOT/'artifacts/openal-orbis-mixer-link.json';prior=json.loads(priorPath.read_text());assert prior['status']=='strict_linked_native_openal_loopback'
    for row in prior['inputs']:assert bind(row['path'])==row
    fetch=json.loads((ROOT/'artifacts/gpu-source-fetch.json').read_text());compat=Path(next(x['directory'] for x in fetch['sources'] if x['name']=='orbis-compat'))
    lock=json.loads((HERE.parent/'sources.lock.json').read_text());sdk=ROOT/'.deps/openorbis-0.5.4';llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
    out=Path('D:/PS4-Java-Builds/openal-audioout-link')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs=[bind(__file__),bind(HERE/'native_smoke.c'),bind(buildPath),build['archive'],bind(priorPath),*prior['inputs'],bind(sdk/'lib/libSceAudioOut.so'),bind(sdk/'lib/libSceSysmodule.so')];commands=[];env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
    report={'schema':1,'status':'openal_audioout_link_pending','inputs':inputs,'commands':commands,'outputDirectory':str(out),'nativeAudioOutBackendImplemented':True,'consoleTested':False,'nativeBackendExecuted':False,'audibleToneConfirmed':False,'javaOpenALVerified':False,'nativePlay':False,'scope':'Strictly linked actual OpenAL Soft factory, backend, mixer and 1.41 public PCM adapter. Smoke harness is compiled only, never executed or packaged.'}
    def run(command,name):
        command=list(map(str,command));p=subprocess.run(command,env=env,capture_output=True,text=True,errors='replace',timeout=180);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':command,'exitCode':p.returncode,'log':bind(log)})
        if p.returncode:raise ValueError(name+' failed: '+str(log))
        return p.stdout
    try:
        obj=out/'smoke.o';elf=out/'ps4java-openal-audioout.elf'
        run([llvm/'clang.exe','--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-fPIC','-fno-stack-protector','-D__ORBIS__=1','-D__PS4__=1','-D_BSD_SOURCE=1','-isysroot',sdk,'-isystem',compat/'include','-isystem',sdk/'include','-I',Path(lock['source'])/'include','-c',HERE/'native_smoke.c','-o',obj],'compile-smoke');inputs.append(bind(obj))
        old=next(x['command'] for x in prior['commands'] if '--no-undefined' in x['command']);oldObj=next(x['path'] for x in prior['inputs'] if Path(x['path']).name=='loopback.o');oldArchive=json.loads((ROOT/'artifacts/openal-orbis-mixer-build.json').read_text())['archive']['path']
        command=[str(obj) if x==oldObj else build['archive']['path'] if x==oldArchive else str(elf) if x==prior['executable']['path'] else x for x in old];command += ['-lSceAudioOut','-lSceSysmodule'];run(command,'strict-link')
        dynamic=run([llvm/'llvm-readelf.exe','--dynamic',elf],'dynamic');symbols=run([llvm/'llvm-readelf.exe','--dyn-syms',elf],'symbols');undefined=run([llvm/'llvm-nm.exe','-D','-u',elf],'undefined')
        libs=re.findall(r'Shared library: \[([^]]+)\]',dynamic);providers=set();names={line.split()[-1] for line in undefined.splitlines() if line.split()};weak={line.split()[-1] for line in symbols.splitlines() if 'WEAK' in line and 'UND' in line}
        for lib in libs:
            provider=sdk/'lib'/lib;inputs.append(bind(provider));text=run([llvm/'llvm-nm.exe','-D','--defined-only',provider],'provider-'+lib);providers.update(line.split()[-1] for line in text.splitlines() if len(line.split())>=3)
        assert not names-providers-weak and weak<={'sceKernelInternalMemoryGetAvailableSize'}
        assert 'libSceAudioOut.so' in libs and 'libSceSysmodule.so' in libs
        defined=run([llvm/'llvm-nm.exe','--defined-only',elf],'defined');assert 'OrbisAudioOutBackendFactory' in defined and 'ps4java_pcm_write' in defined and 'alcOpenDevice' in defined
        report.update(status='strict_linked_native_openal_audioout_backend',executable=bind(elf),dynamicImports=len(names),neededLibraries=libs,missingStrongProviders=[],optionalWeakUndefined=sorted(weak),nativeFirmwareApiImports=sorted(x for x in names if x.startswith('sceAudioOut') or x.startswith('sceSysmodule')))
        for row in inputs:assert bind(row['path'])==row
    except Exception as error:report.update(status='openal_audioout_link_blocked',error=str(error))
    target=ROOT/'artifacts/openal-audioout-orbis-link.json';target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps({'status':report['status'],'report':str(target),**({'error':report['error']} if 'error' in report else {})}))
    return int(report['status']=='openal_audioout_link_blocked')
if __name__=='__main__':raise SystemExit(main())
