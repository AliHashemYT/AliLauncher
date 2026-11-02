"""Compile exact native ticket/handoff bodies with host filesystem and mocked LoadExec."""
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,os
from common import ROOT,HERE,LLVM,bind
target=ROOT/'artifacts/native-launcher-lifecycle-reference-1.85-v1.json';assert not target.exists()
out=Path('H:/PS4-Java-Builds/native-launcher-lifecycle-reference-1.85')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
root=(out/'state').as_posix()
source=(HERE/'r3/platform.cpp').read_text().split('static void progress(')[0]
source='\n'.join(line for line in source.splitlines()if not line.startswith('#include <orbis/'))
source=source.replace('static const char* ROOT="/data/ps4java/launcher/v1";','static const char* ROOT="'+root+'";')
source=source.replace('static void event(const char*stage,int code){','static void event(const char*stage,int code){')
prefix='#include "host_posix.h"\n#include <stdint.h>\n#include <string>\nstatic unsigned long long sceKernelGetProcessTime(){return 123;}\nstatic int calls;static std::string requested;static int sceSystemServiceLoadExec(const char*path,const char**){++calls;requested=path;return 77;}\n'
# Host compatibility header must follow errno declarations and system stat definition.
prefix='#include <errno.h>\n#include <sys/stat.h>\n'+prefix
test=r'''
#include <assert.h>
int main(){
 assert(!lc_init(&store,ROOT));LcInstance i;assert(!lc_create(&store,"Lifecycle","vanilla",2048,&i));
 assert(!lc_select(&store,&i,0));
 assert(!lc_atomic((std::string(ROOT)+"/launch.ticket").c_str(),("id="+std::string(i.id)+"\n").c_str()));
 assert(orbiscraft_boot_game()==1);assert(orbiscraft_selected_heap()==2048);assert(orbiscraft_boot_game()==0);
 assert(orbiscraft_return_launcher(0)==77);assert(calls==1&&requested=="/app0/eboot.bin");assert(!regular((std::string(ROOT)+"/active.lock").c_str()));
 assert(!lc_select(&store,&i,0));assert(orbiscraft_exec_game()==77);assert(calls==2);assert(!regular((std::string(ROOT)+"/launch.ticket").c_str()));assert(!regular((std::string(ROOT)+"/active.lock").c_str()));
 assert(!lc_atomic((std::string(ROOT)+"/launch.ticket").c_str(),"id=i-wrong\n"));assert(!orbiscraft_boot_game());
 assert(orbiscraft_return_launcher(-1)==ENOTSUP);assert(calls==2);
 puts("LIFECYCLE_REFERENCE_PASS one_use_matching_ticket_heap_lease_and_returned_exec_failure_cleanup physicalLoadExecNotExecuted=true");
}
'''
p=out/'exact-ticket-functions-reference.cpp';p.write_text(prefix+source+'\n'+test);commands=[]
for c,label in [([LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',HERE/'r3',HERE/'r3/store.cpp',p,'-o',out/'reference.exe'],'compile-exact-native-ticket-reference'),([out/'reference.exe'],'one_use_ticket_and_failed_process_replacement')]:
 c=list(map(str,c));r=subprocess.run(c,capture_output=True,text=True,timeout=180);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(label+' passed')
target.write_text(json.dumps(dict(schema=1,status='actual_native_ticket_function_bodies_host_passed_with_mock_process_replacement',source=bind(HERE/'r3/platform.cpp'),extractedReference=bind(p),outputDirectory=str(out),commands=commands,physicalLoadExecExecuted=False,physicalLifecycleCertified=False,scope='OS-call return handling and one-use data gate only; not proof of process replacement or firmware compatibility.'),indent=2)+'\n')
