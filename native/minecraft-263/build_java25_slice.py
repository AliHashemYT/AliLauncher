"""Compile genuine JDK25 C1/VM sources for Orbis, separately from Java17.

This is a porting slice. It cannot be installed or described as a working JVM.
Every compiler failure is retained as an explicit blocker.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,re,shutil,sys
from common import *
from prepare_java25_os import prepare

out=output('java25-orbis-slice');gen=out/'generated';gen.mkdir();tools=out/'host-tools';tools.mkdir()
commands=[]
def checked(c,label):
    r=run(c,out,label);commands.append(r)
    if r['exitCode']:raise RuntimeError(r['log']['path'])
    return r
v=(SOURCE/'make/conf/version-numbers.conf').read_text(encoding='utf8')
numbers={k:re.search(r'^DEFAULT_VERSION_'+k+r'=(\d+)',v,re.M)[1] for k in ['FEATURE','INTERIM','UPDATE','PATCH','CLASSFILE_MAJOR','CLASSFILE_MINOR']}
assert numbers['FEATURE']=='25' and numbers['CLASSFILE_MAJOR']=='69'
template=SOURCE/'src/java.base/share/native/include/classfile_constants.h.template'
(gen/'classfile_constants.h').write_text(template.read_text(encoding='utf8').replace('@@VERSION_CLASSFILE_MAJOR@@','69').replace('@@VERSION_CLASSFILE_MINOR@@','0'),encoding='utf8')
prims=SOURCE/'src/hotspot/share/prims';jvmti=gen/'jvmtifiles';jvmti.mkdir()
checked([JDK/'javac.exe','-d',tools,prims/'jvmtiGen.java'],'compile-jdk25-jvmti-generator')
for name,xsl in [('jvmti.h','jvmtiH.xsl'),('jvmtiEnv.hpp','jvmtiHpp.xsl')]:
    checked([JDK/'java.exe','-cp',tools,'jvmtiGen','-IN',prims/'jvmti.xml','-XSL',prims/xsl,'-OUT',jvmti/name,'-PARAM','majorversion','25'],'generate-'+name)
jfr=gen/'jfrfiles';jfr.mkdir()
metadata=SOURCE/'src/hotspot/share/jfr/metadata'
checked([JDK/'javac.exe','-d',tools,SOURCE/'make/src/classes/build/tools/jfr/GenerateJfrFiles.java'],'compile-jdk25-jfr-generator')
checked([JDK/'java.exe','-cp',tools,'build.tools.jfr.GenerateJfrFiles','--mode','headers','--xml',metadata/'metadata.xml',
    '--xsd',metadata/'metadata.xsd','--output',jfr],'generate-jdk25-jfr-headers')
flags=[LLVM/'clang++.exe','--target=x86_64-pc-freebsd12-elf','-std=c++17','-O2','-g','-fPIC','-fno-stack-protector','-fno-exceptions','-fno-rtti','-nostdinc++',
    '-isysroot',SDK,'-isystem',SDK/'include','-isystem',SDK/'include/c++/v1','-include',ROOT/'native/hotspot-c1-orbis-v3/bytes_compat.hpp',
    '-include',ROOT/'native/openjdk/include/orbis_declared_compat.h']
flags+=['-include',ROOT/'native/hotspot-c1-orbis-v9/native_fpe_codes.hpp','-I',ROOT/'native/hotspot-c1-orbis-v4']
osOverlay=prepare(out)
defines=['__ORBIS__','_GNU_SOURCE','_ALLBSD_SOURCE','_BSDONLY_SOURCE','AMD64','_LP64','VM_LITTLE_ENDIAN','BSD',
    'TARGET_OS_FAMILY_bsd','TARGET_ARCH_x86','TARGET_COMPILER_gcc','TARGET_OS_ARCH_bsd_x86','TARGET_OS_CPU_bsd_x86',
    'INCLUDE_SUFFIX_COMPILER=_gcc','INCLUDE_SUFFIX_OS=_bsd','INCLUDE_SUFFIX_CPU=_x86','PRODUCT','DONT_USE_PRECOMPILED_HEADER','COMPILER1','CLIENT']
for name in ['JVMTI','JVMCI','CDS','JFR','AOT','NMT','G1GC','PARALLELGC','ZGC','SHENANDOAHGC','EPSILONGC','VM_STRUCTS','JNI_CHECK']:
    defines.append('INCLUDE_'+name+'=0')
defines+=['INCLUDE_SERVICES=1','INCLUDE_MANAGEMENT=1','CPU="amd64"','DEBUG_LEVEL="release"','HOTSPOT_VM_DISTRO="AliLauncher OpenJDK25 Orbis Research"',
    'HOTSPOT_BUILD_USER="AliHashemYT"','HOTSPOT_BUILD_TIME="source-pinned"','HOTSPOT_LIB_ARCH="amd64"',
    'VERSION_STRING="25.0.5-orbis-research"','HOTSPOT_VERSION_STRING="25.0.5-orbis-research"','VERSION_VM_INFO="C1 research slice"',
    'JDK_ARCH_ABI_PROP_NAME=""','VERSION_BUILD=0','ELF_ST_TYPE=ELF64_ST_TYPE']
defines+=['VERSION_'+k+'='+numbers[k] for k in ['FEATURE','INTERIM','UPDATE','PATCH']]
flags+=['-D'+x for x in defines]
includes=[gen,gen/'jvmtifiles',ROOT/'native/openjdk',ROOT/'native/openjdk/include']
includes+=[SOURCE/'src/hotspot'/p for p in ['share','share/precompiled','os/bsd','os/posix','os_cpu/bsd_x86','cpu/x86','share/include','os/posix/include']]
includes+=[SOURCE/'src/java.base'/p for p in ['share/native/include','unix/native/include','share/native/libjimage']]
for p in includes:flags+=['-I',p]
units=['share/c1/c1_Compilation.cpp','share/c1/c1_GraphBuilder.cpp','cpu/x86/c1_LIRAssembler_x86.cpp',
    'cpu/x86/templateInterpreterGenerator_x86.cpp','os_cpu/bsd_x86/os_bsd_x86.cpp',
    'share/classfile/classFileParser.cpp','share/gc/serial/serialHeap.cpp','share/runtime/threads.cpp']
extended='--extended' in sys.argv
if extended:
    units+=['os/bsd/os_bsd.cpp','os/posix/os_posix.cpp','os/posix/signals_posix.cpp',
        'share/runtime/continuation.cpp','share/runtime/continuationFreezeThaw.cpp','share/runtime/safepoint.cpp',
        'share/runtime/synchronizer.cpp','share/runtime/objectMonitor.cpp','share/runtime/virtualThread.cpp',
        'share/memory/universe.cpp','share/memory/metaspace.cpp','share/code/codeCache.cpp',
        'share/compiler/compileBroker.cpp','share/interpreter/interpreterRuntime.cpp','share/prims/jni.cpp',
        'share/prims/jvm.cpp','share/classfile/javaClasses.cpp','share/oops/instanceKlass.cpp',
        'cpu/x86/sharedRuntime_x86_64.cpp','cpu/x86/vm_version_x86.cpp','share/runtime/stubRoutines.cpp']
    units=[u for u in units if (SOURCE/'src/hotspot'/u).is_file()]
def compile_unit(rel):
    source=SOURCE/'src/hotspot'/rel;obj=out/(rel.replace('/','-')[:-4]+'.o')
    if rel=='os_cpu/bsd_x86/os_bsd_x86.cpp':source=Path(osOverlay['overlay']['path'])
    r=run([*flags,'-c',source,'-o',obj],out,obj.stem,240);r.update(source=bind(source),member=obj.name)
    if not r['exitCode']:r['object']=bind(obj)
    return r
with ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(compile_unit,units))
report('java25-orbis-extended-v1.json' if extended else 'java25-orbis-slice-v2.json',dict(schema=1,status='actual_JDK25_cross_compile_slice_not_a_runtime',outputDirectory=str(out),osOverlay=osOverlay,
    sourceCommit='2ec605459248a1a1414271800a5af2431cd2dabe',classFileMajor=69,sourceVersion=numbers,
    commands=commands,units=rows,successfulObjects=sum(x['exitCode']==0 for x in rows),
    failedUnits=sum(x['exitCode']!=0 for x in rows),oldJava17ObjectsReused=0,linkedJvm=False,consoleExecuted=False,
    c1Java25MethodExecuted=False,workingRuntimeChanged=False))
