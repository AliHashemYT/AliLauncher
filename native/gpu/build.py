"""Separate native GPU prototype build with exact tools and blocker evidence.

Attempts the pinned public overlay and upstream Mesa script without changing
the existing SDK/backend. Even when Linux/Nix is absent, compiles the real
Vulkan probe for Orbis and runs rejection-policy checks on PC. Never promotes
desktop supplied identities or compilation to hardware evidence.
"""
from datetime import datetime,timezone
import argparse,hashlib,json,os,re,subprocess,sys,tarfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
SDK=ROOT/'.deps/openorbis-0.5.4';LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def bind(path):
    p=Path(path).resolve();return {'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def unix(path):
    p=Path(path).resolve();return '/'+p.drive[0].lower()+p.as_posix()[2:]
def quote(text):return "'"+str(text).replace("'","'\\''")+"'"
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,default=Path('D:/PS4-Java-Builds/gpu-prototype'));args=parser.parse_args()
    out=args.output.resolve()/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    fetch=json.loads((ROOT/'artifacts/gpu-source-fetch.json').read_text());sources={s['name']:Path(s['directory']) for s in fetch['sources']}
    inputs={};commands=[];blockers=[];env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env['PATH']
    def binding(path,expected=None):
        key=str(Path(path).resolve())
        if key not in inputs:inputs[key]=bind(path)
        if expected and inputs[key]['sha256']!=expected:raise ValueError('GPU input changed '+key)
        return inputs[key]
    def run(command,name,required=False,timeout=180):
        cmd=list(map(str,command));path=Path(cmd[0])
        if path.is_file():binding(path)
        try:
            p=subprocess.run(cmd,capture_output=True,env=env,timeout=timeout)
            raw=p.stdout+p.stderr;data=raw.decode('utf-16le' if b'\x00' in raw[:64] else 'utf-8',errors='replace');code=p.returncode
        except subprocess.TimeoutExpired as error:
            raw=(error.stdout or b'')+(error.stderr or b'');data=raw.decode('utf-8',errors='replace')+'\n'+str(error);code=-1
        except OSError as error:data=str(error);code=-1
        log=out/(name+'.log');log.write_text(data,encoding='utf-8');commands.append({'name':name,'command':cmd,'exitCode':code,'log':str(log)})
        if required and code:raise ValueError('Required GPU probe check failed '+str(log))
        return code,data
    binding(__file__);binding(HERE/'sources.lock.json');binding(ROOT/'artifacts/gpu-source-fetch.json')
    host_tools=json.loads((ROOT/'artifacts/gpu-host-tools.json').read_text());binding(ROOT/'artifacts/gpu-host-tools.json')
    for row in host_tools['binaries']:binding(row['path'],row['sha256'])
    binding(host_tools['license']['path'],host_tools['license']['sha256'])
    glslang=next(Path(row['path']) for row in host_tools['binaries'] if Path(row['path']).name=='glslangValidator.exe')
    for s in fetch['sources']:
        binding(s['archive']['path'],s['archive']['sha256'])
        for row in s['licenseBindings']:binding(row['path'],row['sha256'])
    code,output=run(['C:/Windows/System32/wsl.exe','--list','--quiet'],'wsl-distributions')
    distributions=[line.strip() for line in output.splitlines() if line.strip()]
    if not distributions:blockers.append({'code':'WSL_NO_DISTRIBUTION','detail':'WSL is present but no Linux distribution is registered. The upstream Nix-based build cannot run inside WSL.','log':str(out/'wsl-distributions.log')})
    bash=Path('D:/Git/usr/bin/bash.exe');compat=sources['orbis-compat'];kit=sources['orbis-porting-kit'];mesa=sources['mesa-ps4']
    common='export OO_PS4_TOOLCHAIN='+quote(unix(SDK))+'\nexport ORBIS_COMPAT_DIR='+quote(unix(compat))+'\nexport ORBIS_KIT_DIR='+quote(unix(kit))+'\nexport PATH='+quote(unix(LLVM))+':'+quote(unix(bash.parent))+':"$PATH"\n'
    overlay=out/'build-overlay.sh';overlay.write_text('#!/usr/bin/env bash\nset -euo pipefail\n'+common+'exec '+quote(unix(bash))+' '+quote(unix(compat/'build.sh'))+' --no-check\n');binding(overlay)
    code,output=run([bash,str(overlay)],'build-pinned-overlay',timeout=240)
    overlay_built=code==0 and (compat/'build/liborbis-compat.a').exists()
    if not overlay_built:blockers.append({'code':'PUBLIC_OVERLAY_BUILD_FAILED','detail':'The pinned public overlay did not complete in the available Windows/Git Bash environment. Exact compiler output is retained.','log':str(out/'build-pinned-overlay.log')})
    # Git metadata is needed only to resolve this archive's source-root path;
    # no invented commit is created or represented as the upstream revision.
    code,_=run(['D:/Git/cmd/git.exe','-C',str(mesa),'init','--quiet'],'initialize-archive-path-metadata')
    attempt=out/'build-upstream-mesa.sh';attempt.write_text('#!/usr/bin/env bash\nset -euo pipefail\n'+common+'exec '+quote(unix(bash))+' '+quote(unix(mesa/'build-support/orbis/build.sh'))+' --sdk '+quote(unix(SDK))+' --work '+quote(unix(out/'upstream-work'))+'\n');binding(attempt)
    code,output=run([bash,str(attempt)],'build-pinned-upstream-mesa',timeout=240)
    if code:blockers.append({'code':'PUBLIC_MESA_BUILD_FAILED','detail':'The exact pinned upstream build entry failed; Nix is required by this source script. No host or software library was substituted.','log':str(out/'build-pinned-upstream-mesa.log')})
    native_mesa_built=False;windows_mesa_configured=False;driver_archive=None
    source_patches=[]
    if overlay_built:
        binding(compat/'build/liborbis-compat.a')
        for product in sorted((compat/'build/libc16').glob('*.o')):binding(product)
        for product in sorted((compat/'build/crt').glob('*.o')):binding(product)
        # Verified equivalent cross configure attempt using the public template,
        # available native Windows generators, and an empty target pkgconfig dir.
        # Cache/compression are disabled for this initial isolated prototype.
        mesa_entry=next(row for row in fetch['sources'] if row['name']=='mesa-ps4')
        with tarfile.open(mesa_entry['archive']['path']) as archived:
            member=next(m for m in archived if m.name.endswith('/meson.build') and m.name.count('/')==1)
            pristine=archived.extractfile(member).read()
        before_text=pristine.decode('utf-8');current_text=(mesa/'meson.build').read_text()
        changes=[("prog_flex = [prog_flex, '--wincompat']","prog_flex = [prog_flex]"),
                 ("prog_flex_cpp += '-D__STDC_VERSION__=199901'",'# Native Orbis C++ scanners use the target inttypes declarations.')]
        patched=before_text
        allowed=[before_text]
        for old,new in changes:
            if patched.count(old)!=1:raise ValueError('Pinned Mesa scanner anchor changed')
            patched=patched.replace(old,new);allowed.append(patched)
        if current_text not in allowed:raise ValueError('GPU source cache has unrecorded meson edits')
        before=out/'meson.build.before';before.write_bytes(pristine)
        after=out/'meson.build.after';after.write_bytes(patched.encode('utf-8'))
        (mesa/'meson.build').write_bytes(after.read_bytes())
        source_patches.append({'name':'windows-cross-scanner-flag-corrections','before':binding(before),'after':binding(after),
            'edits':changes,'scope':'Only host-generator flags: prevent Windows io.h and C-only restrict declarations in native Orbis scanners. No driver/rendering logic changes.'})
        cross_prefix=out/'cross/lib/pkgconfig';cross_prefix.mkdir(parents=True)
        template=kit/'cmake/orbis.ini.in';binding(template);cross_text=template.read_text()
        replacements={'@ORBIS_CC@':(LLVM/'clang.exe').as_posix(),'@ORBIS_CXX@':(LLVM/'clang++.exe').as_posix(),
            '@ORBIS_AR@':(LLVM/'llvm-ar.exe').as_posix(),'@ORBIS_STRIP@':(LLVM/'llvm-strip.exe').as_posix(),
            '@OO_PS4_TOOLCHAIN@':SDK.as_posix(),'@ORBIS_COMPAT@':compat.as_posix(),'@ORBIS_KIT@':kit.as_posix(),'@ORBIS_CROSS@':(out/'cross').as_posix()}
        for key,value in replacements.items():cross_text=cross_text.replace(key,value)
        pkgconfig=ROOT/'.deps/chiaki-build-deps/ucrt64/bin/pkgconf.exe';binding(pkgconfig)
        cross_text=cross_text.replace("pkg-config = 'pkg-config'","pkg-config = "+repr(pkgconfig.as_posix()))
        cross=out/'orbis-windows.ini';cross.write_text(cross_text);binding(cross)
        meson_python=ROOT/'build/mesa-ps4/tools/Scripts/python.exe'
        env['PATH']=str(glslang.parent)+os.pathsep+str(meson_python.parent)+os.pathsep+str(ROOT/'build/mesa-ps4/winflexbison')+os.pathsep+str(ROOT/'.deps/ninja')+os.pathsep+env['PATH']
        env.pop('PKG_CONFIG_PATH',None);env['PKG_CONFIG_LIBDIR']=str(cross_prefix)
        for variable in ('CFLAGS','CXXFLAGS','CPPFLAGS','LDFLAGS','CC','CXX'):env.pop(variable,None)
        configure=[meson_python,'-m','mesonbuild.mesonmain','setup',out/'mesa-target',mesa,'--cross-file',cross,
            '-Dbuildtype=release','-Ddefault_library=static','-Dplatforms=orbis','-Dvulkan-drivers=amd','-Dgallium-drivers=zink',
            '-Dopengl=true','-Dgles1=enabled','-Dgles2=enabled','-Degl=enabled','-Dglx=disabled','-Dgbm=disabled','-Dglvnd=disabled',
            '-Dvideo-codecs=','-Dllvm=disabled','-Dxmlconfig=disabled','-Dzstd=disabled','-Dzlib=disabled','-Dshader-cache=disabled',
            '-Dlibunwind=disabled','-Dvalgrind=disabled','-Dradv-build-id='+fetch['sources'][0]['revision']]
        code,output=run(configure,'configure-native-windows-mesa',timeout=240);windows_mesa_configured=code==0
        if code:blockers.append({'code':'WINDOWS_MESA_CONFIGURE_FAILED','detail':'Equivalent native Windows cross-configuration failed; exact Meson output is retained.','log':str(out/'configure-native-windows-mesa.log')})
        else:
            code,output=run([ROOT/'.deps/ninja/ninja.exe','-C',out/'mesa-target','-j','1','src/compiler/glsl/glcpp/glcpp-lex.c','src/compiler/glsl/glsl_lexer.cpp','src/mesa/program/lex.yy.c'],'generate-native-scanners-serially',timeout=60)
            if code==0:code,output=run([ROOT/'.deps/ninja/ninja.exe','-C',out/'mesa-target','-j','3'],'compile-native-windows-mesa',timeout=240)
            driver=out/'mesa-target/src/amd/vulkan/libvulkan_radeon.a'
            native_mesa_built=code==0 and driver.exists()
            if native_mesa_built:driver_archive=binding(driver)
            else:blockers.append({'code':'WINDOWS_MESA_COMPILE_INCOMPLETE','detail':'Bounded native Windows build did not complete; partial objects and compiler output are preserved for continuation.','log':str(out/'compile-native-windows-mesa.log')})
    shader_output=out/'generated';binding(HERE/'shaders.py');run([sys.executable,HERE/'shaders.py','--output',shader_output,'--compiler',glslang],'generate-original-shaders',True)
    header=shader_output/'probe_shaders.h';binding(header)
    includes=['-I',HERE,'-I',shader_output,'-I',mesa/'include']
    # Real hardware code paths are compiled using the public pinned headers.
    # This is intentionally separate from the zero-cost host rejection arm.
    target_objects=[]
    for name in ('probe.c','main.c'):
        src=HERE/name;binding(src);obj=out/(src.stem+'-orbis.o');dep=out/(src.stem+'-orbis.d')
        run([LLVM/'clang.exe','--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-g','-fPIC','-fno-stack-protector',
            '-D__ORBIS__=1','-D__PS4__=1','-isysroot',SDK,'-isystem',compat/'include','-isystem',SDK/'include',*includes,
            '-MD','-MF',dep,'-c',src,'-o',obj],'compile-orbis-'+src.stem,True)
        for token in re.split(r'(?<!\\)\s+',dep.read_text().replace('\\\n',' ').split(': ',1)[1].strip()):
            path=Path(token.replace('\\ ',' '))
            if path.is_file():binding(path)
        target_objects.append(binding(obj))
    exe=out/'gpu-guard.exe';binding(HERE/'test-guard.c')
    run([LLVM/'clang.exe','-std=c11','-O2',*includes,HERE/'probe.c',HERE/'test-guard.c','-o',exe],'compile-host-rejection-guard',True);binding(exe)
    _,output=run([exe],'execute-host-rejection-guard',True)
    match=re.search(r'GPU_GUARD_PASS checks=(\d+) console=0 gpu=0',output)
    if not match:raise ValueError('GPU guard result missing')
    for row in inputs.values():
        if bind(row['path'])['sha256']!=row['sha256']:raise ValueError('GPU input changed while building '+row['path'])
    report={'schema':1,'status':'native_probe_compiled_driver_build_blocked' if blockers else 'native_probe_compiled',
        'target':'base PS4 firmware 11.00 / native Orbis','backendCandidate':'Mesa-PS4 RADV + Zink/EGL','sourceFetchReport':binding(ROOT/'artifacts/gpu-source-fetch.json'),
        'outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,'blockers':blockers,'overlayArchiveBuilt':overlay_built,
        'sourcePatches':source_patches,
        'gpuDriverBuilt':native_mesa_built,'windowsMesaConfigured':windows_mesa_configured,'driverArchive':driver_archive,
        'probeLinked':False,'probeObjects':target_objects,'guardChecks':int(match[1]),'guardPassed':True,
        'shaderValidation':'original GLSL compiled by pinned Khronos glslang16.6.0 for Vulkan1.0 with --spirv-val; GPU execution unverified',
        'softwareFallbackAllowed':False,'suppliedHardwareIdentityUsedOnlyByHostGuard':True,'consoleTested':False,'gpuAccelerated':False,
        'videoOutPresented':False,'openGL32Verified':False,'nativePlay':False,
        'nextGate':'Complete the pinned native RADV/Zink build with Linux/Nix or a verified equivalent cross-build environment, strict-link the probe and audit imports; then manually validate native Liverpool device selection, shader draw, bounded fence completion, four red pixel samples and cleanup on base FW11.00. Only afterward add native EGL/VideoOut and Java.'}
    data=json.dumps(report,indent=2)+'\n';(out/'build-report.json').write_text(data);target=ROOT/'artifacts/gpu-prototype-build.json';target.write_text(data)
    print(json.dumps({'status':report['status'],'guardChecks':report['guardChecks'],'blockers':[b['code'] for b in blockers],'report':str(target)}))
if __name__=='__main__':main()
