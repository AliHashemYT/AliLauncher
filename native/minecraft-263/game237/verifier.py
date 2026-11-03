"""AliLauncher by AliHashemYT. Genuine pinned OpenJDK25 inference verifier.

Compile upstream check_code.c unchanged; extend only a private registry copy.
The Java17 runtime and the preserved Java25 VM archive are never modified.
"""
import json,sys,tarfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def registry_text(original):
    text=original.read_text(encoding='utf8')
    anchor='#include "orbis_builtin_java.h"';assert text.count(anchor)==1
    text=text.replace(anchor,anchor+'\n#include "verifier_bridge.h"',1)
    anchor='    if (!strcmp(name, "JNU_NewStringPlatform")) {';assert text.count(anchor)==1
    return text.replace(anchor,'    if (!strcmp(name, "VerifyClassForMajorVersion")) {\n        *address=reinterpret_cast<void*>(&ali237_verify);\n        return 0;\n    }\n'+anchor,1)

def pinned_sources():
    lock=json.loads((HERE/'source.lock.json').read_text(encoding='utf8'));pin=next(x for x in lock['sources'] if x['name']=='openjdk25-freebsd')
    archive=ROOT/pin['archive'];assert bind(archive)['sha256']==pin['sha256']
    paths=[SOURCE/'src/java.base/share/native/libverify'/n for n in ['check_code.c','opcodes.in_out']]
    with tarfile.open(archive,'r:gz') as f:
        members={m.name.split('/',1)[1]:m for m in f.getmembers() if m.isfile() and '/' in m.name}
        for p in paths:assert p.read_bytes()==f.extractfile(members[p.relative_to(SOURCE).as_posix()]).read(),p
    return paths,pin

def prepare(out,game):
    sources,pin=pinned_sources();commands=[];objects=[]
    support=json.loads((ROOT/'artifacts/java25-bootstrap-support-v4.json').read_text(encoding='utf8'))
    flags=list(next(r['command'] for r in support['units'] if Path(r['source']['path']).name=='Adler32.c'));flags=flags[:flags.index('-c')]
    flags=[f for f in flags if not str(f).startswith('-DLIBRARY_NAME=')]
    flags+=['-DLIBRARY_NAME=verify','-I',HERE/'game237','-I',SOURCE/'src/java.base/share/native/libverify']
    def command(c,label):
        r=run(c,out,label,240);commands.append(r);assert not r['exitCode'],r['log']['path'];return r
    verify=out/'check_code.o';command([*flags,'-c',sources[0],'-o',verify],'compile-genuine-OpenJDK25-verifier');objects.append(bind(verify))
    registryOriginal=Path(next(r['path'] for r in game['objects'] if Path(r['path']).name=='orbis_zero_builtin_java.o')).with_suffix('.cpp')
    # The original game object has its source beside it, with the matching name.
    originalSource=next(Path(r['path']) for r in game['sources'] if Path(r['path']).name=='orbis_zero_builtin_java.cpp')
    assert registryOriginal==originalSource
    generated=out/'orbis_zero_builtin_java.cpp';generated.write_text(registry_text(originalSource),encoding='utf8')
    oldObject=next(r for r in game['objects'] if Path(r['path']).name=='orbis_zero_builtin_java.o')
    flags=list(next(r['command'] for r in game['commands'] if '-c' in r['command'] and r['command'][r['command'].index('-o')+1]==oldObject['path']));flags=flags[:flags.index('-c')]
    flags[1:1]=['-I',str(HERE/'game237')]
    for name,source in [('orbis_zero_builtin_java',generated),('verifier_bridge',HERE/'game237/verifier_bridge.cpp')]:
        obj=out/(name+'.o');command([*flags,'-c',source,'-o',obj],'compile-'+name);objects.append(bind(obj))
    oldArchive=next(s for s in game['linkCommand'] if Path(s).name=='libjava25-game-bootstrap.a')
    import shutil
    archive=out/'libjava25-game237-bootstrap.a';shutil.copyfile(oldArchive,archive)
    command([LLVM/'llvm-ar.exe','r',archive,*[r['path'] for r in objects]],'link-private-registry-and-real-verifier')
    result=dict(schema=1,status='genuine_upstream_verifier_compiled_not_PS4_verified',archive=bind(archive),baselineArchive=bind(oldArchive),objects=objects,commands=commands,sources=[*[bind(p) for p in sources],bind(generated),bind(HERE/'game237/verifier_bridge.cpp'),bind(HERE/'game237/verifier_bridge.h'),bind(HERE/'game237/verifier.py')],upstreamCommit=pin['commit'],upstreamCModified=False,bytecodeVerificationDisabled=False)
    report('minecraft263-verifier-v237.json',result);return result
