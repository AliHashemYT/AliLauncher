"""Bundle expanded correctness/GC/thread/benchmark coverage in the proven C1 VM."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,shlex,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/c1-standalone-build-1.67-v1.json';assert not target.exists()
 oldpath=ROOT/'artifacts/c1-standalone-build-1.66-v1.json';old=json.loads(oldpath.read_text(encoding='utf-8'))
 validationPath=ROOT/'artifacts/hotspot-c1-validation-v7.json';v=json.loads(validationPath.read_text(encoding='utf-8'))
 previousValidation=ROOT/'artifacts/hotspot-c1-validation-v6.json';v6=json.loads(previousValidation.read_text(encoding='utf-8'))
 assert bind(old['executable']['path'])==old['executable'] and bind(old['archive']['path'])==old['archive']
 for obj in v['targetObjects']:assert bind(obj['path'])==obj
 jar=v['probeJar'];assert bind(jar['path'])==jar
 previous=Path(old['outputDirectory']);out=Path('D:/PS4-Java-Builds/c1-session-1.67')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 build=str(uuid.uuid4());commands=[]
 def run(c,label):
  c=list(map(str,c));execution=c
  if sum(map(len,c))>20000:
   rsp=out/(label+'.rsp');parts=[s.replace('\\','/') for s in c[1:]];rsp.write_text('\n'.join(subprocess.list2cmdline([s]) for s in parts)+'\n',encoding='utf-8');assert shlex.split(rsp.read_text(encoding='utf-8'))==parts;execution=[c[0],'@'+str(rsp)]
  r=subprocess.run(execution,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=240);log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(label+' passed',flush=True)
 for name in ['zero_probe_inputs.h','gpu_stb_core_inputs.h','identity.h','main.c','zero_bootstrap_gpu.cpp','codecache.cpp']:
  text=(previous/name).read_text(encoding='utf-8').replace(old['buildId'],build).replace('v166','v167').replace('1.66','1.67')
  if name=='zero_bootstrap_gpu.cpp':
   text=text.replace('org/ps4java/perf/C1Validation.kernel','org/ps4java/perf/C1Validation.compiled*')
   oldCheck=f'check_file("/app0/runtime/ps4-c1-validation.jar",{old["probeJar"]["bytes"]},"{old["probeJar"]["sha256"]}"'
   newCheck=f'check_file("/app0/runtime/ps4-c1-validation.jar",{jar["bytes"]},"{jar["sha256"]}"'
   assert text.count(oldCheck)==1;text=text.replace(oldCheck,newCheck)
   text=text.replace('mark("C1 actual Java method validation begin")','mark("C1 expanded staged validation begin")').replace('mark("C1 actual Java method validation finished")','mark("C1 expanded staged validation finished")')
   # Independent native wall-clock bounds around VM creation, validation and
   # destruction; an unavailable clock is recorded, never a fabricated zero.
   text=text.replace('namespace {\nPs4jvmZeroBootstrapReport*', '''namespace {
uint64_t create_start=0,create_end=0,validation_start=0,validation_end=0,destroy_start=0,destroy_end=0;
int clock_error=0;
void stamp(uint64_t* value){int code=ps4j_monotonic_nanos(value);if(code&&!clock_error)clock_error=code;}
Ps4jvmZeroBootstrapReport*''')
   text=text.replace('    r->create_code=JNI_CreateJavaVM(&vm,reinterpret_cast<void**>(&env),&args);','    stamp(&create_start);r->create_code=JNI_CreateJavaVM(&vm,reinterpret_cast<void**>(&env),&args);stamp(&create_end);')
   text=text.replace('r->code=ps4java_c1_validate(env,result);r->java_executed=!r->code;','stamp(&validation_start);r->code=ps4java_c1_validate(env,result);stamp(&validation_end);r->java_executed=!r->code;')
   text=text.replace('r->destroy_code=vm->DestroyJavaVM();','stamp(&destroy_start);r->destroy_code=vm->DestroyJavaVM();stamp(&destroy_end);')
   before='    ps4jvm_zero_bootstrap_json(f,&report);fputs("}\\n",f);'
   after='''    fprintf(f,",\\"nativeWallClock\\":{\\"code\\":%d,\\"createStartNs\\":%llu,\\"createEndNs\\":%llu,\\"validationStartNs\\":%llu,\\"validationEndNs\\":%llu,\\"destroyStartNs\\":%llu,\\"destroyEndNs\\":%llu}",clock_error,(unsigned long long)create_start,(unsigned long long)create_end,(unsigned long long)validation_start,(unsigned long long)validation_end,(unsigned long long)destroy_start,(unsigned long long)destroy_end);
    ps4jvm_zero_bootstrap_json(f,&report);fputs("}\\n",f);'''
   assert text.count(before)==1;text=text.replace(before,after)
  (out/name).write_text(text,encoding='utf-8')
 objects={}
 for name in ['main.c','zero_bootstrap_gpu.cpp','codecache.cpp']:
  template='main.c' if name=='main.c' else 'zero_bootstrap_gpu.cpp'
  cmd=list(next(r['command'] for r in old['commands'] if '-c' in r['command'] and Path(r['command'][r['command'].index('-c')+1]).name==template));cmd=[x.replace(str(previous),str(out)) for x in cmd]
  cmd[cmd.index('-c')+1]=str(out/name);obj=out/(Path(name).stem+'.o');cmd[cmd.index('-o')+1]=str(obj);run(cmd,'compile-'+name);objects[name]=bind(obj)
 link=list(old['commands'][-1]['command'])
 for name in objects:
  assert link.count(old['objects'][name]['path'])==1;link[link.index(old['objects'][name]['path'])]=objects[name]['path']
 old_names={Path(obj['path']).name for obj in v6['targetObjects']}
 new_names={Path(obj['path']).name for obj in v['targetObjects']}
 assert len(new_names)==len(v['targetObjects']) and old_names<=new_names
 for oldobj in v6['targetObjects']:
  replacements=[obj for obj in v['targetObjects'] if Path(obj['path']).name==Path(oldobj['path']).name];assert len(replacements)==1 and link.count(oldobj['path'])==1;link[link.index(oldobj['path'])]=replacements[0]['path']
 link[1:1]=[obj['path'] for obj in v['targetObjects'] if Path(obj['path']).name not in old_names]
 elf=out/'c1-standalone.elf';link[link.index('-o')+1]=str(elf);run(link,'strict-link-expanded-c1')
 result=dict(schema=1,status='expanded_c1_suite_strictly_linked_not_packaged',appVersion='1.67',buildId=build,outputDirectory=str(out),executable=bind(elf),baseline=bind(oldpath),validation=bind(validationPath),probeJar=jar,objects=objects,archive=old['archive'],commands=commands,sources=[bind(p) for p in out.iterdir() if p.suffix in ['.c','.cpp','.h']]+[bind(__file__)],deadlineSeconds=180,javaHeapMiB=64,codeCacheMiB=16,gameplayAttempted=False,targetExpandedSuiteVerified=False,priorWorkingC1ArchiveUnchanged=True,workingGameVmChanged=False)
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),buildId=build,elf=str(elf))))
if __name__=='__main__':main()
