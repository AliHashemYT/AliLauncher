"""Strict-link the separate Java25 VM/native bootstrap, without the old VM."""
from common import *
import importlib.util,re
verify_sources();out=output('java25-bootstrap-link');commands=[];adapters=[]
core=json.loads((ROOT/'artifacts/java25-orbis-core-v3.json').read_text(encoding='utf8'))
assembly=json.loads((ROOT/'artifacts/java25-orbis-assembly-v1.json').read_text(encoding='utf8'))
support=json.loads((ROOT/'artifacts/java25-bootstrap-support-v4.json').read_text(encoding='utf8'))
image=json.loads((ROOT/'artifacts/java25-source-image-v12.json').read_text(encoding='utf8'))
spec=importlib.util.spec_from_file_location('port_helpers',ROOT/'native/openjdk/prepare-source.py')
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
primitive=core['updatedPlatformUnits'][0];flags=primitive['command'][:primitive['command'].index('-c')]
flags+=['-I',ROOT/'native/ps4','-I',ROOT/'native/minecraft-c1-v182','-I',Path(image['directory'])/'native-headers',
    '-I',SOURCE/'src/java.base/share/native/libjava','-I',SOURCE/'src/java.base/unix/native/libjava']
rows=list(core['units']);replacements={}
def compile(source,text=None,extra=()):
    source=Path(source);origin=bind(source);target=source
    if text is not None:
        target=out/source.name;target.write_text(text,encoding='utf8')
    obj=out/(source.stem+'.o');c=list(flags)
    if source.suffix=='.c':
        c[0]=LLVM/'clang.exe';c=[x for x in c if x not in ['-std=c++17','-fno-rtti','-fno-exceptions','-nostdinc++']];c+=['-std=c11']
    r=run([*c,*extra,'-c',target,'-o',obj],out,source.stem,240)
    r.update(source=bind(target),origin=origin);commands.append(r)
    if r['exitCode']:raise RuntimeError(r['log']['path'])
    r['object']=bind(obj);return r['object']
def unit(name):
    candidates=[x for x in rows if Path(x['source']['path']).name==name];assert len(candidates)==1,name
    return candidates[0]
# Genuine upstream static-library selector is intentionally a separate unit.
linktype=unit('linkType.cpp');replacements[linktype['object']['path']]=compile(linktype['source']['path'],extra=['-DSTATIC_BUILD=1'])
sem=unit('semaphore_posix.cpp');text=Path(sem['source']['path']).read_text(encoding='utf8')
for call in ['init','destroy','post','wait','trywait','timedwait']:
    anchor='sem_'+call+'(';assert text.count(anchor)==1
    text=text.replace(anchor,'ps4jvm_orbis_'+anchor)
replacements[sem['object']['path']]=compile(sem['source']['path'],'#include "orbis_semaphore.h"\n'+text)
primtext=Path(primitive['source']['path']).read_text(encoding='utf8')
assert primtext.count('pinned_image_bytes = 35736145ULL')==1
primtext=primtext.replace('pinned_image_bytes = 35736145ULL','pinned_image_bytes = '+str(image['runtimeImage']['bytes'])+'ULL')
primtext=primtext.replace('Orbis Zero runtime','Orbis Java25 runtime').replace('Orbis Zero probe','Orbis Java25 probe')
primtext=primtext.replace('Orbis Zero research port; OS signals and JVM image are not yet verified',
    'Orbis Java25 bring-up; complete VM execution is not yet verified')
primtext=primtext.replace('x86-64; one active processor by initial research policy',
    'x86-64; processor count follows explicit bring-up policy, not an affinity measurement')
prim=compile(primitive['source']['path'],primtext)
# os::lookup_function serves the real static native exports, not dlopen(NULL).
posix=unit('os_posix.cpp');text=Path(posix['source']['path']).read_text(encoding='utf8')
text='#include "orbis_builtin_java.h"\nextern "C" void* ali25_lookup_aux(const char*);\n'+text
def body(signature,content):
    global text
    old=h.extract_function(text,signature);head=old[:old.index('{')+1];text=text.replace(old,head+'\n'+content+'\n}',1)
body('void* os::get_default_process_handle()','  return ps4jvm_builtin_java_handle();')
body('void* os::dll_lookup(','''  void* address=nullptr;
  if (handle==ps4jvm_builtin_java_handle()) {
    if (ps4jvm_builtin_java_lookup(handle,name,&address)==0) return address;
    return ali25_lookup_aux(name);
  }
  int code=ps4jvm_module_lookup(handle,name,&address);
  if(code) { errno=code>0?code:EIO; return nullptr; } return address;''')
body('void* os::lookup_function(','''  void* address=nullptr;
  if(ps4jvm_builtin_java_lookup(ps4jvm_builtin_java_handle(),name,&address)==0) return address;
  return ali25_lookup_aux(name);''')
body('void os::dll_unload(','''  if(lib==ps4jvm_builtin_java_handle()) return;
  int code=ps4jvm_module_close(lib);if(code)warning("Orbis module unload failed: %d",code);''')
body('bool os::has_allocatable_memory_limit(','''  if(limit) *limit=0;errno=ENOTSUP;return false;''')
replacements[posix['object']['path']]=compile(posix['source']['path'],text)
# Recompile the stable low-level Orbis implementation with the native mmap bit.
source=ROOT/'native/ps4/runtime_host.cpp';text=source.read_text(encoding='utf8').replace('namespace {','#undef MAP_ANON\n#define MAP_ANON 0x1000\nnamespace {',1)
adapters.append(compile(source,text))
for relative in ['native/openjdk/orbis_module_bridge.cpp','native/openjdk/orbis_memory.cpp','native/openjdk/orbis_memory_audit.cpp',
    'native/openjdk/orbis_signal_context.cpp','native/openjdk/orbis_zero_signals.cpp','native/openjdk/orbis_zero_sigjmp.cpp',
    'native/openjdk/orbis_semaphore.cpp','native/minecraft-c1-v182/orbis_heap.cpp','native/minecraft-c1-v182/direct_heap.cpp']:
    adapters.append(compile(ROOT/relative))
adapters.append(compile(HERE/'java25_stat.cpp'))
adapters.append(compile(HERE/'java25_smoke_policy.cpp'))
from prepare_realpath25 import prepare
realpath=prepare(out);adapters.append(compile(realpath['source']['path']))
tls=json.loads((ROOT/'artifacts/openal-embedded-runtime-build.json').read_text(encoding='utf8'))['compatResolution']['threadDestructor']['privateSource']
assert bind(tls['path'])==tls
adapters.append(compile(tls['path']))
obj=out/'owned-jump-asm.o';r=run([LLVM/'clang.exe','--target=x86_64-pc-freebsd12-elf','-g','-fPIC','-c',ROOT/'native/openjdk/orbis_zero_sigjmp.S','-o',obj],out,'owned-jump-assembly');commands.append(r);assert not r['exitCode'];adapters.append(bind(obj))
# Resolve only actual C exports; function aliases take addresses, never invoke
# an incorrectly declared prototype. All entries originate in linked archives.
exports=set()
for a in support['archives']:
    assert bind(a['path'])==a
    r=run([LLVM/'llvm-nm.exe','-g','--defined-only','--just-symbol-name',a['path']],out,'exports-'+Path(a['path']).stem);commands.append(r)
    exports.update(Path(r['log']['path']).read_text(encoding='utf8').splitlines())
aux=sorted(x for x in exports if x.startswith(('ZIP_','JIMAGE_')) or x=='JDK_Canonicalize')
assert {'JDK_Canonicalize','JIMAGE_Open','JIMAGE_GetResource','ZIP_Open','ZIP_CRC32'}.issubset(aux)
source=out/'bootstrap_aux.cpp';source.write_text('#include <string.h>\n'+''.join('extern "C" void aux_'+str(i)+'() __asm__("'+s+'");\n' for i,s in enumerate(aux))+
    'extern "C" void* ali25_lookup_aux(const char* name){if(!name)return nullptr;\n'+''.join('if(!strcmp(name,"'+s+'"))return reinterpret_cast<void*>(&aux_'+str(i)+');\n' for i,s in enumerate(aux))+'return nullptr;}\n',encoding='utf8')
adapters.append(compile(source))
objects=[replacements.get(x['object']['path'],x['object']) for x in rows]+[prim]+assembly['objects']+adapters
rsp=out/'archive.rsp';rsp.write_text('\n'.join('"'+x['path'].replace('\\','/')+'"' for x in objects),encoding='utf8')
archive=out/'libhotspot25-orbis-bootstrap.a';r=run([LLVM/'llvm-ar.exe','rcs',archive,'@'+str(rsp)],out,'archive-bootstrap');commands.append(r);assert not r['exitCode']
dest=out/'java25-native-bootstrap.so'
c=[LLVM/'ld.lld.exe','-m','elf_x86_64','-shared','--no-undefined','--eh-frame-hdr','-T',ROOT/'native/openjdk/orbis-unwind.ld',
    '--wrap=stat','--wrap=fstat','--wrap=lstat','--whole-archive',archive,*[a['path'] for a in support['archives']],
    support['builtinTable']['path'],'--no-whole-archive',support['zlib']['path'],'-L'+str(SDK/'lib'),'-lc++','-lc++abi','-lc','-lkernel',SDK/'lib/libclang_rt.builtins-x86_64.a','-o',dest]
rsp=out/'link.rsp';rsp.write_text('\n'.join('"'+str(x).replace('\\','/')+'"' for x in c[1:]),encoding='utf8')
r=run([c[0],'@'+str(rsp)],out,'strict-bootstrap-link',600);commands.append(r)
report('java25-bootstrap-link-v5.json',dict(schema=1,status='strict_linked' if r['exitCode']==0 else 'native_link_blocked',
    outputDirectory=str(out),commands=commands,archive=bind(archive),objects=objects,bootstrap=bind(dest) if dest.exists() else None,
    imageReceipt=bind(ROOT/'artifacts/java25-source-image-v12.json'),supportReceipt=bind(ROOT/'artifacts/java25-bootstrap-support-v4.json'),
    realpathAdapter=realpath,
    nativeStatTranslation=True,nativeSemaphoreAdapter=True,actualStaticVmSelector=True,threadDestructorSource=tls,
    java17VmObjectsReused=0,consoleJava25Executed=False,ps4InputOrGameRuntimeChanged=False))
if r['exitCode']:raise SystemExit(1)
