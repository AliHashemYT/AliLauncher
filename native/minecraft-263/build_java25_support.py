"""Build Java25 jimage/ZIP and real static JNI registry; no Java17 VM objects."""
from common import *
import importlib.util,re
verify_sources();out=output('java25-bootstrap-support');commands=[];units=[]
image=json.loads((ROOT/'artifacts/java25-source-image-v12.json').read_text(encoding='utf8'))
assert image['status']=='built_candidate' and not image['hostClassesCopied']
headers=Path(image['directory'])/'native-headers'
java=json.loads((ROOT/'artifacts/java25-libjava-v2.json').read_text(encoding='utf8'))
assert java['failedUnits']==0
spec=importlib.util.spec_from_file_location('port_helpers',ROOT/'native/openjdk/prepare-source.py')
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
z=json.loads((ROOT/'artifacts/zlib-native-build.json').read_text(encoding='utf8'))
zlib=bind(z['library']);assert zlib['sha256']==z['librarySha256']
flags=[LLVM/'clang++.exe','--target=x86_64-pc-freebsd12-elf','-std=c++17','-O2','-g','-fPIC',
    '-D__ORBIS__=1','-D_GNU_SOURCE=1','-D_ALLBSD_SOURCE=1','-DSTATIC_BUILD=1','-fno-exceptions','-fno-rtti',
    '-fno-stack-protector','-ffunction-sections','-fdata-sections','-nostdinc++','-isysroot',SDK,
    '-isystem',SDK/'include','-isystem',SDK/'include/c++/v1']
for p in [headers,Path(java['outputDirectory'])/'generated',ROOT/'native/openjdk',ROOT/'native/openjdk/include',ROOT/'native/libjava',
    Path(z['library']).parent/'include',ROOT/'native/libnio',SOURCE/'src/java.base/share/native/include',SOURCE/'src/java.base/unix/native/include',
    SOURCE/'src/java.base/share/native/libjava',SOURCE/'src/java.base/unix/native/libjava',SOURCE/'src/hotspot/share/include',
    SOURCE/'src/hotspot/os/posix/include',SOURCE/'src/java.base/share/native/libzip',SOURCE/'src/java.base/unix/native/libzip',
    SOURCE/'src/java.base/share/native/libjimage']:
    flags+=['-I',p]

def compile(source,text=None,library=None):
    origin=bind(source);target=source
    if text is not None:
        target=out/source.name;target.write_text(text,encoding='utf8')
    obj=out/(target.stem+'.o');c=list(flags)
    if target.suffix=='.c':
        c[0]=LLVM/'clang.exe';c=[x for x in c if x not in ['-std=c++17','-fno-rtti','-fno-exceptions','-nostdinc++']];c+=['-std=c11']
    if library:c+=['-DLIBRARY_NAME='+library]
    r=run([*c,'-c',target,'-o',obj],out,target.stem,240);r.update(upstream=origin,source=bind(target))
    units.append(r)
    if r['exitCode']:raise RuntimeError(r['log']['path'])
    r['object']=bind(obj);return obj

objects=[]
for name in ['Adler32','CRC32','Deflater','Inflater','zip_util']:
    source=SOURCE/'src/java.base/share/native/libzip'/(name+'.c')
    objects.append(compile(source,library='zip'))
for name in ['endian','imageDecompressor','imageFile','jimage','NativeImageBuffer']:
    source=SOURCE/'src/java.base/share/native/libjimage'/(name+'.cpp');text=source.read_text(encoding='utf8')
    if name=='imageDecompressor':
        original=h.extract_function(text,'static void* findEntry(')
        text=text.replace(original,'extern "C" jboolean ZIP_InflateFully(void*, jlong, void*, jlong, char**);\n'
            'static void* findEntry(const char* name) {\n'
            '  return strcmp(name,"ZIP_InflateFully")==0 ? reinterpret_cast<void*>(&ZIP_InflateFully) : nullptr;\n}',1)
    if name=='imageFile':
        anchor='    assert(_index_data && "image file not memory mapped");';assert text.count(anchor)==1
        text=text.replace(anchor,'    if (_index_data == nullptr) { close(); return false; }\n'+anchor,1)
    objects.append(compile(source,text,library='jimage'))
source=SOURCE/'src/java.base/unix/native/libjimage/osSupport_unix.cpp';text=source.read_text(encoding='utf8')
text='#include "orbis_file_stat.h"\n'+text
body=h.extract_function(text,'jlong osSupport::size(')
text=text.replace(body,'jlong osSupport::size(const char* path) {\n  int64_t bytes=-1;\n  return ps4jvm_regular_file_size(path,&bytes)==0 ? bytes : -1;\n}',1)
objects.append(compile(source,text,library='jimage'))
# Route builtin lookup to real linked JNI functions, not dlopen(NULL).
source=SOURCE/'src/java.base/unix/native/libjava/jni_util_md.c';text=source.read_text(encoding='utf8')
text='#include "orbis_builtin_java.h"\n'+text
body=h.extract_function(text,'void* getProcessHandle()')
text=text.replace(body,'void* getProcessHandle() { return ps4jvm_builtin_java_handle(); }',1)
jni=compile(source,text,library='java')
source=SOURCE/'src/java.base/unix/native/libjava/canonicalize_md.c'
canonical=compile(source,'#define realpath ps4jvm_zero_native_realpath\n'+source.read_text(encoding='utf8'),library='java')
java_objects=[Path(x['object']['path']) for x in java['units'] if Path(x['upstream']['path']).name not in ['jni_util_md.c','canonicalize_md.c']]+[jni,canonical]
# Recompile the existing checked Orbis metadata backend against actual25 JNI.
# The old17 stat0 returned void; the25 adapter has the genuine int-errno ABI.
header=(headers/'sun_nio_fs_UnixNativeDispatcher.h').read_text(encoding='utf8')
assert re.search(r'Method:\s*stat0\s*\* Signature:\s*\(JLsun/nio/fs/UnixFileAttributes;\)I',header)
attributes=(SOURCE/'src/java.base/unix/classes/sun/nio/fs/UnixFileAttributes.java').read_text(encoding='utf8')
for name,kind in [('st_mode','int'),('st_size','long'),('st_atime_sec','long'),('st_atime_nsec','long'),('st_nlink','int')]:
    assert re.search(r'private\s+'+kind+r'\s+'+name+r'\s*;',attributes)
objects.append(compile(SOURCE/'src/java.base/share/native/libnio/nio_util.c',library='nio'))
objects.append(compile(ROOT/'native/libnio/orbis_metadata.cpp',library='nio'))
objects.append(compile(HERE/'java25_nio.cpp',library='nio'))
# Related access/open/close/directory/read/write JNI contracts changed too.
# Recompile the proven OS adapter, not old VM objects or desktop native code.
from prepare_fs25 import prepare
filesystem=prepare(out,headers)
flags+=['-I',ROOT/'native/nio-fs-v1']
objects.append(compile(ROOT/'native/nio-fs-v1/orbis_fs.cpp',library='nio'))
objects.append(compile(ROOT/'native/nio-fs-v1/kernel_api.cpp',library='nio'))
objects.append(compile(Path(filesystem['source']['path']),library='nio'))
# Extend a private recompile of the strict registry; never mutate old runtime.
objects.append(compile(ROOT/'native/libjava/orbis_io.cpp'))
source=ROOT/'native/openjdk/orbis_zero_builtin_java.cpp';text=source.read_text(encoding='utf8')
anchor='&& strcmp(name, "JNI_OnLoad_zip")';assert text.count(anchor)==1
text=text.replace(anchor,anchor+' && strcmp(name, "JNI_OnLoad_nio")')
objects.append(compile(source,text))
archives=[]
for name,rows in [('libjava25-bootstrap.a',java_objects),('libjimage25-zip-bootstrap.a',objects)]:
    archive=out/name;r=run([LLVM/'llvm-ar.exe','rcs',archive,*rows],out,'archive-'+name);commands.append(r)
    assert r['exitCode']==0;archives.append(bind(archive))
exports=set()
for a in archives:
    r=run([LLVM/'llvm-nm.exe','-g','--defined-only','--just-symbol-name',a['path']],out,'exports-'+Path(a['path']).stem);commands.append(r)
    assert not r['exitCode'];exports.update(Path(r['log']['path']).read_text(encoding='utf8').splitlines())
symbols=sorted(x for x in exports if re.fullmatch(r'Java_[A-Za-z0-9_]+',x) or x in ['JNI_OnLoad_java','JNI_OnLoad_jimage','JNI_OnLoad_zip','JNI_OnLoad_nio'])
assert set(['JNI_OnLoad_java','JNI_OnLoad_jimage','JNI_OnLoad_zip','JNI_OnLoad_nio','Java_sun_nio_fs_UnixNativeDispatcher_stat0']).issubset(symbols)
table=out/'java25_builtin_table.cpp'
table.write_text('#include "orbis_builtin_java.h"\n'+''.join('extern "C" void ali25_symbol_'+str(i)+'() __asm__("'+s+'");\n' for i,s in enumerate(symbols))+
    'static const Ps4jvmBuiltinSymbol symbols[]={\n'+''.join('{"'+s+'", &ali25_symbol_'+str(i)+'},\n' for i,s in enumerate(symbols))+
    '};\nextern "C" int ps4jvm_register_compiled_java() { return ps4jvm_register_builtin_java(symbols,sizeof(symbols)/sizeof(symbols[0])); }\n',encoding='utf8')
table_obj=compile(table)
report('java25-bootstrap-support-v4.json',dict(schema=1,status='Java25_native_bootstrap_components_not_executed',outputDirectory=str(out),
    sourceCommit='2ec605459248a1a1414271800a5af2431cd2dabe',imageReceipt=bind(ROOT/'artifacts/java25-source-image-v12.json'),
    units=units,commands=commands,archives=archives,builtinTable=bind(table_obj),builtinSymbols=symbols,zlib=zlib,
    libjavaReceipt=bind(ROOT/'artifacts/java25-libjava-v2.json'),canonicalizer=bind(canonical),nativeRealpathAdapterRequired=True,
    nio25StatReturnsErrno=True,nio25Capabilities=0,nioComplete=False,filesystem=filesystem,
    nioAbiInputs=[bind(headers/'sun_nio_fs_UnixNativeDispatcher.h'),bind(SOURCE/'src/java.base/unix/classes/sun/nio/fs/UnixFileAttributes.java')],
    java17VmObjectsReused=0,consoleJava25Executed=False))
