"""Replace one VM startup-policy member; keep all JIT/GC/OS code otherwise exact."""
from common import ROOT,HERE,LLVM,bind
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,shutil,hashlib

target=ROOT/'artifacts/launcher-vm-policy-1.97-v1.json';assert not target.exists()
policy=json.loads((ROOT/'artifacts/launcher-modulepath-1.95-v1.json').read_text())
oldsource=Path(policy['bootPrimitivesSource']['path']);oldarchive=Path(policy['bootJvmArchive']['path'])
assert bind(oldsource)==policy['bootPrimitivesSource'] and bind(oldarchive)==policy['bootJvmArchive']
base=json.loads((ROOT/'artifacts/minecraft-c1-build-1.72-v1.json').read_text())
out=Path('G:/OrbisCraft-Builds/launcher-vm-policy-2.16')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
commands=[]
def run(c,label):
 c=list(map(str,c));r=subprocess.run(c,capture_output=True,text=True,errors='replace',timeout=240);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(label+' passed',flush=True)

old=oldsource.read_text();needle='CompressedClassSpaceSize == class_space_policy_bytes && MaxMetaspaceSize == max_metaspace_policy_bytes'
assert old.count(needle)==1
new='#include "vm_metadata_policy.h"\n'+old.replace(needle,'ps4java_vm_metadata_supported(CompressedClassSpaceSize,MaxMetaspaceSize)')
new=new.replace('Orbis Zero requires explicit MaxRAM=2048m/Xmx1024m/CompressedClassSpaceSize=16m/MaxMetaspaceSize=128m and the documented SerialGC probe options','Orbis requires explicit selected heap/MaxRAM, metadata pair16/128MiB or64/192MiB and the documented SerialGC options')
source=out/'zero-hotspot-primitives.cpp';source.write_text(new)
header=HERE/'core/vm_metadata_policy.h'
# Compile/execute the real guard body. The fixture models only OS/JVM flag
# plumbing, not the acceptance condition. Both old and new bodies are extracted.
def guard(s):
 a=s.index('jint os::init_2() {')+len('jint os::init_2() {');b=s.index('  Ps4jvmPropertiesReport properties',a)
 return s[a:b]+'\nreturn 0;\n'
fixture=out/'guard_reference.cpp'
fixture.write_text('''#include <stdint.h>
#include <stddef.h>
#include <errno.h>
#include <assert.h>
#include <stdio.h>
#include "vm_metadata_policy.h"
using jint=int;
const int JNI_ERR=-1; const uint64_t M=1048576;
const uint64_t max_ram_policy_bytes=2048*M,class_space_policy_bytes=16*M,max_metaspace_policy_bytes=128*M;
uint64_t probe_heap_bytes=2048*M,MaxRAM,MaxHeapSize,InitialHeapSize,CompressedClassSpaceSize,MaxMetaspaceSize;
int ThreadPriorityPolicy;
bool UseSerialGC,ReduceSignalUsage,UseNUMA,UseNUMAInterleaving,UseLargePages,MaxFDLimit,PerfAllowAtExitRegistration;
const char*AllocateHeapAt;
enum{F_MaxRAM,F_MaxHeapSize,F_CompressedClassSpaceSize,F_MaxMetaspaceSize};bool explicitFlags[4];
#define FLAG_MEMBER_ENUM(n) F_##n
struct JVMFlag{static bool is_cmdline(int n){return explicitFlags[n];}};
struct{bool configured,max_ram_explicit,max_heap_explicit;int configuration_code,priority_code,limits_code;uint64_t max_ram_policy_bytes,max_heap_policy_bytes;}zero_state;
int stage; void enter_zero_stage(int n){stage=n;} void warning(const char*){}
int old_guard(){'''+guard(old)+'''}
int new_guard(){'''+guard(new)+'''}
void reset(){zero_state={};zero_state.configured=true;stage=0;ThreadPriorityPolicy=0;
for(auto &v:explicitFlags)v=true;MaxRAM=2048*M;MaxHeapSize=probe_heap_bytes=2048*M;InitialHeapSize=1024*M;
CompressedClassSpaceSize=64*M;MaxMetaspaceSize=192*M;UseSerialGC=ReduceSignalUsage=true;
UseNUMA=UseNUMAInterleaving=UseLargePages=MaxFDLimit=PerfAllowAtExitRegistration=false;AllocateHeapAt=nullptr;}
int main(){int cases=0;reset();assert(old_guard()==-1&&stage==2&&zero_state.limits_code==EINVAL);cases++;
reset();assert(new_guard()==0);cases++;
reset();CompressedClassSpaceSize=16*M;MaxMetaspaceSize=128*M;assert(new_guard()==0&&old_guard()==0);cases++;
reset();MaxHeapSize=probe_heap_bytes=1536*M;assert(new_guard()==0);cases++;
reset();MaxMetaspaceSize=128*M;assert(new_guard()==-1);cases++;
reset();CompressedClassSpaceSize=32*M;assert(new_guard()==-1);cases++;
reset();MaxMetaspaceSize=256*M;assert(new_guard()==-1);cases++;
reset();explicitFlags[F_CompressedClassSpaceSize]=false;assert(new_guard()==-1);cases++;
reset();UseSerialGC=false;assert(new_guard()==-1);cases++;
reset();UseLargePages=true;assert(new_guard()==-1);cases++;
reset();MaxFDLimit=true;assert(new_guard()==-1);cases++;
reset();UseNUMA=true;assert(new_guard()==-1);cases++;
reset();MaxHeapSize=4096*M;assert(new_guard()==-1);cases++;
reset();InitialHeapSize=4096*M;assert(new_guard()==-1);cases++;
reset();zero_state.configured=false;assert(new_guard()==-1&&stage==1);cases++;
reset();ThreadPriorityPolicy=1;assert(new_guard()==-1&&stage==1);cases++;
printf("VM_POLICY_PASS cases=%d old64_192Rejected=true new64_192Accepted=true old16_128Preserved=true unsafeRejected=true\\n",cases);}
''')
run([LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',HERE/'core',fixture,'-o',out/'guard_reference.exe'],'compile-extracted-actual-VM-guard')
run([out/'guard_reference.exe'],'execute-old-rejection-new-bounded-policy-and-negative-cases')
cmd=list(next(c['command'] for c in base['commands'] if '-c' in c['command'] and Path(c['command'][c['command'].index('-c')+1]).name=='zero-hotspot-primitives.cpp'))
cmd[1:1]=['-I',str(HERE/'core')];cmd[cmd.index('-c')+1]=str(source);obj=out/'zero-hotspot-primitives.o';cmd[cmd.index('-o')+1]=str(obj)
run(cmd,'compile-actual-Orbis-VM-policy-member')
archive=out/'libhotspot-orbis-c1-metadata.a';shutil.copyfile(oldarchive,archive)
run([LLVM/'llvm-ar.exe','r',archive,obj],'replace-only-VM-policy-member')
def members(path):
 data=path.read_bytes();assert data[:8]==b'!<arch>\n';at=8;table=b'';result={}
 while at<len(data):
  h=data[at:at+60];assert len(h)==60 and h[58:60]==b'`\n';size=int(h[48:58]);name=h[:16].decode().strip();payload=data[at+60:at+60+size];at+=60+size+(size%2)
  if name=='//':table=payload;continue
  if name in ['/','/SYM64/']:continue
  if name.startswith('#1/'):
   n=int(name[3:]);name=payload[:n].rstrip(b'\0').decode();payload=payload[n:]
  elif name.startswith('/'):
   offset=int(name[1:]);end=table.index(b'/\n',offset);name=table[offset:end].decode()
  else:name=name.rstrip('/')
  assert name not in result;result[name]=hashlib.sha256(payload).hexdigest()
 return result
before=members(oldarchive);after=members(archive);assert before.keys()==after.keys()
changed=[n for n in before if before[n]!=after[n]];assert changed==['zero-hotspot-primitives.o'],changed
target.write_text(json.dumps(dict(schema=1,status='actual_Orbis_VM_guard_repaired_PC_exact_guard_and_archive_equivalence_pass',outputDirectory=str(out),originalArchive=bind(oldarchive),originalPrimitivesSource=bind(oldsource),activeJvmArchive=bind(archive),primitivesSource=bind(source),header=bind(header),guardFixture=bind(fixture),commands=commands,changedArchiveMembers=changed,retainedArchiveMembers={n:before[n] for n in before if n not in changed},oldGuardRejectsNewMetadata=True,oldDefaultPairPreserved=True,unsafeConfigurationsRejected=True,metadataPairsMiB=[[16,128],[64,192]],javaHeapIncreased=False,physicalPs4Verified=False),indent=2)+'\n');print(target)
