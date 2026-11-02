"""Execute actual accounting wrappers with fixed mapping/reservation replacement."""
from common import ROOT,HERE,LLVM,bind
from pathlib import Path
from datetime import datetime,timezone
import subprocess,json
target=ROOT/'artifacts/launcher-census-reference-2.14-v1.json';assert not target.exists()
out=Path('G:/OrbisCraft-Builds/census-reference-2.15')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
(out/'kernel_reference_api.h').write_text('#pragma once\n#include <stddef.h>\n#include <stdint.h>\nextern "C" size_t sceKernelGetDirectMemorySize(void);\n')
text=(ROOT/'native/minecraft-c1-v182/census_reference.cpp').read_text()
text=text.replace('static int mode,','static int reserve_error;\nstatic int mode,')
text=text.replace('extern "C" void ps4java_direct_stats', 'extern "C" int32_t __real_sceKernelReserveVirtualRange(void**,size_t,int32_t,size_t){errno=EBUSY;return reserve_error;}\nextern "C" void ps4java_direct_stats')
needle=' puts("CENSUS_REFERENCE_PASS'
i=text.index(needle)
text=text[:i]+r'''
 /* ReserveVirtualRange FIXED is the demand allocator's real revoke operation.
    Earlier census wrappers missed it and accumulated stale views indefinitely. */
 allocation_error=0;uint64_t savedOverflow=overflow;void* fixed=reinterpret_cast<void*>(0x4000000);
 for(unsigned cycle=0;cycle<5000;cycle++){
  assert(!__wrap_sceKernelAllocateDirectMemory(0,0,16384,16384,0,&physical));
  assert(!__wrap_sceKernelMapDirectMemory(&fixed,16384,0x33,0x10,physical,16384));
  assert(!__wrap_sceKernelMapDirectMemory(&fixed,16384,0x33,0x10,physical,16384));
  unsigned active=0;for(auto&m:mappings)if(m.bytes)active++;assert(active==1);
  reserve_error=-22;assert(__wrap_sceKernelReserveVirtualRange(&fixed,16384,0x10,16384)==-22);
  active=0;for(auto&m:mappings)if(m.bytes)active++;assert(active==1);reserve_error=0;
  assert(!__wrap_sceKernelReserveVirtualRange(&fixed,16384,0x10,16384)&&errno==EBUSY);
  active=0;for(auto&m:mappings)if(m.bytes)active++;assert(active==0);
  assert(!__wrap_sceKernelReleaseDirectMemory(physical,16384));
 }
 assert(overflow==savedOverflow&&live==0);
 puts("CENSUS_FIXED_REPLACEMENT_PASS cycles=5000 repeatedFixedMapRetiresOldView=true successfulReserveRevokesOldView=true failedReserveRetainsView=true registryOverflowUnchanged=true actualKernel=false");
''' +text[i:]
path=out/'reference.cpp';path.write_text(text)
commands=[]
for c,label in [([LLVM/'clang++.exe','-std=c++17','-O2','-static','-DMEMORY_CENSUS_REFERENCE=1','-I',HERE,'-I',out,'-I',ROOT/'native/minecraft-c1-v182',path,'-o',out/'census.exe'],'compile'),([out/'census.exe'],'execute')]:
 c=list(map(str,c));r=subprocess.run(c,cwd=out,capture_output=True,text=True,timeout=120);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(label,r.stdout.strip(),flush=True)
v=json.loads((out/'census.json').read_text())['physicalMemoryCensus']
assert v['gpuAccessiblePhysicalMappedBytes']==v['scanoutPhysicalMappedBytes']==8*1024*1024 and v['complete']
target.write_text(json.dumps(dict(schema=1,source=bind(HERE/'memory_census.cpp'),commands=commands,maximumQueries=512,fixedReplacementCycles=5000,noRegistryOverflow=True,failedOperationsDoNotAlterLedger=True,physicalPs4Verified=False),indent=2)+'\n')
print(target)
