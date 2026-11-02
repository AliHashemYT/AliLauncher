"""Focused additive build from the exact physically tested 1.75 FINAL objects."""
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,os,uuid,shlex,re
from common import ROOT,HERE,LLVM,bind
JDK=ROOT/'.deps/jdk-17.0.16+8/bin'
def checked(row):assert bind(row['path'])==row,row['path'];return Path(row['path'])
def main():
 target=ROOT/'artifacts/minecraft-c1-build-1.77-v1.json';assert not target.exists()
 bp=ROOT/'artifacts/minecraft-c1-build-1.75-v4.json';base=json.loads(bp.read_text(encoding='utf-8'));before=Path(base['outputDirectory']);build=str(uuid.uuid4())
 out=Path('D:/PS4-Java-Builds/minecraft-c1-1.76')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','');commands=[];sources=[];objects=dict(base['objects']);replacement={}
 ancestors=[base]+[json.loads((ROOT/'artifacts'/n).read_text(encoding='utf-8')) for n in ['minecraft-c1-build-1.74-v1.json','minecraft-c1-build-1.73-v1.json','minecraft-c1-build-1.72-v2.json','minecraft-c1-build-1.71-v1.json']]
 def run(c,label):
  c=list(map(str,c));actual=c
  if '-pie' in c:
   args=[x.replace('\\','/') for x in c[1:]];rsp=out/(label+'.rsp');rsp.write_text('\n'.join(subprocess.list2cmdline([x])for x in args)+'\n',encoding='utf-8');assert shlex.split(rsp.read_text(encoding='utf-8'))==args;actual=[c[0],'@'+str(rsp)]
  p=subprocess.run(actual,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=600);log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);print(label+' passed',flush=True);return p.stdout
 def template(name):
  for a in ancestors:
   for row in a['commands']:
    c=row['command']
    if '-c' in c and Path(c[c.index('-c')+1]).name==name:return list(c)
  raise AssertionError(name)
 def compile(source,key,c=None):
  c=list(c or template('main.c'));c[1:1]=['-I',str(out),'-I',str(HERE),'-I',str(ROOT/'native/minecraft-c1-v175'),'-I',str(ROOT/'native/minecraft-world-v1'),'-I',str(ROOT/'native/minecraft-interactive-v1')]
  c[c.index('-c')+1]=str(source);obj=out/(key+'.o');c[c.index('-o')+1]=str(obj);run(c,'compile-'+key);sources.append(bind(source))
  if key in objects:replacement[objects[key]['path']]=str(obj)
  objects[key]=bind(obj)
 for name in ['identity.h','minecraft_inputs.h','zero_probe_inputs.h','gpu_stb_core_inputs.h']:
  text=(before/name).read_text(encoding='utf-8').replace(base['buildId'],build).replace('v175','v177').replace('1.75','1.77')
  if name=='identity.h':
   wsi_identity=json.loads((ROOT/'artifacts/wsi-native-1.76-v2.json').read_text(encoding='utf-8'));text=text.replace(wsi_identity['baselineArchive']['sha256'],wsi_identity['archive']['sha256'])
  (out/name).write_text(text,encoding='utf-8')
 # Only current linked objects whose source bears the build identity are rebuilt.
 for row in base['commands']:
  c=row['command']
  if '-c' not in c:continue
  keys=[k for k,v in objects.items() if v['path']==c[c.index('-o')+1]]
  if not keys:continue
  key=keys[0];source=Path(c[c.index('-c')+1]);text=source.read_text(encoding='utf-8')
  changed=HERE/source.name
  if key=='session':source=HERE/'session.cpp';text=source.read_text(encoding='utf-8')
  elif changed.is_file() and key in ['runtime_v2','frame_hooks','output_status']:source=changed;text=source.read_text(encoding='utf-8')
  elif not any(s in text for s in ['v175','1.75',base['buildId'],'identity.h']) and key!='budget':sources.append(bind(source));continue
  text=text.replace(base['buildId'],build).replace('v175','v177').replace('1.75','1.77')
  if key=='main':
   text='#include <time.h>\n#include <fcntl.h>\n'+text
   text=text.replace('unsigned long long run=sceKernelGetProcessTime();','unsigned long long run=(unsigned long long)time(NULL)*1000000ULL+(sceKernelGetProcessTime()%1000000ULL);')
   text=text.replace('trace_file=fopen(path,"wb");','int trace_fd=open(path,O_WRONLY|O_CREAT|O_EXCL,0600);trace_file=trace_fd>=0?fdopen(trace_fd,"wb"):NULL;')
   text=text.replace('"MESA_LOG_LEVEL","warn"','"MESA_LOG_LEVEL","warning"')
   text=text.replace('setenv("ORBIS_EGL_MODE",resolution,1)', 'setenv("ORBIS_START_MODE",resolution,1) || setenv("ORBIS_EGL_MODE",resolution,1)')
   text=text.replace('    if(setenv("ALSOFT_DRIVERS"','    ps4java_gpu_trace("runtime-environment-before-setenv",0,0);\n    if(setenv("ALSOFT_DRIVERS"')
   text=text.replace('    snprintf(path,sizeof(path),"%s-fault.json",prefix);','    ps4java_gpu_trace("runtime-environment-ready",0,0);\n    snprintf(path,sizeof(path),"%s-fault.json",prefix);')
   old='fprintf(trace_file,"{\\"operation\\":\\"%s\\",\\"stage\\":%d,\\"code\\":%d}\\n",op,stage,code);'
   new='fprintf(trace_file,"{\\"operation\\":\\"%s\\",\\"stage\\":%d,\\"code\\":%d,\\"monotonicUs\\":%llu,\\"utcSeconds\\":%lld}\\n",op,stage,code,ps4java_mc_now_us(),(long long)time(NULL));'
   assert old in text;text=text.replace(old,new)
  if key=='budget':
   text='extern "C" {void ps4java_native_alloc_json(FILE*);void ps4java_wsi_json(FILE*);}\n'+text
   text='#include <stdio.h>\n'+text
   text=text.replace('ps4java_output_status_json(out);','ps4java_output_status_json(out);ps4java_native_alloc_json(out);ps4java_wsi_json(out);')
  generated=out/source.name;generated.write_text(text,encoding='utf-8');compile(generated,key,c)
 # session was compiled from the old bridge path and needs its corrected JNI registration.
 if 'session' not in [k for k,v in objects.items() if str(out)in v['path']]:compile(HERE/'session.cpp','session',template('session.cpp'))
 compile(HERE/'alloc_status.c','alloc_status',template('main.c'))
 displayp=ROOT/'artifacts/display-native-1.76-v3.json';display=json.loads(displayp.read_text(encoding='utf-8'));checked(display['archive'])
 wsip=ROOT/'artifacts/wsi-native-1.76-v2.json';wsi=json.loads(wsip.read_text(encoding='utf-8'));checked(wsi['archive']);checked(wsi['source'])
 link=list(next(x['command'] for x in base['commands'] if '-pie' in x['command']))
 for old,new in replacement.items():assert link.count(old)==1,old;link[link.index(old)]=new
 old_display=json.loads(checked(base['displayNativeBuild']).read_text(encoding='utf-8'))['archive']['path'];assert link.count(old_display)==1;link[link.index(old_display)]=display['archive']['path']
 assert link.count(wsi['baselineArchive']['path'])==1;link[link.index(wsi['baselineArchive']['path'])]=wsi['archive']['path']
 link.insert(link.index(base['activeJvmArchive']['path']),objects['alloc_status']['path'])
 assert not any(x in link for x in ['--wrap='+s for s in ['malloc','calloc','realloc','free','memalign']])
 elf=out/'minecraft-c1.elf';link[link.index('-o')+1]=str(elf);link=[x for x in link if not x.startswith('--Map=')];link.append('--Map='+str(out/'link.map'));run(link,'strict-focused-gameplay-link')
 for row in [base['activeJvmArchive'],base['audioOutArchive'],base['observerJar']]:checked(row)
 result=dict(base);result.update(appVersion='1.77',status='allocator_startup_regression_removed_safe720p_console_pending',buildId=build,baseline=bind(bp),outputDirectory=str(out),executable=bind(elf),objects=objects,sources=sources+[bind(__file__),bind(HERE/'runtime.h'),display['source'],wsi['source'],wsi['ownershipHeader']],commands=commands,linkMap=bind(out/'link.map'),displayNativeBuild=bind(displayp),wsiNativeBuild=bind(wsip),observerJarUnchanged=True,all568JvmArchiveMembersUnchanged=True,audioArchiveByteIdentical=True,consoleTested=False,performanceImprovementMeasured=False,heapDefaultMiB=1536,heap2GiBVerified=False,physical1080Verified=False,globalAllocatorHooksEnabled=False,allocatorTelemetryAvailable=False,retainedDisplayFixConsoleTested=False)
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(str(target))
if __name__=='__main__':main()
