"""Compile the three genuine static provider bindings and strictly link AudioOut."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess,re,os
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
def bind(p,sha=None):
    p=Path(p).resolve();s=hashlib.sha256(p.read_bytes()).hexdigest()
    if sha is not None and s!=sha:raise ValueError('Changed native input '+str(p))
    return {'path':str(p),'bytes':p.stat().st_size,'sha256':s}
def main():
    out=Path('D:/PS4-Java-Builds/lwjgl-openal-native')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);inputs=[];commands=[]
    def add(p,sha=None):row=bind(p,sha);inputs.append(row);return row
    priorPath=ROOT/'artifacts/openal-audioout-orbis-link.json';prior=json.loads(priorPath.read_text());assert prior['status']=='strict_linked_native_openal_audioout_backend'
    for row in prior['inputs']:add(row['path'],row['sha256'])
    add(priorPath);add(__file__);add(HERE/'provider.c');sdk=ROOT/'.deps/openorbis-0.5.4';llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
    lock=json.loads((ROOT/'native/audio/openal-loopback/sources.lock.json').read_text());source=Path(lock['source']);jni=ROOT/'.deps/openjdk17-bsd/src/java.base';env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
    def run(command,name):
        command=list(map(str,command));add(command[0]);p=subprocess.run(command,env=env,capture_output=True,text=True,errors='replace',timeout=180);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':command,'exitCode':p.returncode,'log':bind(log)})
        if p.returncode:raise ValueError(name+' failed: '+str(log))
        return p.stdout
    obj=out/'openal_provider.o';dep=out/'openal_provider.d'
    run([llvm/'clang.exe','--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-g','-fPIC','-fno-stack-protector','-D__ORBIS__=1','-isysroot',sdk,'-isystem',sdk/'include','-I',source/'include','-I',jni/'share/native/include','-I',jni/'unix/native/include','-MD','-MF',dep,'-c',HERE/'provider.c','-o',obj],'compile-provider');add(obj)
    for token in re.split(r'(?<!\\)\s+',dep.read_text().replace('\\\n',' ').split(': ',1)[1].strip()):
        p=Path(token.replace('\\ ',' '))
        if p.is_file():add(p)
    raw=obj.read_bytes();assert raw[:6]==b'\x7fELF\x02\x01' and int.from_bytes(raw[18:20],'little')==62
    names=run([llvm/'llvm-nm.exe','--defined-only','--extern-only',obj],'bindings');exports=sorted(re.findall(r'\bT\s+(JNI_OnLoad_lwjgl_openal|Java_org_lwjgl_openal_\S+)\s*$',names,re.M));assert len(exports)==3
    linked=out/'openal-lwjgl-link.elf';old=next(x['command'] for x in prior['commands'] if '--no-undefined' in x['command']);command=[str(linked) if x==prior['executable']['path'] else x for x in old];command.insert(1,str(obj));run(command,'strict-link-real-audioout-backend')
    defined=run([llvm/'llvm-nm.exe','--defined-only',linked],'linked-bindings');assert all(name in defined for name in exports)
    dynamic=run([llvm/'llvm-readelf.exe','--dynamic',linked],'dynamic');assert 'libSceAudioOut.so' in dynamic and 'libSceSysmodule.so' in dynamic
    symbols=run([llvm/'llvm-readelf.exe','--dyn-syms',linked],'dynamic-symbols');weak={line.split()[-1] for line in symbols.splitlines() if 'WEAK' in line and 'UND' in line};assert weak<={'sceKernelInternalMemoryGetAvailableSize'}
    for row in inputs:assert bind(row['path'])==row
    report={'schema':1,'status':'compiled_and_strict_linked_orbis_openal_jni_provider','outputDirectory':str(out),'inputs':inputs,'commands':commands,'object':bind(obj),'strictLink':bind(linked),'newBindings':exports,'linkedRealAudioOutBackend':True,'baselineAudioOutLink':bind(priorPath),'consoleTested':False,'jniExecutedOnConsole':False,'javaOpenALVerified':False,'audibleToneConfirmed':False,'nativePlay':False,'scope':'Actual static AL/ALC proc-address provider linked with immutable real OpenAL AudioOut implementation. Embedded JNI registry append, app packaging and console execution remain separate.'}
    p=ROOT/'artifacts/openal-lwjgl-native-build.json';p.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(p.read_bytes());print(json.dumps({'status':report['status'],'report':str(p)}))
if __name__=='__main__':main()
