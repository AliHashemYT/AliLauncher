"""Source-built AudioOut BackendBase, injected PC execution and native compilation.

Every attempt creates a private archive-verified upstream copy. Only alc/alc.cpp
receives the two recorded factory-registration edits; original dependencies and
previous milestones remain untouched.
"""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json,os,subprocess,tarfile,shutil
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).parent;PARENT=HERE.parent
def bind(path):
    p=Path(path).resolve()
    with p.open('rb') as f:s=hashlib.file_digest(f,'sha256').hexdigest()
    return {'path':str(p),'bytes':p.stat().st_size,'sha256':s}
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--native',action='store_true');args=parser.parse_args()
    lock=json.loads((PARENT/'sources.lock.json').read_text());assert bind(lock['archive'])['sha256']==lock['sha256']
    out=Path('D:/PS4-Java-Builds/openal-audioout-backend')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    source=out/'upstream-source';source.mkdir();upstream=[]
    with tarfile.open(lock['archive'],'r:gz') as tar:
        for member in tar.getmembers():
            relative=Path(*Path(member.name).parts[1:]);original=(Path(lock['source'])/relative).resolve();target=(source/relative).resolve()
            assert target.is_relative_to(source.resolve()) and original.is_relative_to(Path(lock['source']).resolve()) and not member.issym() and not member.islnk()
            if member.isfile():
                data=tar.extractfile(member).read();row=bind(original);assert row['sha256']==hashlib.sha256(data).hexdigest()
                target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data);upstream.append(row)
    alc=source/'alc/alc.cpp';before=bind(alc);text=alc.read_text()
    edits=[('#include "backends/null.h"','#include "backends/null.h"\n#include "orbis_audioout.h"'),('std::array BackendList{','std::array BackendList{\n    BackendInfo{"orbis", OrbisAudioOutBackendFactory::getFactory},')]
    for old,new in edits:assert text.count(old)==1;text=text.replace(old,new)
    alc.write_text(text);patch=out/'registration-patch.json';patch.write_text(json.dumps({'original':before,'patched':bind(alc),'edits':[{'old':a,'new':b} for a,b in edits]},indent=2)+'\n')
    llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';cmake=ROOT/'.deps/cmake-3.31.8-windows-x86_64/bin/cmake.exe';ninja=ROOT/'.deps/ninja/ninja.exe';sdk=ROOT/'.deps/openorbis-0.5.4';pcm=ROOT/'native/audio/v141'
    names=['build.py','CMakeLists.txt','orbis_audioout.cpp','orbis_audioout.h']
    if not args.native:names.append('reference.cpp')
    inputs=[bind(HERE/name) for name in names];inputs += [bind(PARENT/'sources.lock.json'),bind(lock['archive']),bind(pcm/'orbis_pcm.c'),bind(pcm/'orbis_pcm.h'),bind(patch),bind(cmake),bind(ninja),bind(llvm/'clang.exe'),bind(llvm/'clang++.exe')]
    inputs += [bind(sdk/'include'/name) for name in ['orbis/AudioOut.h','orbis/Sysmodule.h','orbis/_types/audio_out.h','orbis/_types/user.h','orbis/_types/errors.h']]
    commands=[];env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
    report={'schema':1,'status':'openal_audioout_backend_pending','version':lock['version'],'revision':lock['revision'],'nativeBuild':args.native,'inputs':inputs,'upstreamSourceFiles':upstream,'originalUpstreamUntouched':True,'sourcePatch':bind(patch),'commands':commands,'outputDirectory':str(out),'nativeAudioOutBackendImplemented':True,'consoleTested':False,'nativeBackendExecuted':False,'javaOpenALVerified':False,'audibleToneConfirmed':False,'nativePlay':False,'scope':'Genuine registered OpenAL Soft BackendBase using the immutable 1.41 typed PCM adapter; target execution and audibility require console evidence.'}
    def run(command,name,timeout=600):
        command=list(map(str,command));p=subprocess.run(command,env=env,capture_output=True,text=True,errors='replace',timeout=timeout);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':command,'exitCode':p.returncode,'log':bind(log)})
        if p.returncode:raise ValueError(name+' failed: '+str(log))
        return p.stdout
    try:
        config=[cmake,'-S',HERE,'-B',out/'build','-G','Ninja','-DCMAKE_BUILD_TYPE=Release','-DCMAKE_MAKE_PROGRAM='+str(ninja),'-DOPENAL_SOURCE='+str(source),'-DPCM_SOURCE='+str(pcm),'-DORBIS_SDK='+str(sdk)]
        if args.native:
            native=json.loads((ROOT/'artifacts/openal-orbis-mixer-build.json').read_text());assert native['status']=='compiled_native_openal_mixer_archive'
            old=next(x for x in native['inputs'] if Path(x['path']).name=='orbis.cmake');assert bind(old['path'])==old
            toolchain=out/'orbis.cmake';shutil.copyfile(old['path'],toolchain);inputs.extend([bind(ROOT/'artifacts/openal-orbis-mixer-build.json'),bind(toolchain)])
            config.append('-DCMAKE_TOOLCHAIN_FILE='+str(toolchain));target='OpenAL';name='openal-audioout-orbis-build.json'
        else:
            config += ['-DPS4JAVA_REFERENCE=ON','-DCMAKE_C_COMPILER='+str(llvm/'clang.exe'),'-DCMAKE_CXX_COMPILER='+str(llvm/'clang++.exe')];target='ps4java-openal-audioout-reference';name='openal-audioout-reference.json'
        run(config,'configure',180);run([cmake,'--build',out/'build','--target',target,'-j','4'],'compile',900)
        archive=out/'build/upstream'/('libopenal.a' if args.native else 'libOpenAL32.a');report['archive']=bind(archive)
        if args.native:report.update(status='compiled_native_openal_audioout_backend',configurationFeatureChecksCompileOnly=True)
        else:
            exe=out/'build/ps4java-openal-audioout-reference.exe';report['executable']=bind(exe);cases=[]
            for case in ['normal','open-failure','write-failure','drain-failure','close-retry','close-quarantine']:
                result=json.loads(run([exe,case],'reference-'+case,30).strip());assert result['status']=='passed_source_built_orbis_backend_reference' and result['case']==case and result['consoleTested'] is False and result['audioOutSubmitted'] is False;cases.append(result)
            report.update(status='passed_source_built_openal_audioout_reference',cases=cases,checks=sum(x['checks'] for x in cases),sourceBuiltBackendExecutedOnPC=True,typedFirmwareResponsesSupplied=True)
        for row in inputs+upstream:assert bind(row['path'])==row
    except Exception as error:report.update(status='openal_audioout_backend_blocked',error=str(error));name='openal-audioout-orbis-build.json' if args.native else 'openal-audioout-reference.json'
    path=ROOT/'artifacts'/name;path.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(path.read_bytes());print(json.dumps({'status':report['status'],'report':str(path),**({'error':report['error']} if 'error' in report else {})}))
    return int(report['status']=='openal_audioout_backend_blocked')
if __name__=='__main__':raise SystemExit(main())
