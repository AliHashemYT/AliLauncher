"""Separate genuine libffi3.8 Orbis archive for3.4.3, no stable archive edits."""
from common import *
import re,shutil,tarfile
pin=json.loads((HERE/'libffi38-source.lock.json').read_text(encoding='utf8'));assert bind(pin['archive']['path'])==pin['archive']
source=Path(pin['sourceDirectory']);out=output('libffi38-orbis');inc=out/'include';inc.mkdir();commands=[];units=[]
header=(source/'include/ffi.h.in').read_text(encoding='utf8')
assert '3.8.0' in (source/'configure.ac').read_text(encoding='utf8')
for k,v in {'VERSION':'3.8.0','FFI_VERSION_STRING':'3.8.0','FFI_VERSION_NUMBER':'30800','TARGET':'X86_64','HAVE_LONG_DOUBLE':'1','FFI_EXEC_TRAMPOLINE_TABLE':'0'}.items():header=header.replace('@'+k+'@',v)
assert not re.search(r'@[A-Z_]+@',header)
(inc/'ffi.h').write_text(header,encoding='utf8');shutil.copyfile(source/'src/x86/ffitarget.h',inc/'ffitarget.h')
config=(ROOT/'native/libffi/fficonfig-orbis.h').read_text(encoding='utf8').replace('3.4.8','3.8.0')
# OpenOrbis's generic unistd header exposes desktop sysconf selector30. Use the
# real linked getpagesize API, as the verified JVM and LWJGL adapter do, rather
# than forwarding that desktop selector into the native Orbis sysconf import.
# This is a libffi configuration seam, not a global sysconf replacement.
config+='\n#define malloc_getpagesize getpagesize()\n'
(inc/'fficonfig.h').write_text(config,encoding='utf8')
flags=['--target=x86_64-pc-freebsd12-elf','-O2','-g','-fPIC','-fno-stack-protector','-funwind-tables','-DNDEBUG=1',
    '-isysroot',SDK,'-isystem',SDK/'include','-I',inc,'-I',source/'include','-I',source/'src','-I',source/'src/x86']
r=run([LLVM/'clang.exe',*flags,'-std=gnu11','-Werror','-c',ROOT/'native/libffi/config-check.c','-o',out/'config-check.o'],out,'target-ABI-layout')
commands.append(r);assert not r['exitCode'],r['log']['path']
names=['src/prep_cif.c','src/types.c','src/raw_api.c','src/java_raw_api.c','src/closures.c','src/tramp.c',
    'src/x86/ffi64.c','src/x86/unix64.S','src/x86/ffiw64.c','src/x86/win64.S']
with tarfile.open(pin['archive']['path'],'r:gz') as tar:
    entries={m.name.split('/',1)[1]:m for m in tar.getmembers() if m.isfile() and '/' in m.name}
    for name in names:assert (source/name).read_bytes()==tar.extractfile(entries[name]).read()
for name in names:
    p=source/name;target=p;obj=out/(name.replace('/','-')+'.o');extra=['-std=gnu11'] if p.suffix=='.c' else []
    if name=='src/closures.c':
        text=p.read_text(encoding='utf8');assert text.count('sysconf(_SC_PAGESIZE)')==2
        target=out/'closures.c';target.write_text('/* AliLauncher Orbis page-query seam; original notices retained. */\n'+text.replace('sysconf(_SC_PAGESIZE)','getpagesize()'),encoding='utf8')
    r=run([LLVM/'clang.exe',*flags,*extra,'-c',target,'-o',obj],out,p.stem);r.update(upstream=bind(p),source=bind(target));units.append(r)
    assert not r['exitCode'],r['log']['path'];r['object']=bind(obj)
archive=out/'libffi38-orbis.a';r=run([LLVM/'llvm-ar.exe','rcs',archive,*[x['object']['path'] for x in units]],out,'archive');commands.append(r);assert not r['exitCode']
r=run([LLVM/'llvm-nm.exe','--defined-only','--format=posix',archive],out,'required-version-and-plan-symbols');commands.append(r);assert not r['exitCode']
text=Path(r['log']['path']).read_text(encoding='utf8')
required=['ffi_call','ffi_call_unix64','ffi_prep_cif','ffi_prep_cif_var','ffi_get_version','ffi_get_version_number','ffi_get_default_abi',
    'ffi_call_plan_alloc','ffi_call_plan_invoke','ffi_call_plan_free','ffi_call_plan_size']
for name in required:assert re.search(r'^'+name+r' T ',text,re.M),name
r=run([LLVM/'llvm-nm.exe','--undefined-only',next(x['object']['path'] for x in units if Path(x['source']['path']).name=='closures.c')],out,'closure-real-page-size-import')
commands.append(r);assert not r['exitCode']
imports=Path(r['log']['path']).read_text(encoding='utf8');assert re.search(r'\bU getpagesize$',imports,re.M) and not re.search(r'\bU sysconf$',imports,re.M)
report('libffi38-orbis-build-v1.json',dict(schema=1,status='actual_libffi38_Orbis_source_archive_built_not_executed',outputDirectory=str(out),
    sourcePin=bind(HERE/'libffi38-source.lock.json'),archive=bind(archive),includeDirectory=str(inc),headers=[bind(p) for p in inc.iterdir()],
    units=units,commands=commands,requiredSymbols=required,upstreamSourcePatched=True,sourceArchiveUnchanged=True,stableLibffiChanged=False,
    pageSizeApi='actual linked getpagesize; no desktop sysconf selector',physicalCallPlanTested=False,physicalClosureTested=False))
