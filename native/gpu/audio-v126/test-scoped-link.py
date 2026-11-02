"""Verify actual final ELF OpenAL semaphore and kernel API routing."""
from pathlib import Path
import json,subprocess
from build import binding
ROOT=Path(__file__).resolve().parents[3]
rpath=ROOT/'artifacts/gpu-java-window-build-1.26.json';r=json.loads(rpath.read_text());assert binding(r['executable']['path'])==r['executable']
tool=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin/llvm-objdump.exe'
mapping={'_ZN2al9semaphoreC2Ej':'init','_ZN2al9semaphoreD2Ev':'destroy','_ZN2al9semaphore4postEv':'post','_ZN2al9semaphore4waitEv':'wait','_ZN2al9semaphore8try_waitEv':'trywait'}
kernel={'init':'sceKernelCreateSema','destroy':'sceKernelDeleteSema','post':'sceKernelSignalSema','wait':'sceKernelWaitSema','trywait':'sceKernelPollSema'}
names=[*mapping,*['ps4jvm_orbis_sem_'+n for n in kernel]]
text=subprocess.check_output([str(tool),'--disassemble-symbols='+','.join(names),r['executable']['path']],text=True)
def body(name):return text.split('<'+name+'>:',1)[1].split('\n\n',1)[0]
for symbol,name in mapping.items():
 part=body(symbol);assert '<ps4jvm_orbis_sem_'+name+'>' in part,(symbol,part)
 assert not any('<'+n+'@plt>' in part for n in ('sem_init','sem_destroy','sem_post','sem_wait','sem_trywait','ksem_post'))
 assert 'ps4java_gpu_trace' in part
for name,api in kernel.items():assert '<'+api+'@plt>' in body('ps4jvm_orbis_sem_'+name)
log=Path(r['outputDirectory'])/'scoped-semaphore-routing-disassembly.txt';log.write_text(text)
proof=dict(schema=1,status='passed_actual_elf_openal_kernel_semaphore_routing',sourceExecutable=r['executable'],scopedOpenalFunctions=5,unchangedVmKernelAdapterUsed=True,kernelApiTargets=kernel,globalSdkSemaphoreInterposed=False,consoleTested=False,nativePlay=False,inputs=[binding(p) for p in [__file__,rpath,tool,log]],scope='All five final linked OpenAL semaphore methods call the real existing PS4 kernel adapter; each adapter calls its typed firmware API. No hardware success or crash-fix claim.')
out=ROOT/'artifacts/gpu-openal-scoped-link-reference-1.26.json';out.write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps(dict(status=proof['status'],report=str(out))))
