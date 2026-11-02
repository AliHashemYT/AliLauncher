"""Compile every pinned LWJGL3.3.1 STB JNI source for Orbis and desktop."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import hashlib,importlib.util,json,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
SOURCE=ROOT/'.deps/lwjgl3-3.3.1';PIN='ad602750ad87939276d1889b28a757061e90715b'
ALLOCATOR_NAMES=('malloc','calloc','realloc','free','aligned_alloc','aligned_free')

def main():
    out=Path('D:/PS4-Java-Builds/lwjgl-stb-native')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(path,sha=None):
        key=str(Path(path).resolve())
        if key in inputs:
            if sha is not None and inputs[key]['sha256']!=sha:raise ValueError('Conflicting STB binding '+key)
            return inputs[key]
        row=b.binding(path,sha);inputs[key]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'name':name,'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode:raise ValueError('STB native build failed '+str(log))
        return p.stdout
    bind(__file__);here=Path(__file__).parent
    baseline=read(ROOT/'artifacts/lwjgl-native-build.json');core=read(ROOT/'artifacts/openjdk-zero-lwjgl-candidate-1.33.json')
    tree=subprocess.run(['git','-c','safe.directory='+str(SOURCE),'-C',str(SOURCE),'ls-tree','-r',PIN],check=True,capture_output=True,text=True).stdout
    blobs={line.split('\t',1)[1]:line.split('\t',1)[0].split()[2] for line in tree.splitlines()}
    def upstream(path):
        relative=path.relative_to(SOURCE).as_posix();raw=path.read_bytes().replace(b'\r\n',b'\n')
        if hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=blobs.get(relative):raise ValueError('Unpinned STB source '+relative)
        return bind(path)
    module=SOURCE/'modules/lwjgl/stb';sources=sorted((module/'src/generated/c').glob('*.c'))
    if len(sources)!=11:raise ValueError('Unexpected STB source surface')
    for path in [SOURCE/'LICENSE.md',*sources,*sorted((module/'src/main/c').glob('*')),
                 SOURCE/'modules/lwjgl/core/src/main/c/common_tools.h',SOURCE/'modules/lwjgl/core/src/main/c/lwjgl_malloc.h']:
        if path.is_file():upstream(path)
    # Modules statically share one process. Keep STB's configurable allocator
    # state separate from core's state without changing any generated source.
    aliases=['-Dorg_lwjgl_'+name+'=ps4java_stb_'+name for name in ALLOCATOR_NAMES]
    command=next(row['command'] for row in baseline['commands'] if row['name']=='compile-common_tools')
    orbis=command[1:command.index('-c')]+['-include','string.h','-I',str(module/'src/main/c'),*aliases]
    host_command=next(row['command'] for row in baseline['commands'] if row['name']=='host-compile-common_tools')
    host=host_command[1:host_command.index('-c')]+['-I',str(module/'src/main/c'),*aliases]
    bind(here/'module.c');bind(ROOT/'native/lwjgl/OrbisConfig.h');bind(ROOT/'native/lwjgl/HostCompilerCompat.h')
    def compile_one(item):
        source,target,flags=item;obj=out/(source.stem+'-'+target+'.o');dep=out/(source.stem+'-'+target+'.d')
        run([b.LLVM/'clang.exe',*flags,'-MD','-MF',dep,'-c',source,'-o',obj],'compile-'+source.stem+'-'+target)
        raw=obj.read_bytes()
        if target=='orbis' and (raw[:6]!=b'\x7fELF\x02\x01' or int.from_bytes(raw[18:20],'little')!=62):raise ValueError('Wrong STB target')
        return target,obj,dep
    jobs=[(source,target,flags) for source in [*sources,here/'module.c'] for target,flags in [('orbis',orbis),('desktop',host)]]
    objects=[];host_objects=[]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for target,obj,dep in pool.map(compile_one,jobs):
            row=bind(obj);(objects if target=='orbis' else host_objects).append(row)
            for token in re.split(r'(?<!\\)\s+',dep.read_text().replace('\\\n',' ').split(': ',1)[1].strip()):
                path=Path(token.replace('\\ ',' '))
                if path.is_file():
                    if SOURCE in path.parents:upstream(path)
                    else:bind(path)
    archive=out/'liblwjgl_orbis_stb.a';run([b.LLVM/'llvm-ar.exe','rcs',archive,*[row['path'] for row in objects]],'archive');bind(archive)
    defined=run([b.LLVM/'llvm-nm.exe','--extern-only','--defined-only',archive],'exports')
    exports=sorted(set(re.findall(r'\bT\s+(Java_org_lwjgl_stb_\S+)\s*$',defined,re.M)))
    if not exports or len(exports)!=len(re.findall(r'\bT\s+Java_org_lwjgl_stb_\S+\s*$',defined,re.M)):raise ValueError('Missing or duplicate STB JNI exports')
    if 'Java_org_lwjgl_stb_LibSTB_setupMalloc' not in exports or 'JNI_OnLoad_lwjgl_stb' not in defined:raise ValueError('Missing STB allocator or module alias')
    linked=out/'stb-link-check.so'
    for row in (core['nativeCoreArchive'],baseline['libffiArchive']):bind(row['path'],row['sha256'])
    run([b.LLVM/'ld.lld.exe','-m','elf_x86_64','-shared','--no-undefined','--whole-archive',archive,'--no-whole-archive',
        core['nativeCoreArchive']['path'],baseline['libffiArchive']['path'],'-L'+str(b.SDK/'lib'),'-lc','-lkernel','-lm','-o',linked],'strict-link');bind(linked)
    dll=out/'lwjgl_stb.dll';run([b.LLVM/'clang.exe','-shared','-static',*[row['path'] for row in host_objects],'-o',dll],'desktop-link');bind(dll)
    for row in list(inputs.values()):b.binding(row['path'],row['sha256'])
    report={'schema':1,'status':'compiled_and_strict_linked_stb_bindings','sourceVersion':'3.3.1','sourceCommit':PIN,'outputDirectory':str(out),
        'inputs':list(inputs.values()),'commands':sorted(commands,key=lambda row:row['name']),'objects':objects,'desktopObjects':host_objects,
        'archive':b.binding(archive),'strictLink':b.binding(linked),'desktopLibrary':b.binding(dll),'exports':exports,'exportCount':len(exports),
        'newBindings':sorted([*exports,'JNI_OnLoad_lwjgl_stb']),'sourceFiles':len(sources),'upstreamGeneratedSourcesUnchanged':True,
        'allocatorNamespaced':True,'allocatorAliases':aliases,'jniOnLoadVersion':'1.8','nativeModuleName':'lwjgl_stb',
        'consoleTested':False,'javaStbVerified':False,'completeLwjglRuntime':False,'nativePlay':False}
    data=json.dumps(report,indent=2)+'\n';(out/'build-report.json').write_text(data);target=ROOT/'artifacts/stb-native-build.json';target.write_text(data)
    print(json.dumps({'status':report['status'],'sources':len(sources),'exports':len(exports),'report':str(target)}))
if __name__=='__main__':main()
