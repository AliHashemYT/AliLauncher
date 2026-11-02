"""Strict-link the isolated native hardware probe after RADV builds.

This compiles the matching public Vulkan loader shim, retains all driver
members, audits the resulting ELF and imports, and creates no PKG/upload.
"""
from datetime import datetime,timezone
import hashlib,json,os,subprocess,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
SDK=ROOT/'.deps/openorbis-0.5.4';LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(path):
    p=Path(path).resolve();return {'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def main():
    prior_path=ROOT/'artifacts/gpu-prototype-build.json';prior_bytes=prior_path.read_bytes();prior=json.loads(prior_bytes)
    if prior.get('gpuDriverBuilt') is not True:raise ValueError('Require complete native RADV build before linking')
    driver=prior['driverArchive'];fetch_path=ROOT/'artifacts/gpu-source-fetch.json';fetch=json.loads(fetch_path.read_text())
    sources={row['name']:Path(row['directory']) for row in fetch['sources']};kit=sources['orbis-porting-kit'];compat=sources['orbis-compat'];mesa=sources['mesa-ps4']
    out=Path('D:/PS4-Java-Builds/gpu-prototype')/datetime.now(timezone.utc).strftime('link-%Y%m%dT%H%M%S%fZ');out.mkdir()
    snapshot=out/'prior-build-report.json';snapshot.write_bytes(prior_bytes);inputs={};commands=[]
    def bind(path,expected=None):
        row=binding(path)
        if expected and row['sha256']!=expected:raise ValueError('Native GPU link input changed '+row['path'])
        inputs[row['path']]=row;return row
    def run(command,name,required=False):
        cmd=list(map(str,command));bind(cmd[0]);env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env['PATH']
        p=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=180);log=out/(name+'.log');log.write_text(p.stdout+p.stderr)
        commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if required and p.returncode:raise ValueError('GPU link prerequisite failed '+str(log))
        return p.returncode,p.stdout
    bind(__file__);bind(fetch_path,prior['sourceFetchReport']['sha256']);bind(driver['path'],driver['sha256']);bind(snapshot)
    for row in prior['probeObjects']:bind(row['path'],row['sha256'])
    includes=['-I',mesa/'include','-I',kit/'vkloader']
    loader_objects=[]
    for name in ('vkloader.c','vkthunks.c'):
        src=kit/'vkloader'/name;bind(src);obj=out/(Path(name).stem+'.o')
        run([LLVM/'clang.exe','--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-g','-fPIC','-fno-stack-protector',
            '-D__ORBIS__=1','-D__PS4__=1','-D_BSD_SOURCE=1','-isysroot',SDK,'-isystem',compat/'include','-isystem',SDK/'include',
            *includes,'-c',src,'-o',obj],'compile-public-'+Path(name).stem,True);loader_objects.append(bind(obj))
    linker=kit/'cmake/orbis-tls.ld';bind(linker);crt=compat/'build/crt/crt1.o';bind(crt)
    libc16=sorted((compat/'build/libc16').glob('*.o'))
    if len(libc16)!=5:raise ValueError('Require paired public wchar32/libc16 correction')
    for path in libc16:bind(path)
    overlay=compat/'build/liborbis-compat.a';bind(overlay);runtime=SDK/'lib/libclang_rt.builtins-x86_64.a';bind(runtime)
    for library in ('libc.a','libc++.a','libc++abi.a','libkernel.so','libSceGnmDriver.so','libSceVideoOut.so','libSceSystemService.so'):bind(SDK/'lib'/library)
    elf=out/'ps4-java-native-gpu-probe.elf'
    command=[LLVM/'ld.lld.exe','-m','elf_x86_64','-pie','--script',linker,'--eh-frame-hdr','--no-rosegment','--no-undefined','--error-limit=0',
        *[row['path'] for row in prior['probeObjects']],*[row['path'] for row in loader_objects],*libc16,crt,
        '--whole-archive',driver['path'],overlay,'--no-whole-archive',runtime,'-L'+str(SDK/'lib'),'-lc','-lkernel','-lc++','-lc++abi','-lm',
        '-lSceGnmDriver','-lSceVideoOut','-lSceSystemService','-o',elf]
    code,_=run(command,'strict-native-gpu-probe-link');artifact=None;imports=None;undefined=None;import_audit=None
    if code==0:
        data=elf.read_bytes()[:64]
        if data[:5]!=b'\x7fELF\x02' or int.from_bytes(data[18:20],'little')!=62:raise ValueError('Probe is not x86-64 ELF64')
        artifact=bind(elf);_,imports=run([LLVM/'llvm-readelf.exe','--dynamic',elf],'audit-native-gpu-imports',True)
        _,undefined=run([LLVM/'llvm-nm.exe','-D','-u',elf],'audit-native-gpu-dynamic-undefined',True)
        _,symbols=run([LLVM/'llvm-readelf.exe','--dyn-syms',elf],'audit-native-gpu-dynamic-symbols',True)
        needed=re.findall(r'Shared library: \[([^]]+)\]',imports)
        if set(needed)!={'libkernel.so','libSceGnmDriver.so','libSceVideoOut.so','libSceSystemService.so'}:raise ValueError('Unexpected native GPU dependency')
        exported=set()
        for library in needed:
            _,definitions=run([LLVM/'llvm-nm.exe','-D','--defined-only',SDK/'lib'/library],'audit-provider-'+Path(library).stem,True)
            for line in definitions.splitlines():
                tokens=line.split()
                if len(tokens)>=3:exported.add(tokens[-1])
        names=[line.split()[-1] for line in undefined.splitlines() if line.split()]
        weak=[line.split()[-1] for line in symbols.splitlines() if 'WEAK' in line and 'UND' in line]
        missing=sorted(set(names)-exported-set(weak))
        if missing:raise ValueError('Dynamic imports have no pinned public SDK provider: '+repr(missing))
        import_audit={'neededLibraries':needed,'dynamicUndefinedCount':len(names),'optionalWeakUndefined':weak,
            'missingStrongProviders':missing,'staticWeakAliasesAreNotDynamicImports':True}
    for row in inputs.values():
        if binding(row['path'])['sha256']!=row['sha256']:raise ValueError('GPU input changed during strict link')
    report={'schema':1,'status':'strict_linked_native_gpu_probe' if code==0 else 'native_gpu_probe_link_blocked',
        'outputDirectory':str(out),'buildReport':binding(snapshot),'inputs':list(inputs.values()),'commands':commands,'linkExitCode':code,
        'probeExecutable':artifact,'dynamicImports':imports,'dynamicUndefinedSymbols':undefined,'importAudit':import_audit,'publicCrtUsed':True,'softwareFallbackAllowed':False,
        'consoleTested':False,'gpuAccelerated':False,'videoOutPresented':False,'openGL32Verified':False,'nativePlay':False,
        'scope':'Source-built native RADV plus matching public loader/overlay linked to a hardware-only offscreen draw/readback probe. No packaging, console execution, GPU performance or OpenGL compatibility result.'}
    data=json.dumps(report,indent=2)+'\n';(out/'link-report.json').write_text(data);target=ROOT/'artifacts/gpu-prototype-link.json';target.write_text(data)
    print(json.dumps({'status':report['status'],'linkExitCode':code,'report':str(target)}))
if __name__=='__main__':main()
