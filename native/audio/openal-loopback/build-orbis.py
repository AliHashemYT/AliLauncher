"""Compile the pinned mixer for Orbis; archive compilation is not runtime proof."""
from datetime import datetime,timezone
import hashlib,json,os,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
def bind(p):
    p=Path(p).resolve()
    with p.open('rb') as f:s=hashlib.file_digest(f,'sha256').hexdigest()
    return {'path':str(p),'bytes':p.stat().st_size,'sha256':s}
def main():
    lock=json.loads((HERE/'sources.lock.json').read_text());assert bind(lock['archive'])['sha256']==lock['sha256']
    pc=json.loads((ROOT/'artifacts/openal-loopback-reference.json').read_text());assert pc['status']=='passed_source_built_openal_loopback'
    for row in pc['upstreamSourceFiles']:assert bind(row['path'])==row
    sdk=ROOT/'.deps/openorbis-0.5.4';llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';cmake=ROOT/'.deps/cmake-3.31.8-windows-x86_64/bin/cmake.exe';ninja=ROOT/'.deps/ninja/ninja.exe'
    fetch=json.loads((ROOT/'artifacts/gpu-source-fetch.json').read_text());compat=Path(next(x['directory'] for x in fetch['sources'] if x['name']=='orbis-compat'))
    out=Path('D:/PS4-Java-Builds/openal-orbis-mixer')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    toolchain=out/'orbis.cmake'
    toolchain.write_text('\n'.join([
      'set(CMAKE_SYSTEM_NAME FreeBSD)','set(CMAKE_SYSTEM_PROCESSOR x86_64)',
      'set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)',
      'set(CMAKE_C_COMPILER "'+(llvm/'clang.exe').as_posix()+'")','set(CMAKE_CXX_COMPILER "'+(llvm/'clang++.exe').as_posix()+'")',
      'set(CMAKE_C_COMPILER_TARGET x86_64-pc-freebsd12-elf)','set(CMAKE_CXX_COMPILER_TARGET x86_64-pc-freebsd12-elf)',
      'set(CMAKE_AR "'+(llvm/'llvm-ar.exe').as_posix()+'")','set(CMAKE_RANLIB "'+(llvm/'llvm-ranlib.exe').as_posix()+'")',
      'set(CMAKE_SYSROOT "'+sdk.as_posix()+'")',
      'set(CMAKE_C_FLAGS_INIT "-fPIC -fno-stack-protector -D__ORBIS__=1 -D__PS4__=1 -D__STDC_NO_THREADS__=1 -D_BSD_SOURCE=1 -D_GNU_SOURCE=1 -isystem \\\"'+(compat/'include').as_posix()+'\\\" -isystem \\\"'+(sdk/'include').as_posix()+'\\\"")',
      'set(CMAKE_CXX_FLAGS_INIT "-fPIC -fno-stack-protector -D__ORBIS__=1 -D__PS4__=1 -D__STDC_NO_THREADS__=1 -D_BSD_SOURCE=1 -D_GNU_SOURCE=1 -isystem \\\"'+(sdk/'include/c++/v1').as_posix()+'\\\" -isystem \\\"'+(compat/'include').as_posix()+'\\\" -isystem \\\"'+(sdk/'include').as_posix()+'\\\" -include orbis_prefix.h")',
      'set(CMAKE_FIND_ROOT_PATH "'+sdk.as_posix()+'")','set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)',
      'set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)','set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)','set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)'])+'\n')
    inputs=[bind(__file__),bind(toolchain),bind(HERE/'CMakeLists.txt'),bind(HERE/'sources.lock.json'),bind(ROOT/'artifacts/openal-loopback-reference.json'),bind(lock['archive']),bind(cmake),bind(ninja),bind(llvm/'clang.exe'),bind(llvm/'clang++.exe')]
    commands=[];report={'schema':1,'status':'native_openal_mixer_build_pending','version':lock['version'],'revision':lock['revision'],'inputs':inputs,'commands':commands,'outputDirectory':str(out),
      'configurationFeatureChecksCompileOnly':True,'threadLocalStorageBackend':'upstream pthread branch; SDK C11 tss_get is unavailable','consoleTested':False,'nativeMixerExecuted':False,'nativeAudioOutBackendImplemented':False,'javaOpenALVerified':False,'nativePlay':False,
      'scope':'Unmodified OpenAL Soft loopback/null mixer archive compilation for Orbis only. CMake checks compile without target execution; strict app linking, platform ABI, audio backend and Java execution remain pending.'}
    env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
    def run(argv,name,timeout):
        p=subprocess.run(list(map(str,argv)),env=env,capture_output=True,text=True,errors='replace',timeout=timeout);log=out/(name+'.log');log.write_text(p.stdout+p.stderr)
        commands.append({'command':list(map(str,argv)),'exitCode':p.returncode,'log':bind(log)})
        if p.returncode:raise ValueError(name+' failed: '+str(log))
    try:
        run([cmake,'-S',HERE,'-B',out/'build','-G','Ninja','-DCMAKE_MAKE_PROGRAM='+str(ninja),'-DCMAKE_TOOLCHAIN_FILE='+str(toolchain),'-DCMAKE_BUILD_TYPE=Release','-DOPENAL_SOURCE='+lock['source']],'configure',180)
        run([cmake,'--build',out/'build','--target','OpenAL','-j','4'],'compile',600)
        archive=out/'build/upstream/libOpenAL.a';report.update(status='compiled_native_openal_mixer_archive',archive=bind(archive))
    except Exception as error:report.update(status='native_openal_mixer_build_blocked',error=str(error))
    p=ROOT/'artifacts/openal-orbis-mixer-build.json';p.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(p.read_bytes());print(json.dumps({'status':report['status'],'report':str(p),**({'error':report['error']} if 'error' in report else {})}))
    return 0 if report['status']=='compiled_native_openal_mixer_archive' else 1
if __name__=='__main__':raise SystemExit(main())
