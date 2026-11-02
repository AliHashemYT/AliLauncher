"""AliLauncher by AliHashemYT: real upstream shader/font Orbis archives."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--resume',type=Path);args=parser.parse_args()
    out=args.resume.resolve() if args.resume else output('minecraft263-graphics');commands=[];results=[]
    if args.resume:assert out.is_relative_to(Path('G:/OrbisCraft-Builds/minecraft263-graphics').resolve()) and out.is_dir()
    lock=json.loads((HERE/'game/graphics-sources.lock.json').read_text(encoding='utf8'))
    sources={r['name']:Path(r['directory']) for r in lock['sources']}
    for r in lock['sources']:assert bind(r['archive']['path'])==r['archive']
    cmake=ROOT/'.deps/cmake-3.31.8-windows-x86_64/bin/cmake.exe';ninja=ROOT/'.deps/ninja/ninja.exe'
    toolchain=out/'orbis.cmake'
    text='set(CMAKE_SYSTEM_NAME FreeBSD)\nset(CMAKE_SYSTEM_PROCESSOR x86_64)\nset(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)\n'
    for key,value in [('CMAKE_C_COMPILER',LLVM/'clang.exe'),('CMAKE_CXX_COMPILER',LLVM/'clang++.exe'),('CMAKE_AR',LLVM/'llvm-ar.exe'),('CMAKE_RANLIB',LLVM/'llvm-ranlib.exe'),('CMAKE_SYSROOT',SDK),('CMAKE_MAKE_PROGRAM',ninja)]:text+='set('+key+' "'+value.as_posix()+'" CACHE FILEPATH "")\n'
    flags='--target=x86_64-pc-freebsd12-elf -fPIC -fno-stack-protector -D__ORBIS__=1 -D_GNU_SOURCE=1 -isystem "'+(SDK/'include').as_posix()+'"'
    text+='set(CMAKE_C_FLAGS_INIT [=['+flags+']=])\n'
    text+='set(CMAKE_CXX_FLAGS_INIT [=['+flags+' -nostdinc++ -isystem "'+(SDK/'include/c++/v1').as_posix()+'" -Wno-error]=])\n'
    toolchain.write_text(text,encoding='utf8')
    def checked(c,label,timeout=300):
        r=run(c,out,label,timeout);commands.append(r)
        if r['exitCode']:raise RuntimeError(r['log']['path'])
        return r
    configs=[
        ('freetype',['-DFT_DISABLE_ZLIB=ON','-DFT_DISABLE_BZIP2=ON','-DFT_DISABLE_PNG=ON','-DFT_DISABLE_HARFBUZZ=ON','-DFT_DISABLE_BROTLI=ON'],['freetype']),
        ('spirv-cross',['-DSPIRV_CROSS_STATIC=ON','-DSPIRV_CROSS_SHARED=OFF','-DSPIRV_CROSS_CLI=OFF','-DSPIRV_CROSS_ENABLE_TESTS=OFF','-DSPIRV_CROSS_ENABLE_C_API=ON'],['spirv-cross-c']),
        # Generate consistent export sets for SPIRV-Tools/glslang. We never run
        # the install target; disabling their install rules breaks upstream's
        # generator-expression handling of GLSLANG_ENABLE_INSTALL here.
        ('shaderc',['-DSHADERC_SKIP_INSTALL=OFF','-DSHADERC_SKIP_TESTS=ON','-DSHADERC_SKIP_EXAMPLES=ON','-DSHADERC_SKIP_EXECUTABLES=ON','-DSHADERC_SKIP_COPYRIGHT_CHECK=ON','-DSHADERC_ENABLE_WERROR_COMPILE=OFF','-DSPIRV_SKIP_TESTS=ON','-DSPIRV_SKIP_EXECUTABLES=ON','-DGLSLANG_TESTS=OFF','-DENABLE_GLSLANG_BINARIES=OFF',*['-DSHADERC_'+key+'_DIR='+str(sources[name]) for key,name in [('GLSLANG','glslang'),('SPIRV_TOOLS','spirv-tools'),('SPIRV_HEADERS','spirv-headers')]]],['shaderc_combined'])]
    for name,flags,targets in configs:
        build=out/name
        checked([cmake,'-S',sources[name],'-B',build,'-G','Ninja','-DCMAKE_TOOLCHAIN_FILE='+str(toolchain),'-DCMAKE_BUILD_TYPE=Release','-DBUILD_SHARED_LIBS=OFF','-DCMAKE_POSITION_INDEPENDENT_CODE=ON',*flags],'configure-'+name)
        checked([cmake,'--build',build,'--parallel','4','--target',*targets],'build-'+name,1800)
        archives=[bind(p) for p in sorted(build.rglob('*.a'))];assert archives
        results.append(dict(name=name,archives=archives,source=sources[name].as_posix()))
        report('minecraft263-graphics-progress-v1.json',dict(schema=1,outputDirectory=str(out),components=results,commands=commands,consoleExecuted=False))
    report('minecraft263-graphics-build-v1.json',dict(schema=1,status='upstream_Orbis_archives_built_not_console_executed',outputDirectory=str(out),sourceLock=bind(HERE/'game/graphics-sources.lock.json'),toolchain=bind(toolchain),components=results,commands=commands,consoleExecuted=False,minecraftExecuted=False))
if __name__=='__main__':main()
