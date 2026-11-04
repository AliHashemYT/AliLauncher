"""AliLauncher by AliHashemYT. Actual existing anchor, unavailable cwd regression."""
import json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
COMPAT=Path('D:/PS4-Java-Builds/gpu-sources/orbis-compat-91732677835cbe35f6da1f35464a2fb0352996db')
def main():
    out=output('minecraft263-host248');commands=[];source=COMPAT/'src/orbis_paths.cpp';header=COMPAT/'include/orbis_paths.h'
    body=source.read_text(encoding='utf8');end=body.index('// ---------------------------------------------------------------- the open interposer')
    # Compile the actual setter/anchor implementation through its complete
    # namespace, without installing host libc open/unlink/rename interposers.
    derived=out/'upstream_anchor.cpp';derived.write_text('#include "host_platform.hpp"\n'+body[:end],encoding='utf8')
    (out/'orbis').mkdir();(out/'orbis/libkernel.h').write_text('#pragma once\n#include <stdint.h>\nstruct OrbisAppInfo{char TitleId[10];};\nextern "C" int32_t sceKernelGetAppInfo(int,OrbisAppInfo*);\n',encoding='utf8')
    (out/'orbis_log.h').write_text('#pragma once\nextern "C" void orbis_log(const char*,...);\n',encoding='utf8')
    fixture=HERE/'game236/transaction_reference.cpp';body=fixture.read_text(encoding='utf8').split('#ifdef ALI263_REPRODUCE_235',1)[0]
    (out/'host_dirent_fixture.hpp').write_text(body,encoding='utf8')
    exe=out/'anchor248.exe';cmd=[LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',out,'-I',HERE/'game248','-I',COMPAT/'include','-I',ROOT/'native/launcher-v231/core',derived,HERE/'game248/paths_reference.cpp','-o',exe]
    r=run(cmd,out,'compile-genuine-upstream-anchor-and-original-path-repair',120);commands.append(r);assert not r['exitCode'],r['log']['path']
    r=run([exe,out/'fixtures','ordinary'],out,'execute-unavailable-cwd-old-failure-and-checked-virtual-anchor',60);commands.append(r);assert not r['exitCode'],r['log']['path']
    text=Path(r['log']['path']).read_text();assert 'ANCHOR248_REFERENCE_PASSED' in text
    report('minecraft263-host-checks-v248.json',dict(schema=1,status='actual_upstream_anchor_and_unavailable_cwd_reference_passed_PC_only',directory=str(out),commands=commands,checks=int(re.search(r'checks=(\d+)',text)[1]),upstreamSource=bind(source),upstreamHeader=bind(header),upstreamLicense=bind(COMPAT/'LICENSE'),derivedAnchorSource=bind(derived),productionHelper=bind(HERE/'game248/startup_paths.hpp'),legacyHelper=bind(HERE/'game247/startup_paths.hpp'),typedDirentFixtureSource=bind(fixture),actualUpstreamSetterAndAnchorExecuted=True,old247ChdirFailureReproduced=True,old247GetcwdFailureReproduced=True,newHelperCallsOsChdirOrGetcwd=False,osCwdFabricated=False,actualRelativeLogAnchorAndHostFileIo=True,saveCanaryPreserved=True,lateAnchorSetterRejected=True,symlinksAndUnknownTypesRejected=True,controlledPlatformAndDirectoryEntryBoundaries=True,physicalPs4Tested=False,networkOrGameStartupTested=False))
if __name__=='__main__':main()
