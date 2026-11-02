"""Compile pinned portable OpenGL JNI bindings without changing the verified core."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('nio_build', ROOT/'native/libnio/build.py')
b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
SOURCE = ROOT/'.deps/lwjgl3-3.3.1'
PIN = 'ad602750ad87939276d1889b28a757061e90715b'

def main():
    out = Path('D:/PS4-Java-Builds/lwjgl-opengl-native')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    inputs = {}; commands = []
    def bind(path, sha=None):
        row=b.binding(path,sha); inputs[row['path']]=row; return row
    def run(command, name):
        cmd=list(map(str,command)); bind(cmd[0])
        p=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
        log=out/(name+'.log'); log.write_text(p.stdout+p.stderr)
        commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode: raise ValueError('OpenGL build failed: '+str(log))
        return p.stdout
    def upstream(path):
        relative=path.relative_to(SOURCE).as_posix()
        raw=subprocess.run(['git','-c','safe.directory='+str(SOURCE),'-C',str(SOURCE),'show',PIN+':'+relative],check=True,capture_output=True).stdout
        if path.read_bytes().replace(b'\r\n',b'\n') != raw.replace(b'\r\n',b'\n'):
            raise ValueError('Changed upstream source '+relative)
        return bind(path)
    bind(__file__)
    baseline_path=ROOT/'artifacts/lwjgl-native-build.json'; bind(baseline_path)
    baseline=json.loads(baseline_path.read_text())
    core_path=ROOT/'artifacts/openjdk-zero-lwjgl-candidate-1.33.json'; bind(core_path)
    core=json.loads(core_path.read_text())
    compile_command=next(row['command'] for row in baseline['commands'] if row['name']=='compile-common_tools')
    flags=compile_command[1:compile_command.index('-c')]
    flags += ['-I',str(SOURCE/'modules/lwjgl/opengl/src/main/c')]
    for name in ('native/lwjgl/OrbisConfig.h',): bind(ROOT/name)
    for path in (SOURCE/'LICENSE.md',SOURCE/'modules/lwjgl/core/src/main/c/common_tools.h',SOURCE/'modules/lwjgl/opengl/src/main/c/opengl.h'):
        upstream(path)
    generated=SOURCE/'modules/lwjgl/opengl/src/generated/c'
    all_sources=sorted(generated.glob('*.c'))
    if len(all_sources)!=183: raise ValueError('Unexpected pinned OpenGL source count')
    # Window-system bindings belong to GLFW; no WGL/GLX API is claimed on Orbis.
    excluded=[p for p in all_sources if p.stem.startswith(('org_lwjgl_opengl_WGL','org_lwjgl_opengl_GLX'))]
    sources=[p for p in all_sources if p not in excluded]
    objects=[]
    for path in all_sources: upstream(path)
    def compile_one(path):
        obj=out/(path.stem+'.o'); dep=out/(path.stem+'.d')
        run([b.LLVM/'clang.exe',*flags,'-MD','-MF',dep,'-c',path,'-o',obj],'compile-'+path.stem)
        raw=obj.read_bytes()
        if raw[:6]!=b'\x7fELF\x02\x01' or int.from_bytes(raw[18:20],'little')!=62: raise ValueError('Wrong object target')
        return obj,dep
    with ThreadPoolExecutor(max_workers=6) as pool:
        for obj,dep in pool.map(compile_one,sources):
            objects.append(bind(obj))
            for token in re.split(r'(?<!\\)\s+',dep.read_text().replace('\\\n',' ').split(': ',1)[1].strip()):
                path=Path(token.replace('\\ ',' '))
                if path.is_file(): bind(path)
    archive=out/'liblwjgl_orbis_opengl.a'
    run([b.LLVM/'llvm-ar.exe','rcs',archive,*[row['path'] for row in objects]],'archive')
    defined=run([b.LLVM/'llvm-nm.exe','--extern-only','--defined-only',archive],'exports')
    exports=sorted(set(re.findall(r'\bT\s+(Java_org_lwjgl_opengl_\S+)\s*$',defined,re.M)))
    if not exports or len(exports)!=len(re.findall(r'\bT\s+Java_org_lwjgl_opengl_\S+\s*$',defined,re.M)):
        raise ValueError('Missing or duplicate OpenGL exports')
    linked=out/'opengl-link-check.so'
    for row in (core['nativeCoreArchive'],baseline['libffiArchive']): bind(row['path'],row['sha256'])
    run([b.LLVM/'ld.lld.exe','-m','elf_x86_64','-shared','--no-undefined','--whole-archive',archive,'--no-whole-archive',
         core['nativeCoreArchive']['path'],baseline['libffiArchive']['path'],'-L'+str(b.SDK/'lib'),'-lc','-lkernel','-lm','-o',linked],'strict-link')
    for row in list(inputs.values()): bind(row['path'],row['sha256'])
    result={'schema':1,'status':'compiled_and_strict_linked_opengl_bindings','sourceVersion':'3.3.1','sourceCommit':PIN,
        'outputDirectory':str(out),'inputs':list(inputs.values()),'commands':sorted(commands,key=lambda row:row['log']),
        'archive':bind(archive),'strictLink':bind(linked),'objects':objects,'sourceFiles':len(sources),
        'excludedWindowSystemSources':[p.name for p in excluded],'exports':exports,'exportCount':len(exports),
        'upstreamGeneratedSourcesUnchanged':True,'consoleTested':False,'javaOpenGLVerified':False,
        'completeLwjglRuntime':False,'nativePlay':False}
    data=json.dumps(result,indent=2)+'\n'; (out/'build-report.json').write_text(data)
    report=ROOT/'artifacts/lwjgl-opengl-native-build.json'; report.write_text(data)
    print(json.dumps({'status':result['status'],'sources':len(sources),'exports':len(exports),'report':str(report)}))

if __name__=='__main__': main()
