"""Strict-link a new native EGL probe against unchanged source-built archives.

Never executes native output, creates a PKG, or contacts the console.
"""
from datetime import datetime, timezone
import hashlib, json, os, re, subprocess, uuid
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).parent
SDK=ROOT/'.deps/openorbis-0.5.4'
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'

def binding(path):
    p=Path(path).resolve()
    with p.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
    return {'path':str(p),'bytes':p.stat().st_size,'sha256':sha}

def main():
    inputs={};commands=[]
    def bind(path,expected=None):
        row=binding(path)
        if expected is not None and row!=expected:raise ValueError('Changed input: '+row['path'])
        if row['path'] in inputs and inputs[row['path']]!=row:raise ValueError('Input changed mid-build: '+row['path'])
        inputs[row['path']]=row;return row
    def read(name):
        path=ROOT/'artifacts'/name;row=bind(path);return json.loads(path.read_text()),row
    baseline,baseline_binding=read('gpu-prototype-link.json')
    driver,driver_binding=read('gpu-prototype-build.json')
    verified,verified_binding=read('gpu-trace-link-1.07.json')
    fetch,fetch_binding=read('gpu-source-fetch.json')
    for row in [*baseline['inputs'],*verified['inputs']]:bind(row['path'],row)
    if verified['status']!='strict_linked_native_gpu_trace_probe' or verified['driverArchive']!=driver['driverArchive']:raise ValueError('Require unchanged strict-linked1.07 driver')
    dirs={s['name']:Path(s['directory']) for s in fetch['sources']}
    mesa=dirs['mesa-ps4'];compat=dirs['orbis-compat'];kit=dirs['orbis-porting-kit']
    mesa_build=Path(driver['driverArchive']['path']).parents[3]
    archives=[mesa_build/'src/egl/libEGL.a',mesa_build/'src/gallium/targets/dri/libgallium-26.3.0-devel.a',mesa_build/'src/mesa/glapi/shared-glapi/libglapi.a',mesa_build/'subprojects/expat-2.5.0/libexpat.a']
    archive_bindings=[bind(p) for p in archives]
    for path in [HERE/'main.c',HERE/'probe.c',HERE/'probe.h',HERE/'gl_api.h',Path(__file__),mesa/'include/EGL/egl.h',mesa/'include/EGL/eglext.h',mesa/'include/EGL/eglmesaext.h',mesa/'include/GL/glcorearb.h',mesa/'include/KHR/khrplatform.h',mesa/'src/egl/drivers/dri2/platform_orbis.c',mesa/'src/gallium/drivers/zink/zink_screen.c',mesa_build/'build.ninja']:
        bind(path)
    out=Path('D:/PS4-Java-Builds/gpu-egl')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    archive_set_sha=hashlib.sha256(''.join(row['sha256'] for row in archive_bindings).encode('ascii')).hexdigest()
    build_id=str(uuid.uuid4());header=out/'identity.h';header.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+driver['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+archive_set_sha+'"\n');bind(header)
    def run(argv,name,timeout=180):
        argv=list(map(str,argv));bind(argv[0]);env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
        p=subprocess.run(argv,env=env,capture_output=True,text=True,errors='replace',timeout=timeout)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8')
        commands.append({'command':argv,'exitCode':p.returncode,'log':bind(log)})
        if p.returncode:raise ValueError(name+' failed: '+str(log))
        if name.startswith('compile-'):
            for line in p.stderr.splitlines():
                match=re.fullmatch(r'\.+ (.+)',line)
                if match:bind(match.group(1))
        return p.stdout
    report={'schema':1,'status':'native_egl_link_pending','appVersion':'1.09','probe':'native-egl-core32-v109','buildId':build_id,
        'outputDirectory':str(out),'driverArchive':driver['driverArchive'],'eglArchives':archive_bindings,
        'eglArchiveSetSha256':archive_set_sha,
        'baselineLinkReport':baseline_binding,'verifiedGnmLinkReport':verified_binding,'driverBuildReport':driver_binding,'sourceFetchReport':fetch_binding,
        'nativeDriverArchivesChanged':False,'nativePlatform':'EGL_PLATFORM_ORBIS_MESA','platformValue':'0x31e0',
        'pbufferSize':[640,360],'framebufferSize':[640,360],'requestedWorkerStackBytes':8388608,
        'nativeGnmProviderReused':True,'faultRecordAppVersion':'1.07','softwareFallbackAllowed':False,
        'consoleTested':False,'gpuAccelerated':False,'openGL32Verified':False,'videoOutPresented':False,'javaIntegrated':False,'nativePlay':False,
        'historicalRecipeProvenance':'Preserves earlier historical builder divergence; source-built archives are bound, not rebuilt or relabeled reproducible.'}
    try:
        objects=[]
        for name in ['main.c','probe.c']:
            target=out/(name+'.o')
            run([LLVM/'clang.exe','--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-g','-fPIC','-fno-stack-protector','-Wframe-larger-than=8192','-Werror','-fstack-usage','-H','-D__ORBIS__=1','-D__PS4__=1','-D_BSD_SOURCE=1','-D_GNU_SOURCE=1','-isysroot',SDK,'-isystem',compat/'include','-isystem',SDK/'include','-I',mesa/'include','-I',out,'-I',ROOT/'native/gpu','-c',HERE/name,'-o',target],'compile-'+name)
            objects.append(bind(target))
        reused=[row for row in verified['probeObjects'] if Path(row['path']).name in ['probe.c.o','submission.c.o','fault.c.o','context.cpp.o']]
        if len(reused)!=4:raise ValueError('Missing frozen1.07 probe/provider/fault/context objects')
        for row in reused:bind(row['path'],row)
        command=list(next(row['command'] for row in verified['commands'] if '-pie' in row['command'] and '--no-undefined' in row['command']))
        old_objects={row['path'] for row in verified['probeObjects']}
        command=[v for v in command if v not in old_objects]
        command[1:1]=[r['path'] for r in objects+reused]
        # Normal archive resolution shares identical Mesa utility objects rather
        # than admitting duplicate definitions from several flattened archives.
        whole=command.index('--whole-archive')
        radv=driver['driverArchive']['path']
        if command[whole+1]!=radv:raise ValueError('Original native driver archive ordering changed')
        command.pop(whole+1)
        command[whole:whole]=['--start-group',radv]+[str(p) for p in archives]
        end=command.index('--no-whole-archive')+1;command.insert(end,'--end-group')
        # Mesa's dispatch tables declare entrypoints weakly. A normal archive
        # group does not extract their implementation objects from weak refs.
        # Retain each real defined backend/common entrypoint, without admitting
        # duplicate utility definitions or changing any archive bytes.
        exports=run([LLVM/'llvm-nm.exe','-g','--defined-only','--format=posix',radv],'native-driver-entrypoint-definitions')
        retained=sorted({fields[0] for line in exports.splitlines() if len(fields:=line.split())>=3 and
            fields[1] in ('T','W') and re.fullmatch(r'(?:radv|vk_common|wsi)_[A-Z][A-Za-z0-9_]*',fields[0])})
        if len(retained)<100 or 'vk_common_GetPhysicalDeviceProperties2' not in retained:raise ValueError('Missing real native dispatch definitions')
        command[1:1]=['--undefined='+name for name in retained]
        elf=out/'ps4-java-native-egl-core32.elf';command[command.index('-o')+1]=str(elf)
        run(command,'strict-link',240)
        dynamic=run([LLVM/'llvm-readelf.exe','--dynamic',elf],'dynamic')
        libs=re.findall(r'Shared library: \[([^]]+)\]',dynamic)
        if set(libs)!=set(verified['importAudit']['neededLibraries']) or len(libs)!=5:raise ValueError('Unexpected native import modules')
        undefined=run([LLVM/'llvm-nm.exe','-D','-u',elf],'undefined')
        dynsym=run([LLVM/'llvm-readelf.exe','--dyn-syms',elf],'dynsym')
        full_symbols=run([LLVM/'llvm-nm.exe','--defined-only',elf],'retained-entrypoint-symbols')
        definitions={f[-1]:f[0] for line in full_symbols.splitlines() if len(f:=line.split())==3}
        missing=[name for name in retained if name not in definitions or int(definitions[name],16)==0]
        if missing:raise ValueError('Native weak dispatch implementation omitted: '+str(missing))
        report['nativeEntrypointRetention']={'policy':'force real archive-defined RADV/common/WSI entrypoints referenced by weak dispatch tables',
            'symbols':retained,'count':len(retained),'missingAfterLink':missing,'archiveChanged':False,
            'duplicateDefinitionsSuppressed':False,'consoleTested':False}
        names=[line.split()[-1] for line in undefined.splitlines() if line.split()]
        weak=[line.split()[-1] for line in dynsym.splitlines() if 'WEAK' in line and 'UND' in line]
        providers={}
        for lib in libs:
            bind(SDK/'lib'/lib);data=run([LLVM/'llvm-nm.exe','-D','--defined-only',SDK/'lib'/lib],'provider-'+lib)
            for line in data.splitlines():
                fields=line.split()
                if len(fields)>=3:providers.setdefault(fields[-1],[]).append(lib)
        if weak!=['sceKernelInternalMemoryGetAvailableSize'] or set(names)-set(providers):raise ValueError('Unprovided native import/weak changed')
        usage=[]
        for path in out.glob('*.su'):
            row=bind(path);data=path.read_text();usage.append({'file':row,'text':data})
            for line in data.splitlines():
                fields=line.split('\t')
                if len(fields)!=3 or int(fields[1])>8192 or fields[2]!='static':raise ValueError('Probe stack outside bounded static geometry')
        if len(usage)!=2:raise ValueError('Missing local stack reports')
        report.update(status='strict_linked_native_egl_core32_probe',linkExitCode=0,probeExecutable=bind(elf),probeObjects=objects,
            reusedObjects=reused,identityHeader=bind(header),stackUsage=usage,
            importAudit={'neededLibraries':libs,'dynamicUndefinedCount':len(names),'optionalWeakUndefined':weak,
                'missingStrongProviders':[],'providers':{name:providers[name] for name in names}},
            claims='Compilation and strict linking only. EGL initialization, true core3.2 execution, textured/depth readbacks and clean console exit remain unverified.')
    except Exception as error:report.update(status='native_egl_build_blocked',error=str(error))
    for row in list(inputs.values()):bind(row['path'],row)
    report['inputs']=list(inputs.values());report['commands']=commands
    path=ROOT/'artifacts/gpu-egl-link-1.09.json';data=json.dumps(report,indent=2)+'\n';path.write_text(data);(out/'report.json').write_text(data)
    print(json.dumps({'status':report['status'],'report':str(path),**({'error':report['error']} if 'error' in report else {})}))
    return 0 if report['status']=='strict_linked_native_egl_core32_probe' else 1
if __name__=='__main__':raise SystemExit(main())
