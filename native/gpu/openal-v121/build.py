"""Derive a private OpenAL archive from the actual GPU1.20 native archive.

Only three members change. This never writes the old source/build or global SDK.
OpenAL source copies preserve their LGPL headers; every replacement is recorded.
"""
from datetime import datetime, timezone
import argparse, hashlib, json, os, re, shlex, shutil, subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).parent
OLD=Path('D:/PS4-Java-Builds/openal-audioout-backend/run-20261013T215510115633Z')
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
NINJA=ROOT/'.deps/ninja/ninja.exe'
OPS=['openal-sem-'+n+s for n in ('init','destroy','post','wait','trywait') for s in ('','-errno')]
LIFECYCLE=['openal-deinit','openal-deinit-array','openal-deinit-waitmix',
 'openal-deinit-events','openal-deinit-backend','openal-event-thread',
 'openal-event-wait','openal-event-kill','openal-event-stop',
 'openal-event-kill-enqueue','openal-event-stop-post','openal-event-join']

def binding(path):
    path=Path(path).resolve()
    return dict(path=str(path),bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())

def archive_entries(path):
    """Keep duplicate names and original order; occurrence is part of identity."""
    raw=Path(path).read_bytes();assert raw[:8]==b'!<arch>\n'
    entries=[];offset=8;names=b'';occurrences={}
    while offset<len(raw):
        header=raw[offset:offset+60];assert len(header)==60 and header[58:60]==b'`\n'
        size=int(header[48:58]);body=raw[offset+60:offset+60+size];assert len(body)==size
        offset+=60+size+(size&1);label=header[:16].decode('ascii').strip()
        if label=='//':names=body;name=label
        elif label in ('/','/SYM64/'):name=label
        elif label.startswith('/'):
            start=int(label[1:]);name=names[start:names.index(b'/\n',start)].decode()
        else:name=label.rstrip('/')
        occurrences[name]=occurrences.get(name,0)+1
        entries.append(dict(name=name,identity=name+'#'+str(occurrences[name]),header=header,body=body))
    assert offset==len(raw)
    return entries

def member_hashes(path):
    return {e['identity']:hashlib.sha256(e['body']).hexdigest() for e in archive_entries(path) if e['name'] not in ('/','//','/SYM64/')}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--replace-candidate-report',action='store_true');options=parser.parse_args()
    out=Path('D:/PS4-Java-Builds/gpu-openal-semaphore-1.21')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True,exist_ok=False)
    inputs={}; commands=[]; patches=[]
    def bind(path, expected=None):
        row=binding(path)
        if expected is not None: assert row['sha256']==expected, str(path)
        if row['path'] in inputs: assert row==inputs[row['path']]
        inputs[row['path']]=row
        return row
    def run(command,name,cwd=None):
        command=list(map(str,command)); bind(command[0])
        result=subprocess.run(command,cwd=cwd,env=env,capture_output=True,text=True,errors='replace',timeout=180)
        log=out/(name+'.log');log.write_text(result.stdout+result.stderr,encoding='utf-8')
        commands.append(dict(command=command,cwd=str(cwd) if cwd else None,exitCode=result.returncode,log=bind(log)))
        assert result.returncode==0, str(log)
        return result.stdout
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    baseline_path=ROOT/'artifacts/gpu-java-window-build-1.20.json';bind(baseline_path)
    baseline=json.loads(baseline_path.read_text())
    archive=Path(baseline['audioOutArchive']['path']);bind(archive,baseline['audioOutArchive']['sha256'])
    assert archive==OLD/'build/upstream/libopenal.a'
    for path in (OLD/'build/build.ninja',OLD/'build/CMakeFiles/rules.ninja',OLD/'build/upstream/config.h',OLD/'orbis.cmake',OLD/'report.json'):
        bind(path)
    for name in ('build.py','openal_trace.h','openal_sem.h'):bind(HERE/name)
    for name in ('orbis_semaphore.h','orbis_semaphore.cpp'):bind(ROOT/'native/openjdk'/name)
    evidence={}
    for name in ('openjdk-zero-semaphore-reference.json','openjdk-zero-semaphore-preflight-reference.json','console-launch-1.25-crash.json'):
        path=ROOT/'artifacts'/name;evidence[name]=bind(path)
    pc=json.loads((ROOT/'artifacts/openjdk-zero-semaphore-reference.json').read_text());assert pc['caseGroups']==14
    console=json.loads((ROOT/'artifacts/console-launch-1.25-crash.json').read_text())
    preflight=console['semaphorePreflightEvidence'];assert preflight['completedCases']==8 and preflight['consoleTested']
    for name in ('source','header'):
        bind(preflight['productionAdapter'][name],preflight['productionAdapter'][name+'Sha256'])
    bind(console['preservationIndex'],console['preservationIndexSha256'])
    bind(console['buildEvidence'],console['buildEvidenceSha256'])
    for row in console['files']:
        if row['name'] in ('diagnostic.log','capabilities.json'):
            bind(Path(console['sourceDirectory'])/row['name'],row['sha256'])
    before=member_hashes(archive)
    ninja_text=run([NINJA,'-C',OLD/'build','-t','commands'],'old-native-ninja-commands')
    saved_ninja=out/'old-native-ninja-commands.txt';saved_ninja.write_text(ninja_text);bind(saved_ninja)
    def patch(relative,replacements):
        old=OLD/'upstream-source'/relative;bind(old)
        text=old.read_text();original=text
        for find,replace,count in replacements:
            assert text.count(find)==count,(relative,find,text.count(find),count)
            text=text.replace(find,replace)
            patches.append(dict(file=relative,old=find,new=replace,occurrences=count))
        target=out/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(text)
        patchfile=out/(relative.replace('/','-')+'.patch.json')
        patchfile.write_text(json.dumps(dict(original=bind(old),patched=bind(target),edits=[p for p in patches if p['file']==relative]),indent=2)+'\n');bind(patchfile)
        return target
    sem=patch('common/alsem.cpp',[( '#include "alsem.h"','#include "alsem.h"\n#include "openal_sem.h"',1)]+[
        (n+'(', 'ps4java_openal_'+n+'(',1) for n in ('sem_init','sem_destroy','sem_post','sem_wait','sem_trywait')])
    context=patch('alc/context.cpp',[
      ('#include "config.h"','#include "config.h"\n#include "openal_trace.h"',1),
      ('void ALCcontext::deinit()\n{','void ALCcontext::deinit()\n{\n    ps4java_openal_mark("openal-deinit", 0);',1),
      ('    bool stopPlayback{};','    ps4java_openal_mark("openal-deinit-array", 0);\n    bool stopPlayback{};',1),
      ('        std::ignore = mDevice->waitForMix();\n\n        stopPlayback', '        ps4java_openal_mark("openal-deinit-waitmix", 0);\n        std::ignore = mDevice->waitForMix();\n        ps4java_openal_mark("openal-deinit-waitmix", 1);\n\n        stopPlayback',1),
      ('    StopEventThrd(this);','    ps4java_openal_mark("openal-deinit-array", 1, stopPlayback ? 1 : 0);\n    ps4java_openal_mark("openal-deinit-events", 0);\n    StopEventThrd(this);\n    ps4java_openal_mark("openal-deinit-events", 1);',1),
      ('        mALDevice->Backend->stop();','        ps4java_openal_mark("openal-deinit-backend", 0);\n        mALDevice->Backend->stop();\n        ps4java_openal_mark("openal-deinit-backend", 1);',1),
      ('        mALDevice->mDeviceState = DeviceState::Configured;\n    }\n}', '        mALDevice->mDeviceState = DeviceState::Configured;\n    }\n    ps4java_openal_mark("openal-deinit", 1);\n}',1)])
    event=patch('al/event.cpp',[
      ('#include "config.h"','#include "config.h"\n#include "openal_trace.h"',1),
      ('int EventThread(ALCcontext *context)\n{','int EventThread(ALCcontext *context)\n{\n    ps4java_openal_mark("openal-event-thread", 0);',1),
      ('            context->mEventSem.wait();','            ps4java_openal_mark("openal-event-wait", 0);\n            context->mEventSem.wait();\n            ps4java_openal_mark("openal-event-wait", 1);',1),
      ('            if(quitnow) UNLIKELY break;','            if(quitnow) UNLIKELY {\n                ps4java_openal_mark("openal-event-kill", 1);\n                break;\n            }',1),
      ('    return 0;\n}', '    ps4java_openal_mark("openal-event-thread", 1);\n    return 0;\n}',1),
      ('void StopEventThrd(ALCcontext *ctx)\n{','void StopEventThrd(ALCcontext *ctx)\n{\n    ps4java_openal_mark("openal-event-stop", 0);\n    ps4java_openal_mark("openal-event-kill-enqueue", 0);',1),
      ('    ctx->mEventSem.post();\n    if(ctx->mEventThread.joinable())\n        ctx->mEventThread.join();','    ps4java_openal_mark("openal-event-kill-enqueue", 1);\n    ps4java_openal_mark("openal-event-stop-post", 0);\n    ctx->mEventSem.post();\n    ps4java_openal_mark("openal-event-stop-post", 1);\n    if(ctx->mEventThread.joinable())\n    {\n        ps4java_openal_mark("openal-event-join", 0);\n        ctx->mEventThread.join();\n        ps4java_openal_mark("openal-event-join", 1);\n    }\n    ps4java_openal_mark("openal-event-stop", 1);',1)])
    replacements=[]
    for relative,source in [('common/alsem.cpp',sem),('alc/context.cpp',context),('al/event.cpp',event)]:
        lines=[line for line in ninja_text.splitlines() if line.endswith('/'+relative)]
        assert len(lines)==1,(relative,len(lines))
        original_command=shlex.split(lines[0]);command=list(original_command)
        obj=out/(Path(relative).name+'.o')
        command[command.index('-c')+1]=str(source);command[command.index('-o')+1]=str(obj)
        for option in ('-MF','-MT'):command[command.index(option)+1]=str(obj)+('.d' if option=='-MF' else '')
        command[1:1]=['-I',str(HERE),'-I',str(ROOT/'native/openjdk'),'-I',str((OLD/'upstream-source'/relative).parent)]
        run(command,'compile-'+Path(relative).stem,OLD/'build');bind(obj)
        dep=Path(str(obj)+'.d');bind(dep)
        dependency_text=dep.read_text().replace('\\\n',' ')
        dependency_text=dependency_text.split(': ',1)[1]
        for name in shlex.split(dependency_text):bind(name)
        old_obj=OLD/'build'/original_command[original_command.index('-o')+1]
        old_hash=bind(old_obj)['sha256']
        matches=[key for key,value in before.items() if key.startswith(obj.name+'#') and value==old_hash]
        assert len(matches)==1,(relative,matches)
        replacements.append(dict(member=obj.name,memberIdentity=matches[0],source=bind(source),object=bind(obj),originalObject=bind(old_obj),originalNinjaCommand=original_command))
    private=out/'libopenal-v121.a'
    replacement_bytes={r['memberIdentity']:Path(r['object']['path']).read_bytes() for r in replacements}
    # Keep every archive payload in order, including duplicate filenames. The
    # original symbol index contains offsets and must be regenerated afterward.
    assembled=bytearray(b'!<arch>\n')
    for entry in archive_entries(archive):
        if entry['name'] in ('/','/SYM64/'):continue
        body=replacement_bytes.get(entry['identity'],entry['body'])
        header=entry['header'][:48]+str(len(body)).encode().ljust(10)+entry['header'][58:]
        assembled.extend(header);assembled.extend(body)
        if len(body)&1:assembled.extend(b'\n')
    private.write_bytes(assembled)
    run([LLVM/'llvm-ar.exe','s',private],'regenerate-private-openal-symbol-index')
    after=member_hashes(private);expected={r['memberIdentity'] for r in replacements}
    assert set(before)==set(after)
    assert list(before)==list(after), 'Original member order must remain exact'
    assert {k for k in before if before[k]!=after[k]}==expected
    nm=run([LLVM/'llvm-nm.exe','--undefined-only',out/'alsem.cpp.o'],'scoped-semaphore-symbols')
    undefined={line.split()[-1] for line in nm.splitlines() if line.split()}
    assert {'ps4jvm_orbis_sem_'+n for n in ('init','destroy','post','wait','trywait')}<=undefined
    assert not {'sem_'+n for n in ('init','destroy','post','wait','trywait','timedwait')}&undefined
    disassembly=run([LLVM/'llvm-objdump.exe','-dr',out/'alsem.cpp.o'],'scoped-semaphore-disassembly')
    for name in ('init','destroy','post','wait','trywait'):assert 'ps4jvm_orbis_sem_'+name in disassembly
    trace_manifest=out/'trace-operations.json'
    trace_manifest.write_text(json.dumps(dict(schema=1,callback='ps4java_gpu_trace(const char*,int,int)',operations=OPS+LIFECYCLE,semantics='after=0 before; after=1 after; sem primary code=result and matching -errno code=captured errno. Lifecycle code=0 except deinit-array after code=stopPlayback. openal-event-kill is after-only. Logging restores errno. No new firmware responses fabricated.'),indent=2)+'\n');bind(trace_manifest)
    patch_manifest=out/'patches.json';patch_manifest.write_text(json.dumps(patches,indent=2)+'\n');bind(patch_manifest)
    for name in ('COPYING','LICENSE-pffft'):
        old=OLD/'upstream-source'/name;bind(old);shutil.copyfile(old,out/name);bind(out/name)
    report=dict(schema=1,status='compiled_private_openal_native_semaphore_candidate',appVersion='1.21',
      outputDirectory=str(out),originalArchive=bind(archive),audioOutArchive=bind(private),
      originalGpuBuild=bind(baseline_path),adapterSource=bind(ROOT/'native/openjdk/orbis_semaphore.cpp'),adapterHeader=bind(ROOT/'native/openjdk/orbis_semaphore.h'),
      adapterAlreadyProvidedByVmArchive=True,adapterSymbols=sorted(n for n in undefined if n.startswith('ps4jvm_orbis_sem_')),
      semAbiBytes=32,globalSdkInterposition=False,replacements=replacements,changedMembers=sorted(expected),
      untouchedMemberHashes={k:v for k,v in before.items() if k not in expected},originalMemberHashes=before,privateMemberHashes=after,
      traceManifest=bind(trace_manifest),patchManifest=bind(patch_manifest),historicalEvidence=evidence,
      historicalPcCaseGroups=14,historicalNativeConsoleCases=8,historicalConsoleRunId=console['runId'],historicalNativePreflight=preflight,
      existingAdapterConsoleVerified=True,thisOpenalRoutingConsoleTested=False,nativePlay=False,
      scope='Compile/disassembly verifies private OpenAL routing and three-member replacement. Historical native evidence verifies the existing adapter, not this OpenAL integration.',
      commands=commands,inputs=list(inputs.values()))
    for row in inputs.values():assert binding(row['path'])==row
    target=ROOT/'artifacts/gpu-openal-semaphore-build-1.21.json';assert not target.exists() or options.replace_candidate_report
    target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(report=str(target),archive=str(private),traceManifest=str(trace_manifest))))

if __name__=='__main__':main()
