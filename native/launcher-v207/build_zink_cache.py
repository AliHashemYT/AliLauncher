"""Reproduce consumed Zink BO object, then change only unused-cache policy/observation."""
from common import ROOT,HERE,LLVM,bind
from pathlib import Path
from datetime import datetime,timezone
import json,shlex,subprocess,os,hashlib,shutil

target=ROOT/'artifacts/launcher-zink-cache-2.07-v1.json';assert not target.exists()
basePath=ROOT/'artifacts/native-launcher-build-2.06-v3.json';base=json.loads(basePath.read_text());link=next(x['command']for x in base['commands']if '-pie'in x['command'])
oldar=Path(next(x for x in link if x.endswith('.a')and'libgallium-'in x))
old=Path('D:/PS4-Java-Builds/gpu-prototype/run-20261013T061201121139Z/mesa-target')
row=next(x for x in json.loads((old/'compile_commands.json').read_text(encoding='utf-8'))if x['file'].endswith('/zink_bo.c'));upstream=(old/row['file']).resolve()
out=Path('H:/PS4-Java-Builds/launcher-zink-cache-2.07')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
source=HERE/'zink_bo.c';text=upstream.read_text(encoding='utf-8')
text=text.replace('#include "zink_context.h"','#include "zink_context.h"\n#include "zink_idle_cache.h"\n#include "util/os_time.h"')
needle='''   /* Create managers. */
   pb_cache_init''';assert text.count(needle)==1
text=text.replace(needle,'''   uint64_t idle_budget = total_mem / 8;
#if defined(__PS4__)
   idle_budget = oc_zink_idle_cache_budget(total_mem);
   mesa_logi("orbis-zink-cache: unusedBudgetBytes=%"PRIu64" oldBudgetBytes=%"PRIu64" liveGpuResourceCap=false", idle_budget, total_mem / 8);
#endif
   /* Create managers. */
   pb_cache_init''')
assert text.count('total_mem / 8, offsetof')==1;text=text.replace('total_mem / 8, offsetof','idle_budget, offsetof')
needle='''   else
      bo_destroy(screen, bo);
}''';assert text.count(needle)==1
text=text.replace(needle,'''   else
      bo_destroy(screen, bo);
#if defined(__PS4__)
   /* Observe after the original add/eviction path. Never hold the cache lock
    * across logging, and never change in-flight resource/fence ownership. */
   static uint64_t next_report;
   uint64_t now = os_time_get_nano(), prior = p_atomic_read(&next_report);
   if (now >= prior && p_atomic_cmpxchg(&next_report, prior, now + 10000000000ull) == prior) {
      struct pb_cache *cache = &screen->pb.bo_cache;
      simple_mtx_lock(&cache->mutex);
      uint64_t bytes = cache->cache_size, limit = cache->max_cache_size;
      unsigned count = cache->num_buffers;
      simple_mtx_unlock(&cache->mutex);
      mesa_logi("orbis-zink-cache: unusedBytes=%"PRIu64" unusedBuffers=%u unusedBudgetBytes=%"PRIu64" liveResourcesUntouched=true", bytes, count, limit);
   }
#endif
}''')
assert not source.exists();source.write_text(text,encoding='utf-8')
commands=[];env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
def compile(origin,obj,label):
 c=shlex.split(row['command']);c[c.index('-o')+1]=str(obj)
 if origin:c[c.index('-c')+1]=str(origin)
 c=[x for x in c if x!='-MD']
 for flag in ['-MF','-MQ']:i=c.index(flag);del c[i:i+2]
 c[1:1]=['-I',str(HERE),'-I',str(upstream.parent)]
 p=subprocess.run(c,cwd=old,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180);log=out/(label+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);print(label+' passed',flush=True)
original=out/'baseline-zink_bo.c.o';compile(None,original,'reproduce-consumed-zink-BO')
assert original.read_bytes()==subprocess.check_output([LLVM/'llvm-ar.exe','p',oldar,'zink_bo.c.o']),'Stop: presumed source does not reproduce the consumed Zink object'
obj=out/'zink_bo.c.o';compile(source,obj,'compile-unused-cache-policy')
archive=out/oldar.name;shutil.copyfile(oldar,archive);archive.chmod(0o666);subprocess.run([LLVM/'llvm-ar.exe','r',archive,obj],check=True)
members=subprocess.check_output([LLVM/'llvm-ar.exe','t',oldar],text=True).splitlines();assert members==subprocess.check_output([LLVM/'llvm-ar.exe','t',archive],text=True).splitlines()
kept=[x for x in members if x!='zink_bo.c.o'];unchanged=[]
for i in range(0,len(kept),64):
 batch=kept[i:i+64];a=subprocess.check_output([LLVM/'llvm-ar.exe','p',oldar,*batch]);b=subprocess.check_output([LLVM/'llvm-ar.exe','p',archive,*batch]);assert a==b;unchanged.append(dict(members=batch,sha256=hashlib.sha256(a).hexdigest()))
egl=[bind(Path(x))for x in link if x.endswith('.a')and any(n in x for n in ['libEGL.a','libgallium-','libglapi'])]
for x in egl:
 if x['path']==str(oldar.resolve()):x.update(bind(archive))
setsha=hashlib.sha256(json.dumps(egl,sort_keys=True,separators=(',',':')).encode()).hexdigest()
target.write_text(json.dumps(dict(schema=1,baseline=bind(basePath),baselineArchive=bind(oldar),archive=bind(archive),originalObjectReproducedByteIdentically=True,changedMembers=['zink_bo.c.o'],unchangedMembers=unchanged,source=bind(source),upstream=bind(upstream),policy=bind(HERE/'zink_idle_cache.h'),commands=commands,eglArchiveSet=egl,eglArchiveSetSha256=setsha,identityAlgorithm='SHA256 canonical JSON sorted keys compact separators of named bound EGL/Gallium/glapi archive rows',liveResourceCapEnabled=False,gpuArenaOrHeapChanged=False,fenceOwnershipChanged=False,physicalPs4Verified=False),indent=2)+'\n');print(target)
