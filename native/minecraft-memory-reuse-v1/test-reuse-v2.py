"""Reproduce the real card-table guard rejection on old code, then prove reuse fix."""
from pathlib import Path
from datetime import datetime,timezone
import ast,hashlib,json,subprocess,re
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;OLD=ROOT/'native/minecraft-direct-memory-v1';LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-cardtable-reuse-reference-v2.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/minecraft-cardtable-reuse-reference-v2')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 raw=[n.value for n in ast.walk(ast.parse((OLD/'test-glue.py').read_text())) if isinstance(n,ast.Constant) and isinstance(n.value,str)]
 api=next(t for t in raw if t.startswith('#pragma once'));fixture=next(t for t in raw if t.startswith('#define main preserved_core_fixture_main'))
 fixture=fixture.replace('REFERENCE_CPP',json.dumps(str(HERE/'reference.cpp').replace('\\','/')))
 fixture=fixture.replace('static void* small;', 'static void* reuse_address;static bool small_owns=true,force_direct_reuse;static void* small;')
 fixture=fixture.replace('small=VirtualAlloc(nullptr,n,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);','small_owns=!reuse_address;small=VirtualAlloc(reuse_address,n,small_owns?(MEM_RESERVE|MEM_COMMIT):MEM_COMMIT,PAGE_READWRITE);')
 fixture=fixture.replace('assert(VirtualFree(p,0,MEM_RELEASE));small=nullptr;', 'assert(VirtualFree(p,small_owns?0:n,small_owns?MEM_RELEASE:MEM_DECOMMIT));small=nullptr;reuse_address=nullptr;')
 fixture=fixture.replace('return kernel(map(p,n,off,a));', 'if(force_direct_reuse){++map_calls;Physical* row=find(off);assert(row);row->address=reuse_address;row->logical=n;*p=VirtualAlloc(reuse_address,n,MEM_COMMIT,PAGE_READWRITE);return kernel(*p?0:EIO);}return kernel(map(p,n,off,a));')
 extra=r"""
if(is("reuse-anonymous")){
 const size_t heap=256ULL*1024*1024,trim=4U*1024*1024,table=2U*1024*1024+page;
 auto direct=static_cast<unsigned char*>(ps4java_game_reserve(heap));check(direct!=nullptr);
 check(ps4java_game_release(direct,trim)==0);reuse_address=direct;
 auto card=static_cast<unsigned char*>(ps4java_game_reserve(table));check(card==direct);
 int result=ps4java_game_protect(card+table-page,page,1,1,0);
 printf("REUSE_RESULT old=%d guardCommitCode=%d anonymousProtectCalls=%u\n",EXPECTED_OLD,result,small_protects);
 if(EXPECTED_OLD){check(result==EINVAL&&small_protects==0);check(ps4j_release(card,table)==0);}
 else{
  check(result==0&&small_protects==1);card[table-1]=0x7f;check(card[table-1]==0x7f);
  check(ps4java_game_protect(direct+trim-page,2*page,1,1,0)==EINVAL&&small_protects==1);
  check(ps4java_game_uncommit(card+table-page,page)==0&&fixed_calls==1);
  check(ps4java_game_protect(card+table-page,page,1,0,0)==0&&card[table-1]==0);
  check(ps4java_game_release(card,table)==0);
 }
 check(ps4java_game_release(direct+trim,heap-trim)==0);
 check(snapshot().held_bytes==0&&snapshot().live_regions==0&&snapshot().quarantined_regions==0);
}else if(is("reuse-direct")){
 const size_t heap=256ULL*1024*1024,trim=2U*1024*1024;
 auto direct=static_cast<unsigned char*>(ps4java_game_reserve(heap));check(direct!=nullptr);check(ps4java_game_release(direct,trim)==0);
 reuse_address=direct;force_direct_reuse=true;int error=0;
 auto second=static_cast<unsigned char*>(ps4java_direct_reserve(trim,&error));check(second==direct&&error==0);
 check(ps4java_game_protect(second,trim,1,1,0)==0);second[trim-1]=0x37;check(second[trim-1]==0x37);
 check(ps4java_game_protect(second+trim-page,2*page,1,1,0)==EINVAL);
 check(ps4java_game_release(second,trim)==0);check(ps4java_game_release(direct+trim,heap-trim)==0);
 check(snapshot().held_bytes==0&&snapshot().live_regions==0&&snapshot().quarantined_regions==0);
}else """
 assert fixture.count('if(is("happy")){')==1;fixture=fixture.replace('if(is("happy")){',extra+'if(is("happy")){')
 (out/'kernel_reference_api.h').write_text(api);(out/'fixture.cpp').write_text(fixture);cases=[];inputs=[binding(__file__),binding(OLD/'test-glue.py'),binding(HERE/'reference.cpp')]
 for name,folder,old in [('old',OLD,1),('new',HERE,0)]:
  text=(folder/'orbis_heap.cpp').read_text().replace('#include <orbis/libkernel.h>','#include "kernel_reference_api.h"').replace('#include <sys/mman.h>','#include "kernel_reference_api.h"');source=out/(name+'-glue.cpp');source.write_text(text)
  exe=out/(name+'.exe');c=[LLVM/'clang++.exe','-std=c++17','-O2','-static','-DEXPECTED_OLD='+str(old),'-I',out,'-I',folder,'-I',ROOT/'native/ps4',folder/'direct_heap.cpp',source,out/'fixture.cpp','-o',exe]
  p=subprocess.run(list(map(str,c)),capture_output=True,text=True,timeout=120);log=out/(name+'-compile.log');log.write_text(p.stdout+p.stderr);assert p.returncode==0,str(log)
  inputs.extend([binding(folder/'direct_heap.cpp'),binding(folder/'orbis_heap.cpp'),binding(source),binding(exe),binding(log)])
  for scenario in (['reuse-anonymous'] if old else ['reuse-anonymous','reuse-direct']):
   directory=out/(name+'-'+scenario);directory.mkdir();p=subprocess.run([exe,scenario],cwd=directory,capture_output=True,text=True,timeout=120);log=directory/'run.log';log.write_text(p.stdout+p.stderr);assert p.returncode==0,str(log);print(p.stdout,flush=True)
   cases.append(dict(build=name,scenario=scenario,checks=int(re.search(r'checks=([0-9]+)',p.stdout)[1]),log=binding(log),snapshot=binding(directory/'glue.json')))
 result=dict(schema=1,status='old_cardtable_guard_rejection_reproduced_and_live_mapping_reuse_fix_passed',oldGuardCommitCode=22,newGuardCommitCode=0,cardTableBytes=2113536,guardCommitBytes=16384,trimmedPrefixBytes=4194304,oldAnonymousProtectCalls=0,newAnonymousBackendActuallyExecuted=True,realHostPages=True,nativeKernelCallsMocked=True,mixedLiveOwnerSpansRejected=True,reusedDirectMappingDoesNotAliasLivePages=True,physicalCleanupVerified=True,oldExactSource=binding(OLD/'direct_heap.cpp'),newExactSource=binding(HERE/'direct_heap.cpp'),newGlueSource=binding(HERE/'orbis_heap.cpp'),cases=cases,checks=sum(x['checks'] for x in cases),inputs=inputs,wrapper=binding(out/'fixture.cpp'),apiHeader=binding(out/'kernel_reference_api.h'),consoleTested=False,nativePlay=False,scope='Deterministic reuse of trimmed virtual pages with real Windows protection/readback. Actual old/new production core and glue bodies execute; the public kernel API and OS address placement are injected. Matches the observed16KiB card-table commit failure, not proof of the exact target address or a console fix.')
 target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),checks=result['checks'])),flush=True)
if __name__=='__main__':main()
