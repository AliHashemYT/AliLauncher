"""Prepare a bounded standalone C1 validation ELF; Minecraft remains unchanged."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,shlex,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 out=Path('D:/PS4-Java-Builds/c1-session-1.65')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);build=str(uuid.uuid4());commands=[]
 def run(c,label):
  c=list(map(str,c));execution=c
  if sum(map(len,c))>20000:
   rsp=out/(label+'.rsp');parts=[s.replace('\\','/') for s in c[1:]];rsp.write_text('\n'.join(subprocess.list2cmdline([s]) for s in parts)+'\n',encoding='utf-8');assert shlex.split(rsp.read_text(encoding='utf-8'))==parts;execution=[c[0],'@'+str(rsp)]
  r=subprocess.run(execution,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=240);log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log)
 oldpath=ROOT/'artifacts/gpu-java-window-build-1.63-safe.json';old=json.loads(oldpath.read_text(encoding='utf-8'));previous=Path(old['outputDirectory']);c1path=ROOT/'artifacts/hotspot-c1-orbis-link-v7.json';c1=json.loads(c1path.read_text(encoding='utf-8'));validationPath=ROOT/'artifacts/hotspot-c1-validation-v3.json';validation=json.loads(validationPath.read_text(encoding='utf-8'));assert c1['strictLinkCode']==0
 for name in ['zero_probe_inputs.h','gpu_stb_core_inputs.h','identity.h']:
  text=(previous/name).read_text(encoding='utf-8').replace(old['buildId'],build);(out/name).write_text(text,encoding='utf-8')
 main=(previous/'main.c').read_text(encoding='utf-8').replace('v163','v165').replace('1.63','1.65').replace('native-java-gpu-window-v163','native-java-c1-v165')
 start=main.index('static void* worker(');end=main.index('int main(void)',start)
 worker='''extern int ps4java_c1_codecache_preflight(void);
extern int ps4java_c1_standalone(void);
static void* worker(void* ignored){
    worker_code=ps4java_c1_codecache_preflight();
    ps4java_gpu_trace("c1-isolated-codecache-preflight",0,worker_code);
    if(!worker_code){worker_code=ps4java_gpu_fault_restore();ps4java_gpu_trace("fault-capture-restored-before-c1",0,worker_code);}
    if(!worker_code)worker_code=ps4java_c1_standalone();
    atomic_store_explicit(&worker_done,1,memory_order_release);return NULL;
}
'''
 main=main[:start]+worker+main[end:];main=main.replace('UINT64_C(900000000)','UINT64_C(180000000)').replace('"native_egl_worker_returned"','"standalone_c1_worker_returned"')
 (out/'main.c').write_text(main,encoding='utf-8')
 boot=(previous/'zero_bootstrap_gpu.cpp').read_text(encoding='utf-8').replace('v163','v165').replace('1.63','1.65').replace(old['buildId'],build)
 # Keep image/semaphore/platform gates. The standalone test does not require
 # Minecraft or the graphics/audio fixtures before creating its isolated VM.
 start=boot.index('    mark("JAR fixture preflight")');end=boot.index('    r->configuration_code=semaphore_preflight();',start)
 boot=boot[:start]+boot[end:]
 boot=re.sub(r'\{const_cast<char\*>\("-Djava.class.path=[^"\n]+"\),nullptr\}', '{const_cast<char*>("-Djava.class.path=/app0/runtime/ps4-c1-validation.jar"),nullptr}',boot)
 boot=boot.replace('"-Xmx1024m"','"-Xmx64m"')
 oldopts='    JavaVMOption options[]={'
 newopts=oldopts+'''
        {const_cast<char*>("-Xbatch"),nullptr},
        {const_cast<char*>("-XX:CompileThreshold=100"),nullptr},
        {const_cast<char*>("-XX:CompileCommand=compileonly,org/ps4java/perf/C1Validation.kernel"),nullptr},
        {const_cast<char*>("-XX:ReservedCodeCacheSize=16m"),nullptr},
        {const_cast<char*>("-XX:InitialCodeCacheSize=4m"),nullptr},
        {const_cast<char*>("-XX:-SegmentedCodeCache"),nullptr},
        {const_cast<char*>("-XX:UseAVX=0"),nullptr},
        {const_cast<char*>("-XX:-UseFMA"),nullptr},'''
 assert boot.count(oldopts)==1;boot=boot.replace(oldopts,newopts)
 start=boot.index('    uint64_t window_bytes=0;');end=boot.index('    JavaVM* vm=nullptr;',start)
 probe=validation['probeJar'];boot=boot[:start]+f'''    uint64_t checked_bytes=0;char checked_sha[65]={{}};
    if(check_file("/app0/runtime/ps4-c1-validation.jar",{probe['bytes']},"{probe['sha256']}",&checked_bytes,checked_sha))return r->code=EIO;
'''+boot[end:]
 start=boot.index('    // Define the exact bytes verified above.');end=boot.index('    r->destroy_attempted=1;',start)
 replacement='''    char result_path[288];snprintf(result_path,sizeof(result_path),"/data/ps4java/gpu-probe/v165-%llu-c1-validation.jsonl",ps4java_gpu_nio_run_id());
    FILE* result=fopen(result_path,"wb");
    if(!result)r->code=EIO;
    else {fprintf(result,"{\\"appVersion\\":\\"1.65\\",\\"buildId\\":\\"BUILD_ID_VALUE\\",\\"runId\\":\\"%llu\\"}\\n",ps4java_gpu_nio_run_id());
        mark("C1 actual Java method validation begin");r->code=ps4java_c1_validate(env,result);r->java_executed=!r->code;
        if(fflush(result)&&!r->code)r->code=EIO;if(fclose(result)&&!r->code)r->code=EIO;mark("C1 actual Java method validation finished");}
'''.replace('BUILD_ID_VALUE',build)
 boot='extern "C" int ps4java_c1_validate(struct JNIEnv_*,FILE*);\n'+boot[:start]+replacement+boot[end:]
 # FILE is declared before the new interface prototype.
 boot='#include <stdio.h>\n'+boot
 boot+='''
extern "C" void ps4java_gpu_java_stage(const char*);
extern "C" int ps4java_c1_standalone(void){
    Ps4jvmZeroBootstrapReport report={};int code=ps4jvm_zero_bootstrap_probe(&report,ps4java_gpu_java_stage);
    char path[288];snprintf(path,sizeof(path),"/data/ps4java/gpu-probe/v165-%llu-c1-bootstrap.json",ps4java_gpu_nio_run_id());
    FILE* f=fopen(path,"wb");if(!f)return code?code:EIO;
    fprintf(f,"{\\"appVersion\\":\\"1.65\\",\\"buildId\\":\\"BUILD_ID_VALUE\\",\\"runId\\":\\"%llu\\",\\"standaloneC1Code\\":%d",ps4java_gpu_nio_run_id(),code);
    ps4jvm_zero_bootstrap_json(f,&report);fputs("}\\n",f);if(fflush(f)&&!code)code=EIO;if(fclose(f)&&!code)code=EIO;return code;
}
'''.replace('BUILD_ID_VALUE',build)
 (out/'zero_bootstrap_gpu.cpp').write_text(boot,encoding='utf-8')
 objects={}
 for name in ['main.c','zero_bootstrap_gpu.cpp','codecache.cpp']:
  source=HERE/name if name=='codecache.cpp' else out/name
  templateName='main.c' if name=='main.c' else 'zero_bootstrap_gpu.cpp'
  cmd=list(next(r['command'] for r in old['commands'] if '-c' in r['command'] and Path(r['command'][r['command'].index('-c')+1]).name==templateName))
  cmd[1:1]=['-I',str(out),'-I',str(ROOT/'native/ps4')];cmd[cmd.index('-c')+1]=str(source);obj=out/(Path(name).stem+'.o');cmd[cmd.index('-o')+1]=str(obj);run(cmd,'compile-'+name);objects[name]=bind(obj)
 link=list(c1['commands'][-1]['command']);
 for name in ['main.c','zero_bootstrap_gpu.cpp']:
  oldobj=next(r['command'][r['command'].index('-o')+1] for r in old['commands'] if '-c' in r['command'] and Path(r['command'][r['command'].index('-c')+1]).name==name)
  assert link.count(oldobj)==1,(name,oldobj);link[link.index(oldobj)]=objects[name]['path']
 elf=out/'c1-standalone.elf';link[link.index('-o')+1]=str(elf);link[1:1]=[objects['codecache.cpp']['path'],*[r['path'] for r in validation['targetObjects']]];run(link,'strict-link-standalone-c1-validation')
 result=dict(schema=1,status='standalone_c1_validation_elf_strictly_linked_not_packaged',appVersion='1.65',buildId=build,executable=bind(elf),outputDirectory=str(out),baseline=bind(oldpath),c1Vm=bind(c1path),validation=bind(validationPath),probeJar=probe,objects=objects,sources=[bind(out/n) for n in ['main.c','zero_bootstrap_gpu.cpp','identity.h','zero_probe_inputs.h','gpu_stb_core_inputs.h']]+[bind(HERE/'codecache.cpp'),bind(__file__)],commands=commands,deadlineSeconds=180,codeCacheMiB=16,javaHeapMiB=64,gameFilesModified=False,gameplayAttempted=False,existingGpuInputRuntimeChanged=False,consoleTested=False,priorGameRegressionRun=False,targetCompiledJavaVerified=False,scope='Separate C1 bootstrap and actual int-method correctness/timing. Codecache permissions must pass before JNI_CreateJavaVM. Only synthetic kernel is eligible for C1 compilation; no Minecraft world or game save is opened. Old main summary retains unrun GPU fields as false/zero. Result evidence is c1-validation/c1-bootstrap, not the legacy full-GPU verifier.')
 target=ROOT/'artifacts/c1-standalone-build-1.65-v1.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),buildId=build,elf=str(elf))))
if __name__=='__main__':main()
