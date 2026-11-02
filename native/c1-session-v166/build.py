"""Correct the measured C1 heap-policy refusal without changing the game VM."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,shlex,shutil,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent

def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def prepared_primitives(text):
 assert text.count('const uint64_t probe_heap_bytes = 1024ULL * 1024ULL * 1024ULL;')==1
 text=text.replace('const uint64_t probe_heap_bytes = 1024ULL * 1024ULL * 1024ULL;','const uint64_t probe_heap_bytes = 64ULL * 1024ULL * 1024ULL;')
 text=text.replace('const uint64_t probe_audit_bytes = 128ULL * 1024ULL * 1024ULL;','const uint64_t probe_audit_bytes = 64ULL * 1024ULL * 1024ULL;')
 text=text.replace('Orbis Zero requires explicit MaxRAM=2048m/Xmx1024m','Orbis C1 requires explicit MaxRAM=2048m/Xmx64m')
 start=text.index('  ps4java_game_heap_stage("Game direct-memory audit begin");')
 end=text.index('  enter_zero_stage(4);',start)
 text=text[:start]+'''  // This isolated C1 VM uses a 64MiB anonymous heap (below the 256MiB
  // direct-memory routing threshold). The actual anonymous reserve/commit/
  // guard/reset/release audit above checks this exact heap size. The separate
  // 1GiB-only Minecraft direct-memory audit is not called or claimed here.
'''+text[end:]
 assert 'ps4java_game_heap_audit(' not in text
 return text

def main():
 target=ROOT/'artifacts/c1-standalone-build-1.66-v1.json';assert not target.exists()
 oldpath=ROOT/'artifacts/c1-standalone-build-1.65-v5.json';old=json.loads(oldpath.read_text(encoding='utf-8'))
 corepath=ROOT/'artifacts/hotspot-c1-orbis-core-v5.json';core=json.loads(corepath.read_text(encoding='utf-8'))
 unit=next(x for x in core['units'] if x['member']=='zero-hotspot-primitives.o')
 for row in [old['executable'],unit['source'],unit['object']]:assert bind(row['path'])==row
 previous=Path(old['outputDirectory']);out=Path('D:/PS4-Java-Builds/c1-session-1.66')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 build=str(uuid.uuid4());commands=[]
 def run(c,label):
  c=list(map(str,c));execution=c
  if sum(map(len,c))>20000:
   rsp=out/(label+'.rsp');parts=[s.replace('\\','/') for s in c[1:]];rsp.write_text('\n'.join(subprocess.list2cmdline([s]) for s in parts)+'\n',encoding='utf-8');assert shlex.split(rsp.read_text(encoding='utf-8'))==parts;execution=[c[0],'@'+str(rsp)]
  r=subprocess.run(execution,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=240);log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log)
  print(label+' passed',flush=True)
 for name in ['zero_probe_inputs.h','gpu_stb_core_inputs.h','identity.h','main.c','zero_bootstrap_gpu.cpp']:
  text=(previous/name).read_text(encoding='utf-8').replace(old['buildId'],build).replace('v165','v166').replace('1.65','1.66')
  if name=='main.c':text=text.replace('native_egl_worker_returned','standalone_c1_worker_returned')
  if name=='zero_bootstrap_gpu.cpp':
   text='#include <stdarg.h>\nextern "C" int ps4java_c1_vfprintf(FILE*,const char*,va_list);\nextern "C" int ps4java_c1_output_open(const char*);\nextern "C" int ps4java_c1_output_close(void);\nextern "C" unsigned long long ps4java_c1_output_bytes(void);\nextern "C" unsigned long long ps4java_c1_output_dropped(void);\n'+text
   # FILE must be declared before the hook's prototype.
   text='#include <stdio.h>\n'+text
   text=text.replace('    JavaVMOption options[]={','    JavaVMOption options[]={\n        {const_cast<char*>("vfprintf"),reinterpret_cast<void*>(&ps4java_c1_vfprintf)},')
   oldcall='    Ps4jvmZeroBootstrapReport report={};int code=ps4jvm_zero_bootstrap_probe(&report,ps4java_gpu_java_stage);'
   newcall='''    char output_path[288];snprintf(output_path,sizeof(output_path),"/data/ps4java/gpu-probe/v166-%llu-vm-output.log",ps4java_gpu_nio_run_id());
    int code=ps4java_c1_output_open(output_path);if(code)return code;
    Ps4jvmZeroBootstrapReport report={};code=ps4jvm_zero_bootstrap_probe(&report,ps4java_gpu_java_stage);
    int output_code=ps4java_c1_output_close();if(!code&&output_code)code=output_code;'''
   assert text.count(oldcall)==1;text=text.replace(oldcall,newcall)
   before='    ps4jvm_zero_bootstrap_json(f,&report);fputs("}\\n",f);'
   after='''    Ps4jvmZeroRuntimeReport policy={};ps4jvm_get_zero_runtime_report(&policy);
    fprintf(f,",\\"runtimeLimits\\":{\\"code\\":%d,\\"maxRamBytes\\":%llu,\\"maxHeapBytes\\":%llu,\\"maxRamExplicit\\":%s,\\"maxHeapExplicit\\":%s},\\"vmOutput\\":{\\"code\\":%d,\\"bytes\\":%llu,\\"droppedMessages\\":%llu}",policy.limits_code,(unsigned long long)policy.max_ram_policy_bytes,(unsigned long long)policy.max_heap_policy_bytes,policy.max_ram_explicit?"true":"false",policy.max_heap_explicit?"true":"false",output_code,ps4java_c1_output_bytes(),ps4java_c1_output_dropped());
    ps4jvm_zero_bootstrap_json(f,&report);fputs("}\\n",f);'''
   assert text.count(before)==1;text=text.replace(before,after)
  (out/name).write_text(text,encoding='utf-8')
 source=out/'c1-hotspot-primitives.cpp';source.write_text(prepared_primitives(Path(unit['source']['path']).read_text(encoding='utf-8')),encoding='utf-8')
 cmd=list(unit['command']);cmd[cmd.index('-c')+1]=str(source);obj=out/'zero-hotspot-primitives.o';cmd[cmd.index('-o')+1]=str(obj);run(cmd,'compile-c1-policy')
 c1path=ROOT/'artifacts/hotspot-c1-orbis-link-v7.json';c1=json.loads(c1path.read_text(encoding='utf-8'));assert bind(c1['archive']['path'])==c1['archive']
 archive=out/'libhotspot-orbis-c1-policy64.a';shutil.copyfile(c1['archive']['path'],archive)
 llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
 def members(p):return subprocess.check_output([str(llvm/'llvm-ar.exe'),'t',str(p)],text=True,encoding='utf-8').splitlines()
 before_members=members(archive);assert before_members.count(obj.name)==1
 run([llvm/'llvm-ar.exe','r',archive,obj],'replace-c1-policy-only');assert members(archive)==before_members
 objects={}
 for name in ['main.c','zero_bootstrap_gpu.cpp','codecache.cpp','vm_output.cpp']:
  src=out/name if name in ['main.c','zero_bootstrap_gpu.cpp'] else HERE/name if name=='vm_output.cpp' else ROOT/'native/c1-session-v165/codecache.cpp'
  if name=='codecache.cpp':src=out/name;src.write_text((ROOT/'native/c1-session-v165/codecache.cpp').read_text(encoding='utf-8').replace('v165','v166').replace('1.65','1.66'),encoding='utf-8')
  template='main.c' if name=='main.c' else 'zero_bootstrap_gpu.cpp'
  cmd=list(next(r['command'] for r in old['commands'] if '-c' in r['command'] and Path(r['command'][r['command'].index('-c')+1]).name==template))
  cmd=[x.replace(str(previous),str(out)) for x in cmd];cmd[cmd.index('-c')+1]=str(src);obj=out/(Path(name).stem+'.o');cmd[cmd.index('-o')+1]=str(obj);run(cmd,'compile-'+name);objects[name]=bind(obj)
 link=list(old['commands'][-1]['command']);assert link.count(c1['archive']['path'])==1;link[link.index(c1['archive']['path'])]=str(archive)
 for name in ['main.c','zero_bootstrap_gpu.cpp','codecache.cpp']:
  prior=old['objects'][name]['path'];assert link.count(prior)==1;link[link.index(prior)]=objects[name]['path']
 link[1:1]=[objects['vm_output.cpp']['path']];elf=out/'c1-standalone.elf';link[link.index('-o')+1]=str(elf);run(link,'strict-link-c1-166')
 result=dict(schema=1,status='standalone_c1_policy64_elf_strictly_linked_not_packaged',appVersion='1.66',buildId=build,outputDirectory=str(out),executable=bind(elf),probeJar=old['probeJar'],objects=objects,archive=bind(archive),replacedMember='zero-hotspot-primitives.o',archiveMembers=len(before_members),baseline=bind(oldpath),primitivesBaseline=unit['source'],primitivesSource=bind(source),commands=commands,sources=[bind(p) for p in out.glob('*.cpp')]+[bind(out/'main.c'),bind(HERE/'vm_output.cpp'),bind(__file__)],policyHeapMiB=64,anonymousAuditMiB=64,directHeapAuditRun=False,deadlineSeconds=180,workingGameFilesChanged=False,targetCompiledJavaVerified=False,consoleTested=False)
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),buildId=build,elf=str(elf))))
if __name__=='__main__':main()
