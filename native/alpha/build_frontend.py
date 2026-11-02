#!/usr/bin/env python3
"""AliLauncher — created and maintained by AliHashemYT.

Compile the preserved 2.31 launcher/frontend and alpha application-DNS adapters
into an Orbis archive, with explicit public headers and no historical receipts,
generated engine directories or inherited object files. This archive still
requires the separately built game engine/JVM/graphics providers when linked.
"""
from pathlib import Path, PurePosixPath
import argparse, hashlib, importlib.util, json, os, subprocess, tarfile, shlex
ROOT=Path(__file__).resolve().parents[2];BASE=ROOT/'native/launcher-v231'
SOURCES=[*['core/'+s+'.cpp' for s in ['open_recovery','copy_file','loading_screen','ui_layout','directory_policy','file_budget','store','ui','platform','services','catalog_ui','account','r4_bridge','artwork','ali_actions']],
    *['input/'+s+'.cpp' for s in ['model','orbis_input','touchpad']],
    *['auth/'+s+'.cpp' for s in ['platform_session','handoff','shared_capability','native_ui']],
    'auth/qrcodegen/qrcodegen.c','io_profile.c']

def binding(path):
    with path.open('rb')as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    return {'bytes':path.stat().st_size,'sha256':sha}

def compat_headers(archive,out):
    out.mkdir()
    with tarfile.open(archive,'r:gz')as tar:
        total=0
        for member in tar:
            p=PurePosixPath(member.name)
            if p.is_absolute() or any(x in ['..','.'] for x in p.parts) or '\\' in member.name or ':' in member.name:raise ValueError('Unsafe public source archive path')
            if len(p.parts)<2:continue
            relative=Path(*p.parts[1:]);dest=out/relative
            if not dest.resolve().is_relative_to(out.resolve()) or not(member.isfile() or member.isdir()):raise ValueError('Source links/devices are not accepted')
            if member.isdir():dest.mkdir(parents=True,exist_ok=True);continue
            total+=member.size
            if member.size>2*1024*1024 or total>16*1024*1024:raise ValueError('Public header source archive outside bounds')
            dest.parent.mkdir(parents=True,exist_ok=True)
            with tar.extractfile(member)as src,dest.open('xb')as target:target.write(src.read())
    return out/'include'

def build(compiler,toolchain,cache,out,fetch=False):
    lock=json.loads((ROOT/'release/dependencies.lock.json').read_text(encoding='utf8'))
    spec=importlib.util.spec_from_file_location('alpha_fetch',ROOT/'scripts/alpha-fetch.py');fetcher=importlib.util.module_from_spec(spec);spec.loader.exec_module(fetcher)
    deps={}
    for name in ['orbis-compat','bridge-jni-header','bridge-jni-md-header']:
        row=next(r for r in lock['downloads'] if r['id']==name);deps[name]=fetcher.fetch(row,cache,offline=not fetch)
    out.mkdir(parents=True,exist_ok=False);compat=compat_headers(deps['orbis-compat'],out/'orbis-compat-source')
    sources=[BASE/p for p in SOURCES]+[ROOT/'native/alpha/network/dns_config.cpp',ROOT/'native/alpha/network/dns_wrap.cpp']
    # Content-derived identity stays deterministic across repeated builds.
    identity=hashlib.sha256(b''.join(p.read_bytes() for p in sources)).hexdigest()
    (out/'identity.h').write_text('#pragma once\n#define PS4JAVA_GPU_BUILD_ID "alilauncher-alpha-'+identity[:16]+'"\n',encoding='utf8',newline='\n')
    (out/'jni_abi_check.h').write_text('#include <jni.h>\n#ifdef __cplusplus\nstatic_assert(sizeof(jint)==4 && sizeof(jlong)==8 && sizeof(void*)==8,"JNI ABI");\n#else\n_Static_assert(sizeof(jint)==4 && sizeof(jlong)==8 && sizeof(void*)==8,"JNI ABI");\n#endif\n',encoding='utf8',newline='\n')
    includes=[out,cache,BASE/'core',BASE/'input',BASE/'auth',BASE/'third_party/stb',ROOT/'native/nio-fs-v1',ROOT/'native/lwjgl/glfw/devices',
        ROOT/'native/minecraft-c1-v183',ROOT/'native/openjdk',ROOT/'native/gpu/window-v117',ROOT/'native/gpu',ROOT/'native/legacy-runtime-v227']
    flags=['--target=x86_64-pc-freebsd12-elf','-O2','-g','-fPIC','-fno-stack-protector','-Wframe-larger-than=8192','-Werror','-fstack-usage',
        '-D__ORBIS__=1','-D__PS4__=1','-D_BSD_SOURCE=1','-D_GNU_SOURCE=1','-isysroot',str(toolchain),
        '-isystem',str(toolchain/'include/c++/v1'),'-isystem',str(compat),'-isystem',str(toolchain/'include'),
        '-include',str(out/'jni_abi_check.h')]
    prefixes=[(ROOT,'/alilauncher'),(toolchain,'/tools/openorbis-0.5.4'),(cache,'/sources/public-compile-headers'),
              (compiler.parent.parent,'/tools/llvm-mingw-20250709'),(out,'/build/frontend')]
    for path,target in prefixes:flags+=['-ffile-prefix-map='+str(path)+'='+target,'-fdebug-prefix-map='+str(path)+'='+target]
    for directory in includes:flags+=['-I',str(directory)]
    objects=[];steps=[];headers={}
    for p in sources:
        rel=p.relative_to(ROOT).as_posix();name=rel.replace('/','_')+'.o';dest=out/name
        args=[str(compiler),*flags,'-std=c11' if p.suffix=='.c' else '-std=c++17']
        if p.suffix=='.c':args+=['-x','c']
        dependencies=out/(name+'.d')
        args+=['-MD','-MF',str(dependencies),'-c',str(p),'-o',str(dest)]
        result=subprocess.run(args,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=180)
        (out/(name+'.log')).write_text(result.stdout+result.stderr,encoding='utf8',newline='\n')
        if result.returncode:raise RuntimeError('Orbis compile failed: '+rel+'; inspect '+str(out/(name+'.log')))
        raw=dest.read_bytes()
        if raw[:6]!=b'\x7fELF\x02\x01' or int.from_bytes(raw[16:18],'little')!=1 or int.from_bytes(raw[18:20],'little')!=62:raise ValueError('Expected x86-64 ELF relocatable object')
        deptext=dependencies.read_text(encoding='utf8').replace('\\\n','')
        for name in shlex.split(deptext.split(': ',1)[1]):
            header=Path(name).resolve();label=None
            for directory,prefix in prefixes:
                if header.is_relative_to(directory):label=prefix+'/'+header.relative_to(directory).as_posix()
            if label is None:raise ValueError('Undeclared compiler/header provider; inspect dependency file')
            headers[label]=binding(header)
        objects.append(dest);steps.append({'source':rel,'sourceBinding':binding(p),'object':binding(dest),'elf64TargetVerified':True})
        print('compiled '+rel,flush=True)
    archive=out/'libalilauncher_frontend.a';ar=compiler.with_name('llvm-ar.exe' if os.name=='nt' else 'llvm-ar')
    subprocess.run([str(ar),'rcsD',str(archive),*map(str,objects)],check=True,capture_output=True,timeout=120)
    result={'schema':1,'creator':'AliHashemYT','status':'native_frontend_source_archive_built','archive':binding(archive),'objects':steps,
        'compiler':binding(compiler),'transitiveCompileInputs':headers,
        'dependencies':{name:binding(p)for name,p in deps.items()},'noHistoricalReceiptRead':True,'inheritedObjectsUsed':False,
        'requiredLinkOption':'--wrap=ps4java_dns_configure','fullEngineLinked':False,'physicalPs4Tested':False,'pkgBuilt':False}
    (out/'frontend-build.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8',newline='\n')
    print(json.dumps({'status':result['status'],'objects':len(objects),'archive':result['archive'],'fullEngineLinked':False}))
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--compiler',type=Path,default=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe')
    p.add_argument('--toolchain',type=Path,default=ROOT/'.deps/openorbis-0.5.4');p.add_argument('--cache',type=Path,default=ROOT/'.deps/alpha-downloads')
    p.add_argument('--output',type=Path,required=True);p.add_argument('--fetch',action='store_true');a=p.parse_args()
    build(a.compiler.resolve(),a.toolchain.resolve(),a.cache.resolve(),a.output.resolve(),a.fetch)
if __name__=='__main__':main()
