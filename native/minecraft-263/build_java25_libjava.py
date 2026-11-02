"""Compile actual Java25 shared/Unix/BSD libjava with exact new JNI headers."""
from common import *
from concurrent.futures import ThreadPoolExecutor
import re
verify_sources();out=output('java25-libjava');gen=out/'generated';gen.mkdir()
image=max(Path('G:/OrbisCraft-Builds/java25-source-image').iterdir(),key=lambda p:p.name)
headers=image/'native-headers';assert len(list(headers.glob('*.h')))>20,'Source-built Java25 JNI headers required'
classfile=SOURCE/'src/java.base/share/native/include/classfile_constants.h.template'
(gen/'classfile_constants.h').write_text(classfile.read_text(encoding='utf8').replace('@@VERSION_CLASSFILE_MAJOR@@','69').replace('@@VERSION_CLASSFILE_MINOR@@','0'),encoding='utf8')
native_dirs=[SOURCE/'src/java.base'/p/'native/libjava' for p in ['share','unix','bsd']]
flags=[LLVM/'clang.exe','--target=x86_64-pc-freebsd12-elf','-std=c11','-O2','-g','-fPIC','-fno-stack-protector','-ffunction-sections','-fdata-sections',
    '-D__ORBIS__=1','-D_GNU_SOURCE=1','-DBSD=1','-D_ALLBSD_SOURCE=1','-D_LARGEFILE64_SOURCE=1','-DSTATIC_BUILD=1','-DLIBRARY_NAME=java',
    '-DVERSION_STRING="25.0.5-orbis-research"','-DARCHPROPNAME="amd64"','-isysroot',SDK,'-isystem',SDK/'include']
includes=[headers,gen,*native_dirs,SOURCE/'src/java.base/share/native/include',SOURCE/'src/java.base/unix/native/include',
    SOURCE/'src/hotspot/share/include',SOURCE/'src/hotspot/os/posix/include',ROOT/'native/libjava',ROOT/'native/openjdk',ROOT/'native/openjdk/include']
for p in includes:flags+=['-I',p]
sources=sorted(p for d in native_dirs for p in d.glob('*.c'));units=[]
def compile_unit(source):
    original=bind(source);text=source.read_text(encoding='utf8');name=source.parent.parent.name+'-'+source.stem;target=source
    if source.name=='java_props_md.c':
        text=(ROOT/'native/libjava/orbis_properties.c').read_text(encoding='utf8')
        text=text.replace('sun_stdout_encoding','stdout_encoding').replace('sun_stderr_encoding','stderr_encoding')
        target=out/'orbis_properties25.c';target.write_text(text,encoding='utf8')
    elif source.name=='ProcessHandleImpl_bsd.c':target=ROOT/'native/libjava/orbis_process.c'
    elif source.name in ['io_util_md.c','UnixFileSystem_md.c','TimeZone_md.c']:
        # Java25 stopped spelling this stat64. Compilation alone would have
        # silently accepted the incompatible SDK stat layout: translate it.
        text='#include "orbis_io.h"\n'+text
        text=text.replace('struct stat64','Ps4jvmIoStat')
        text=re.sub(r'\bstruct stat\b','Ps4jvmIoStat',text)
        text=re.sub(r'\bfstat(?:64)?\s*\(','ps4jvm_io_fstat(',text)
        text=re.sub(r'\bstat(?:64)?\s*\(','ps4jvm_io_stat(',text)
        text=text.replace('ioctl(fd, FIONREAD, &n)','ps4jvm_io_pending(fd, &n)').replace('utimes(path, tv)','ps4jvm_io_set_times(path, tv[0].tv_sec, tv[0].tv_usec, tv[1].tv_sec, tv[1].tv_usec)')
        if source.name=='TimeZone_md.c':
            # Never guess a missing native lstat ABI. The upstream timezone
            # detector handles this error, falling back to configured/UTC TZ.
            text=text.replace('lstat(DEFAULT_ZONEINFO_FILE, &statbuf)','ali25_tz_lstat(DEFAULT_ZONEINFO_FILE, &statbuf)')
            text='#include "orbis_io.h"\n#include <errno.h>\nstatic int ali25_tz_lstat(const char* p, Ps4jvmIoStat* s) { (void)p;(void)s;errno=ENOTSUP;return -1; }\n'+text
        target=out/(name+'.c');target.write_text(text,encoding='utf8')
    obj=out/(name+'.o');r=run([*flags,'-c',target,'-o',obj],out,name,240);r.update(upstream=original,source=bind(target))
    if not r['exitCode']:r['object']=bind(obj)
    return r
with ThreadPoolExecutor(max_workers=3) as pool:units=list(pool.map(compile_unit,sources))
objects=[r['object'] for r in units if r['exitCode']==0]
archive=out/'libjava25-orbis-components.a';ar=run([LLVM/'llvm-ar.exe','rcs',archive,*[r['path'] for r in objects]],out,'archive-libjava-components')
report('java25-libjava-v2.json',dict(schema=1,status='actual_Java25_libjava_compile_inventory_not_executed',outputDirectory=str(out),
    sourceCommit='2ec605459248a1a1414271800a5af2431cd2dabe',nativeHeadersSource=str(headers),
    nativeHeaders=[bind(p) for p in sorted(headers.glob('*.h'))],units=units,archive=bind(archive) if not ar['exitCode'] else None,
    compiledUnits=sum(x['exitCode']==0 for x in units),failedUnits=sum(x['exitCode']!=0 for x in units),
    java17ClassLibraryObjectsReused=0,consoleJava25Executed=False,completeClassLibraryPort=False,existingRuntimeChanged=False))
