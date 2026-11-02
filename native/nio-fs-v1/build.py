"""Compile the independent Orbis NIO filesystem extension; no VM/package mutation."""
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('nio_metadata_builder', ROOT/'native/libnio/build.py')
b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
METHODS = {'stat1':'(J)I', 'exists0':'(J)Z', 'access0':'(JI)V', 'open0':'(JII)I',
           'close0':'(I)V', 'read':'(IJI)I', 'write':'(IJI)I', 'opendir0':'(J)J',
           'readdir':'(J)[B', 'closedir':'(J)V'}

def main():
    out = Path('D:/PS4-Java-Builds/nio-fs-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    inputs, commands = {}, []
    def bind(path, expected=None):
        row = b.binding(path, expected); inputs[row['path']] = row; return row
    env = dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'): env.pop(key,None)
    def run(args, name):
        args = list(map(str,args)); result = subprocess.run(args,capture_output=True,text=True,env=env,timeout=120)
        log = out/(name+'.log'); log.write_text(result.stdout+result.stderr,encoding='utf-8')
        commands.append({'name':name,'command':args,'exitCode':result.returncode,'log':str(log)})
        if result.returncode: raise RuntimeError(name+' failed: '+str(log))
        return result.stdout
    bind(__file__); bind(ROOT/'native/libnio/build.py')
    metadata_path = ROOT/'artifacts/libnio-metadata-build.json'
    metadata = json.loads(metadata_path.read_text()); bind(metadata_path)
    if metadata['sourceCommit'] != b.PIN or metadata['status'] != 'compiled_and_strict_linked':
        raise ValueError('Require pinned metadata build')
    header = bind(metadata['generatedHeader']['path'],metadata['generatedHeader']['sha256'])
    declarations = re.findall(r'Method:\s*(\S+)\s*\* Signature:\s*(\S+)\s*\*/\s*JNIEXPORT\s+(\w+)\s+JNICALL\s+(\w+)\s*\(([^;]+)\);',Path(header['path']).read_text())
    inventory = [{'method':n,'descriptor':d,'returnType':t,'symbol':s,'arguments':a.strip()}
                 for n,d,t,s,a in declarations if n in METHODS]
    if {r['method']:r['descriptor'] for r in inventory} != METHODS: raise ValueError('Pinned JNI declarations differ')
    # Revalidate the declaration source against the pinned git object, rather
    # than trusting a previously generated header's filename.
    declaration = metadata['javaSourceDeclaration']; bind(declaration['path'],declaration['sha256'])
    data = Path(declaration['path']).read_bytes().replace(b'\r\n',b'\n')
    import hashlib
    blob = hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
    if blob != declaration['gitBlob']: raise ValueError('Declaration Git blob changed')
    for name in ('clang++.exe','llvm-ar.exe','llvm-nm.exe','llvm-readelf.exe','ld.lld.exe'): bind(b.LLVM/name)
    includes = [Path(header['path']).parent,ROOT/'native/nio-fs-v1',
                b.SOURCE/'src/java.base/share/native/include',b.SOURCE/'src/java.base/unix/native/include']
    flags = ['--target=x86_64-pc-freebsd12-elf','-std=c++17','-O2','-g','-fPIC','-ffunction-sections',
             '-fdata-sections','-fno-stack-protector','-D__ORBIS__=1','-D_GNU_SOURCE=1',
             '-D_ALLBSD_SOURCE=1','-nostdinc++','-isysroot',b.SDK,'-isystem',b.SDK/'include',
             '-isystem',b.SDK/'include/c++/v1','-Wall','-Wextra','-Werror']
    for path in includes: flags += ['-I',path]
    units = []
    for name in ('orbis_fs.cpp','orbis_fs_jni.cpp','kernel_api.cpp'):
        src = ROOT/'native/nio-fs-v1'/name; obj = out/(src.stem+'.o'); dep = out/(src.stem+'.d')
        bind(src)
        run([b.LLVM/'clang++.exe',*flags,'-MD','-MF',dep,'-c',src,'-o',obj],'compile-'+src.stem)
        raw = obj.read_bytes()
        if raw[:6] != b'\x7fELF\x02\x01' or int.from_bytes(raw[18:20],'little') != 62: raise ValueError('Not target ELF')
        for token in re.split(r'(?<!\\)\s+',dep.read_text().replace('\\\n',' ').split(': ',1)[1].strip()):
            path = Path(token.replace('\\ ',' ')).resolve()
            if path.is_file(): bind(path)
        units.append({'source':bind(src),'object':bind(obj)})
    archive = out/'libnio-fs-orbis-v1.a'
    run([b.LLVM/'llvm-ar.exe','rcs',archive,*[u['object']['path'] for u in units]],'archive')
    nm = run([b.LLVM/'llvm-nm.exe','--defined-only',archive],'archive-symbols')
    exported = sorted(set(re.findall(r'\bT\s+(Java_\S+)\s*$',nm,re.M)))
    required = sorted(r['symbol'] for r in inventory)
    if exported != required: raise ValueError('Wrong JNI surface: '+repr(exported))
    dep = metadata['runtimeCandidate']; bind(dep['path'],dep['sha256'])
    old = metadata['archive']; bind(old['path'],old['sha256'])
    candidate = out/'nio-fs-strict-dependency-candidate.so'
    for name in ('libc.a','libkernel.so','libclang_rt.builtins-x86_64.a'): bind(b.SDK/'lib'/name)
    run([b.LLVM/'ld.lld.exe','-m','elf_x86_64','-shared','--no-undefined','--error-limit=0',
         '--whole-archive',archive,old['path'],'--no-whole-archive',dep['path'],
         '-L'+str(b.SDK/'lib'),'-lc','-lkernel',b.SDK/'lib/libclang_rt.builtins-x86_64.a','-o',candidate],'strict-link')
    dynamic = run([b.LLVM/'llvm-readelf.exe','--dyn-syms',candidate],'candidate-dynamic-symbols')
    for symbol in ('access','__error','sceKernelOpen','sceKernelRead','sceKernelWrite','sceKernelClose','sceKernelGetdents'):
        if not re.search(r'\bUND\s+'+symbol+r'(?:\s|$)',dynamic): raise ValueError('Expected kernel import missing: '+symbol)
    run([b.LLVM/'llvm-readelf.exe','-d',candidate],'candidate-needed')
    for row in list(inputs.values()): b.binding(row['path'],row['sha256'])
    result = {'schema':1,'status':'compiled_and_strict_dependency_linked','target':'ps4','sourceCommit':b.PIN,
              'outputDirectory':str(out),'builder':bind(__file__),'inputs':list(inputs.values()),'commands':commands,
              'metadataBuild':b.binding(metadata_path),'generatedHeader':header,'javaSourceDeclaration':declaration,
              'jniMethods':inventory,'jniExportCount':len(required),'requiredSymbols':required,
              'units':units,'archive':bind(archive),'strictDependencyCandidate':bind(candidate),
              'allBoundInputsUnchangedAfterBuild':True,'runtimeRegistryModified':False,'vmRebuilt':False,
              'consoleTested':False,'targetJniExecuted':False,'javaFilesStreamSupported':False,
              'cryptoPolicyLoadingSupported':False,'nativePlayEnabled':False,
              'scope':'Independent filesystem primitives/JNI archive. Strict dependency link, not full current VM integration. FileChannel/NativeThread closure and hardware validation remain.'}
    text = json.dumps(result,indent=2)+'\n'
    path = ROOT/'artifacts/nio-fs-build-v1.json'; path.write_text(text,encoding='utf-8')
    (out/'build-report.json').write_text(text,encoding='utf-8')
    print(json.dumps({'status':result['status'],'jniExports':len(required),'report':str(path)}))

if __name__ == '__main__': main()
