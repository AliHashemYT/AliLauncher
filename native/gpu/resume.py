"""Continue the isolated GPU cross-build, preserving earlier failure evidence.

The sole recorded source correction removes Windows-only lexer output from a
PS4 cross build. It never modifies the existing softpipe/runtime tree.
"""
from datetime import datetime,timezone
import argparse,hashlib,json,os,subprocess,sys,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def binding(path):
    p=Path(path).resolve();return {'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--report',type=Path,default=ROOT/'artifacts/gpu-prototype-build.json');p.add_argument('--seconds',type=int,default=240);args=p.parse_args()
    if args.seconds<30 or args.seconds>600:raise ValueError('Bound build duration to30..600sec')
    prior_path=args.report.resolve();prior_bytes=prior_path.read_bytes();prior=json.loads(prior_bytes);fetch_path=ROOT/'artifacts/gpu-source-fetch.json';fetch=json.loads(fetch_path.read_text())
    if binding(fetch_path)['sha256']!=prior['sourceFetchReport']['sha256']:raise ValueError('GPU dependency receipt changed')
    tree=Path(prior.get('buildTree',Path(prior['outputDirectory'])/'mesa-target')).resolve()
    cache_root=Path('D:/PS4-Java-Builds/gpu-prototype').resolve()
    if not tree.is_relative_to(cache_root) or not (tree/'meson-private/coredata.dat').exists():raise ValueError('Not an existing isolated GPU cross-build')
    source=Path(next(s['directory'] for s in fetch['sources'] if s['name']=='mesa-ps4'));cache=Path('D:/PS4-Java-Builds/gpu-sources').resolve()
    if not source.resolve().is_relative_to(cache):raise ValueError('Not the isolated pinned GPU source cache')
    for entry in fetch['sources']:
        if binding(entry['archive']['path'])['sha256']!=entry['archive']['sha256']:raise ValueError('GPU archive hash changed')
    out=cache_root/datetime.now(timezone.utc).strftime('continue-%Y%m%dT%H%M%S%fZ');out.mkdir()
    snapshot=out/'prior-build-report.json';snapshot.write_bytes(prior_bytes);commands=[]
    patch=source/'meson.build';original=patch.read_bytes();old="prog_flex = [prog_flex, '--wincompat']";new='prog_flex = [prog_flex]'
    text=original.decode();patches=list(prior.get('sourcePatches',[]))
    if old in text:
        if text.count(old)!=1:raise ValueError('Unexpected Windows Flex cross-build anchor')
        before=out/'meson.build.before';before.write_bytes(original);patch.write_text(text.replace(old,new),encoding='utf-8')
        after=out/'meson.build.after';after.write_bytes(patch.read_bytes())
        patches.append({'name':'disable-host-wincompat-for-orbis-lexer','before':binding(before),'after':binding(after),
            'scope':'Windows host WinFlex adds io.h/_isatty/_fileno when --wincompat is passed; generated scanners target native Orbis, which has POSIX unistd/stdio declarations. One exact flag removal only.'})
    elif not patches or new not in text:raise ValueError('Source is neither original nor the recorded cross-build correction')
    else:
        if binding(patch)['sha256']!=patches[-1]['after']['sha256']:raise ValueError('Patched GPU source drifted')
    cpp_old="prog_flex_cpp += '-D__STDC_VERSION__=199901'"
    current=patch.read_text()
    if cpp_old in current:
        if current.count(cpp_old)!=1:raise ValueError('Unexpected Windows C++ lexer flag anchor')
        before=out/'meson-cpp.build.before';before.write_bytes(patch.read_bytes())
        patch.write_text(current.replace(cpp_old,'# Native Orbis C++ scanners use the target inttypes declarations.'),encoding='utf-8')
        after=out/'meson-cpp.build.after';after.write_bytes(patch.read_bytes())
        patches.append({'name':'remove-host-c-language-macro-from-orbis-cpp-scanner','before':binding(before),'after':binding(after),
            'scope':'Forcing __STDC_VERSION__=199901 inside C++ makes the OpenOrbis headers define __restrict as the C-only restrict token. Remove that host-specific generator flag; use native target C++ declarations.'})
    tool_root=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';meson_python=ROOT/'build/mesa-ps4/tools/Scripts/python.exe'
    host=json.loads((ROOT/'artifacts/gpu-host-tools.json').read_text());glslang=next(Path(x['path']) for x in host['binaries'] if Path(x['path']).name=='glslangValidator.exe')
    env=dict(os.environ);env['PATH']=str(glslang.parent)+os.pathsep+str(meson_python.parent)+os.pathsep+str(ROOT/'build/mesa-ps4/winflexbison')+os.pathsep+str(ROOT/'.deps/ninja')+os.pathsep+str(tool_root)+os.pathsep+env['PATH']
    env.pop('PKG_CONFIG_PATH',None);env['PKG_CONFIG_LIBDIR']=str(tree.parent/'cross/lib/pkgconfig')
    for key in ('CFLAGS','CXXFLAGS','CPPFLAGS','LDFLAGS','CC','CXX'):env.pop(key,None)
    def run(command,name,seconds):
        cmd=list(map(str,command))
        try:
            completed=subprocess.run(cmd,env=env,capture_output=True,timeout=seconds);code=completed.returncode;data=completed.stdout+completed.stderr
        except subprocess.TimeoutExpired as error:code=-1;data=(error.stdout or b'')+(error.stderr or b'')+('\nBounded GPU build stopped after '+str(seconds)+' seconds; partial outputs preserved.\n').encode()
        log=out/(name+'.log');log.write_bytes(data);commands.append({'command':cmd,'exitCode':code,'log':str(log)});return code
    configure=run([meson_python,'-m','mesonbuild.mesonmain','setup','--reconfigure',tree,source],'reconfigure-recorded-windows-cross-fix',180)
    scanners=['src/compiler/glsl/glcpp/glcpp-lex.c','src/compiler/glsl/glsl_lexer.cpp','src/mesa/program/lex.yy.c']
    preserved=out/'prior-generated-scanners';preserved.mkdir()
    for name in scanners:
        generated_file=(tree/name).resolve()
        if not generated_file.is_relative_to(tree) or generated_file.is_symlink():raise ValueError('Unsafe scanner regeneration path')
        if generated_file.exists():
            shutil.copyfile(generated_file,preserved/generated_file.name)
            generated_file.unlink() # only these three generated build files
    # WinFlex's external-m4 temporary filenames can collide when different
    # scanner generators run concurrently. Generate the three scanners serially
    # before parallel target compilation; no lexer source/content is replaced.
    generated=run([ROOT/'.deps/ninja/ninja.exe','-C',tree,'-j','1',*scanners],
        'generate-native-scanners-serially',60) if configure==0 else -1
    compiled=run([ROOT/'.deps/ninja/ninja.exe','-C',tree,'-j','3'],'continue-native-gpu-driver',args.seconds) if generated==0 else -1
    driver=tree/'src/amd/vulkan/libvulkan_radeon.a';built=compiled==0 and driver.exists()
    report={**prior,'status':'native_gpu_driver_compiled_probe_link_pending' if built else 'native_probe_compiled_driver_build_blocked',
        'outputDirectory':str(out),'buildTree':str(tree),'priorReport':binding(snapshot),'sourcePatches':patches,'continuationCommands':commands,
        'gpuDriverBuilt':built,'driverArchive':binding(driver) if built else None,'configureExitCode':configure,'compileExitCode':compiled,
        'compiledObjectCount':sum(1 for _ in tree.rglob('*.o')),'consoleTested':False,'gpuAccelerated':False,'nativePlay':False}
    target=ROOT/'artifacts/gpu-prototype-build.json';data=json.dumps(report,indent=2)+'\n';(out/'build-report.json').write_text(data);target.write_text(data)
    print(json.dumps({'status':report['status'],'compiledObjects':report['compiledObjectCount'],'report':str(target),'compileExitCode':compiled}))
if __name__=='__main__':main()
