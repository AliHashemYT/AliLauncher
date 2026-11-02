"""Build the pinned real OpenAL Soft mixer and a bounded PC loopback reference."""
from datetime import datetime, timezone
import hashlib, json, os, subprocess, tarfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).parent
def binding(path):
    p=Path(path).resolve()
    with p.open('rb') as stream: digest=hashlib.file_digest(stream,'sha256').hexdigest()
    return {'path':str(p),'bytes':p.stat().st_size,'sha256':digest}
def main():
    lock=json.loads((HERE/'sources.lock.json').read_text())
    archive=binding(lock['archive'])
    if archive['sha256']!=lock['sha256']: raise ValueError('OpenAL archive hash changed')
    source=Path(lock['source']); out=Path('D:/PS4-Java-Builds/openal-loopback')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True); logs=[]
    source_files=[]
    with tarfile.open(lock['archive'],'r:gz') as tar:
        for member in tar.getmembers():
            relative=Path(*Path(member.name).parts[1:])
            target=(source/relative).resolve()
            if not target.is_relative_to(source.resolve()) or member.issym() or member.islnk():
                raise ValueError('Unsafe archive entry')
            if member.isfile():
                expected=hashlib.sha256(tar.extractfile(member).read()).hexdigest()
                row=binding(target)
                if row['sha256']!=expected:raise ValueError('Extracted upstream source changed: '+str(target))
                source_files.append(row)
    llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
    cmake=ROOT/'.deps/cmake-3.31.8-windows-x86_64/bin/cmake.exe'; ninja=ROOT/'.deps/ninja/ninja.exe'
    inputs=[binding(HERE/name) for name in ['build.py','CMakeLists.txt','test.c','sources.lock.json']]
    inputs += [archive, binding(cmake), binding(ninja),binding(llvm/'clang.exe'),binding(llvm/'clang++.exe')]
    licenses=[binding(source/name) for name in ['COPYING','LICENSE-pffft']]
    env=dict(os.environ); env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
    def run(args,name,limit):
        result=subprocess.run(list(map(str,args)),env=env,capture_output=True,text=True,errors='replace',timeout=limit)
        p=out/(name+'.log');p.write_text(result.stdout+result.stderr)
        logs.append({'command':list(map(str,args)),'exitCode':result.returncode,'log':binding(p)})
        if result.returncode: raise ValueError(name+' failed: '+str(p))
        return result.stdout
    report={'schema':1,'status':'openal_loopback_build_pending','source':lock,'inputs':inputs,'licenses':licenses,
      'upstreamSourceFiles':source_files,'upstreamSourceByteMatchesArchive':True,
      'commands':logs,'consoleTested':False,'audioOutSubmitted':False,'javaOpenALVerified':False,'nativePlay':False,
      'scope':'Actual source-built OpenAL Soft PC loopback mixer, no PS4 library or Java/AudioOut integration'}
    try:
        run([cmake,'-S',HERE,'-B',out/'build','-G','Ninja','-DCMAKE_BUILD_TYPE=Release','-DCMAKE_MAKE_PROGRAM='+str(ninja),
          '-DCMAKE_C_COMPILER='+str(llvm/'clang.exe'),'-DCMAKE_CXX_COMPILER='+str(llvm/'clang++.exe'),'-DOPENAL_SOURCE='+str(source)],'configure',180)
        run([cmake,'--build',out/'build','--target','ps4java-openal-loopback','-j','4'],'compile',600)
        exe=out/'build/ps4java-openal-loopback.exe'
        result=json.loads(run([exe],'actual-library-reference',30).strip())
        if result.get('status')!='passed_real_openal_loopback':raise ValueError('Unexpected reference result')
        report.update(status='passed_source_built_openal_loopback',reference=result,executable=binding(exe),
          staticLibrary=binding(out/'build/upstream/libOpenAL32.a'))
        for row in inputs+source_files:
            if binding(row['path'])!=row:raise ValueError('Input changed during library build')
    except Exception as error: report.update(status='openal_loopback_build_blocked',error=str(error))
    path=ROOT/'artifacts/openal-loopback-reference.json'; path.write_text(json.dumps(report,indent=2)+'\n')
    (out/'report.json').write_bytes(path.read_bytes())
    print(json.dumps({'status':report['status'],'report':str(path),**({'error':report['error']} if 'error' in report else {})}))
    return 0 if report['status']=='passed_source_built_openal_loopback' else 1
if __name__=='__main__':raise SystemExit(main())
