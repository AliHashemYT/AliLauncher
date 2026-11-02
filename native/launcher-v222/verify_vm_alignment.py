from common import ROOT,HERE,LLVM,bind
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess
target=ROOT/'artifacts/launcher-vm-align-reference-2.03-v1.json';assert not target.exists()
out=Path('G:/OrbisCraft-Builds/vm-align-reference-2.22')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[]
for c,label in [([LLVM/'clang.exe','-O2','-std=c11','-Wall','-Wextra','-Werror',HERE/'VmAlignmentReference.c','-o',out/'alignment.exe'],'compile-exact-alignment-and-VA-policies'),([out/'alignment.exe'],'exercise-requirements-and-synthetic-fragmentation')]:
 c=list(map(str,c));r=subprocess.run(c,capture_output=True,text=True,timeout=120);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(r.stdout.strip())
policy=ROOT/'artifacts/launcher-vm-align-2.03-v1.json';j=json.loads(policy.read_text());assert j['originalObjectReproducedByteIdentically'] and j['changedMembers']==['winsys_amdgpu_radv_amdgpu_bo.c.o']
s=(HERE/'radv_amdgpu_bo.c').read_text(encoding='utf-8');assert '#if defined(__PS4__)\n   unsigned virt_alignment = oc_orbis_vm_alignment(alignment, getpagesize());'in s
target.write_text(json.dumps(dict(schema=1,status='PC_required_alignment_and_synthetic_VA_trace_pass_not_physical_performance',policy=bind(policy),source=[bind(HERE/'gpu_vm_alignment.h'),bind(HERE/'VmAlignmentReference.c')],commands=commands,physicalPs4Verified=False,syntheticTraceNotActualPs4AllocationTrace=True,performanceGainClaimed=False),indent=2)+'\n');print(target)
