"""Execute the actual JNI bridge/VM exit hook with the original game on PC.

The PC has no Orbis VideoOut counters: their zero values must remain an explicit
target-video rejection, even when the actual host game reaches its title screen.
"""
from datetime import datetime,timezone
from pathlib import Path
import importlib.util,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
spec=importlib.util.spec_from_file_location('native_launch_binding',ROOT/'native/minecraft-launch-v1/prepare.py');prepare=importlib.util.module_from_spec(spec);spec.loader.exec_module(prepare);binding=prepare.binding

def main():
    target=ROOT/'artifacts/minecraft-interactive-native-reference-v1.json';assert not target.exists()
    hostpath=ROOT/'artifacts/minecraft-interactive-java-reference-v2.json';host=json.loads(hostpath.read_text());out=Path('D:/PS4-Java-Builds/minecraft-interactive-native-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    old=Path(host['outputDirectory']);config=out/'launch.properties';game=out/'game';game.mkdir();(game/'options.txt').write_text('onboardAccessibility:false\nrenderDistance:4\nsimulationDistance:5\nmaxFps:30\n');cfg=(old/'launch.properties').read_text();oldgame=next(l.split('=',1)[1] for l in cfg.splitlines() if l.startswith('gameDir='));config.write_text(cfg.replace(oldgame,str(game).replace('\\','/')));jdk=ROOT/'.deps/jdk-17.0.16+8';llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
    content=json.loads(Path(host['launchPreparation']['path']).read_text())
    inputs=[host['originalClient'],binding(config),content['assetIndex'],host['bridgeJar']]+[r['file'] for r in content['desktopLibraries']]
    for row in inputs:assert binding(row['path'])==row
    header=out/'minecraft_inputs.h'
    header.write_text('#define MC_CONFIG_PATH '+json.dumps(str(config))+'\nstruct McInput{const char* path;unsigned long long bytes;const char* sha256;};\nstatic const McInput mc_inputs[]={\n'+''.join('{'+json.dumps(r['path'])+','+str(r['bytes'])+'ULL,'+json.dumps(r['sha256'])+'},\n' for r in inputs)+'};\n')
    command=host['commands'][-1]['command'];options=[];i=1
    while i<command.index('-cp'):
        arg=command[i]
        if arg in ('--patch-module','--limit-modules','--add-modules'):arg+='='+command[i+1];i+=1
        options.append(arg);i+=1
    options.append('-Djava.class.path='+host['bridgeJar']['path'])
    opts=','.join('{const_cast<char*>('+json.dumps(v)+'),nullptr}' for v in options)
    source=out/'embedded-reference.cpp'
    source.write_text(r'''#include <windows.h>
#include <jni.h>
#include <stdio.h>
#include <stdlib.h>
extern "C" int ps4java_mc_java(JNIEnv*,void(*)(const char*),const char*,const char*);
extern "C" void ps4java_mc_json(FILE*);
extern "C" void ps4java_mc_jvm_exit(int);
extern "C" unsigned long long ps4java_mc_now_us(void){return GetTickCount64()*1000ULL+1;}
static void stage(const char* s){FILE* f=fopen("native-stages.log","ab");if(!f)ExitProcess(93);fprintf(f,"%s\n",s);fflush(f);fclose(f);}
extern "C" void ps4java_gpu_finish_from_vm(int code){FILE* f=fopen("native-exit.json","wb");if(!f)ExitProcess(94);fprintf(f,"{\"hostExitCode\":%d",code);ps4java_mc_json(f);fputs("}\n",f);fflush(f);fclose(f);ExitProcess(code);}
int main(){
HMODULE library=LoadLibraryW(JVM_PATH);if(!library)return 90;
auto create=reinterpret_cast<jint(JNICALL*)(JavaVM**,void**,void*)>(GetProcAddress(library,"JNI_CreateJavaVM"));if(!create)return 91;
JavaVMOption options[]={OPTIONS,{const_cast<char*>("exit"),reinterpret_cast<void*>(&ps4java_mc_jvm_exit)}};
JavaVMInitArgs args={};args.version=JNI_VERSION_1_8;args.nOptions=sizeof(options)/sizeof(options[0]);args.options=options;
JavaVM* vm=nullptr;JNIEnv* env=nullptr;int code=create(&vm,reinterpret_cast<void**>(&env),&args);if(code||!vm||!env)return 92;
code=ps4java_mc_java(env,stage,CONFIG_PATH,LOG_PATH);fprintf(stderr,"Bridge unexpectedly returned %d\n",code);vm->DestroyJavaVM();return 95;
}
'''.replace('JVM_PATH','L'+json.dumps(str(jdk/'bin/server/jvm.dll'))).replace('OPTIONS',opts).replace('CONFIG_PATH',json.dumps(str(config))).replace('LOG_PATH',json.dumps(str(out/'minecraft.log'))))
    policyobj=out/'policy.o';env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','');q=subprocess.run(list(map(str,[llvm/'clang.exe','-std=c11','-O2','-I',HERE,'-c',HERE/'session_policy_v2.c','-o',policyobj])),env=env,capture_output=True,text=True,timeout=60);(out/'compile-policy.log').write_text(q.stdout+q.stderr);assert q.returncode==0
    exe=out/'native-session.exe';compile=[llvm/'clang++.exe','-std=c++17','-O2','-static','-I',jdk/'include','-I',jdk/'include/win32','-I',out,'-I',HERE,'-I',ROOT/'native/minecraft-entry-probe-v2','-I',ROOT/'native/openjdk',HERE/'session.cpp',source,policyobj,'-o',exe]
    env=dict(os.environ);env['PATH']=str(jdk/'bin')+os.pathsep+str(llvm)+os.pathsep+env.get('PATH','')
    for name in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(name,None)
    p=subprocess.run(list(map(str,compile)),env=env,capture_output=True,text=True,timeout=90);log=out/'compile.log';log.write_text(p.stdout+p.stderr);assert p.returncode==0,str(log)
    with (out/'embedded.log').open('wb') as stream:p=subprocess.run([str(exe)],cwd=out,env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=150)
    assert p.returncode==0,p.returncode
    exitpath=out/'native-exit.json';value=json.loads(exitpath.read_text());state=value['minecraftStartup']
    assert value['hostExitCode']==0 and state['vmExitHookCalled'] and state['vmExitCode']==0
    assert state['phase']==5 and not state['phaseError'] and state['invoked'] and not state['returned']
    assert state['preflightFiles']==state['expectedPreflightFiles']==len(inputs)
    assert state['localFramePushed'] and not state['localFramePopped'] and state['checkpointRegistered'] and not state['checkpointUnregistered']
    assert state['submitted']==state['acknowledged']==state['videoOpened']==state['videoClosed']==state['videoErrors']==0
    assert state['code']!=0 # PC success cannot satisfy real Orbis VideoOut gates.
    game=(out/'minecraft.log').read_text(errors='replace');assert 'actual_title_screen_stable_no_loading_overlay' in game and 'Stopping!' in game
    result=dict(schema=1,status='actual_jni_game_title_and_vm_exit_hook_passed_on_host_target_video_gate_rejects_host',outputDirectory=str(out),
        hostReference=binding(hostpath),source=binding(HERE/'session.cpp'),javaSource=host['source'],builder=binding(__file__),generatedHeader=binding(header),
        wrapper=binding(source),executable=binding(exe),compileCommand=list(map(str,compile)),compileLog=binding(log),exitReceipt=binding(exitpath),
        stageLog=binding(out/'native-stages.log'),gameLog=binding(out/'minecraft.log'),observed=state,
        exactProductionJniAdapterExecuted=True,actualSignedClientReachedTitle=True,actualJniExitHookInvoked=True,
        targetVideoGateCorrectlyRejectedHost=True,consoleTested=False,nativeTitleVerified=False,nativePlay=False,inputs=inputs)
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),hostTitle=True,jniExitHook=True,targetVideoGateRejectedHost=True)))

if __name__=='__main__':main()
