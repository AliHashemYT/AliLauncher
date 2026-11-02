"""Synthetic policy checks execute production counter/exit-gate bodies.

These deliberately injected observations are NOT game or hardware evidence.
The separate actual-game JNI reference never injects VideoOut observations.
"""
from datetime import datetime,timezone
from pathlib import Path
import importlib.util,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
spec=importlib.util.spec_from_file_location('mc_observer_binding',ROOT/'native/minecraft-launch-v1/prepare.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);binding=m.binding

def main():
    target=ROOT/'artifacts/minecraft-observation-policy-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/minecraft-observation-policy-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    header=out/'minecraft_inputs.h';header.write_text('#define MC_CONFIG_PATH "unused-negative-policy-fixture"\nstruct McInput{const char* path;unsigned long long bytes;const char* sha256;};\nstatic const McInput mc_inputs[]={{"unused",0,"0000000000000000000000000000000000000000000000000000000000000000"}};\n')
    source=out/'policy.cpp';source.write_text(r'''#include <assert.h>
#include <setjmp.h>
#include <thread>
#include <vector>
#include <stdio.h>
#include SESSION_SOURCE
static jmp_buf back;
extern "C" void ps4java_gpu_finish_from_vm(int){longjmp(back,1);}
static bool gate(int code){if(!setjmp(back))ps4java_mc_jvm_exit(code);return state.code==0;}
int main(){
unsigned checks=0;state=State{};
assert(ps4java_mc_trace_keep("window-video-submit",0)==1&&state.submitted==0);++checks;
state.invoked=1;unsigned kept=0;
for(unsigned n=1;n<=1000000;++n){int keep=ps4java_mc_trace_keep("window-video-submit",0);bool expected=n<=4||(n&(n-1))==0;assert(bool(keep)==expected);++checks;kept+=keep;}
assert(kept==21&&state.submitted==1000000);++checks;
assert(ps4java_mc_trace_keep("window-video-submit",5)&&state.video_errors==1);++checks;
state=State{};state.invoked=1;
std::vector<std::thread> workers;
for(int t=0;t<4;++t)workers.emplace_back([](){for(int n=0;n<25000;++n)ps4java_mc_trace_keep("window-video-acknowledged",0);});
for(auto& worker:workers)worker.join();assert(state.acknowledged==100000);++checks;
for(int phase=0;phase<=5;++phase)for(int error=0;error<=1;++error)for(int code:{-1,0,1}){
state=State{};state.phase=phase;state.phase_error=error;state.submitted=state.acknowledged=10;state.video_opened=state.video_closed=1;
assert(gate(code)==(phase==5&&!error&&code==0));++checks;}
for(int bad=0;bad<6;++bad){state=State{};state.phase=5;state.submitted=state.acknowledged=10;state.video_opened=state.video_closed=1;
switch(bad){case 0:state.submitted=state.acknowledged=4;break;case 1:state.acknowledged=9;break;case 2:state.video_opened=state.video_closed=0;break;case 3:state.video_closed=0;break;case 4:state.video_errors=1;break;case 5:state.submitted=11;break;}
assert(!gate(0));++checks;}
printf("OBSERVATION_POLICY checks=%u concurrentCalls=100000\n",checks);
}
'''.replace('SESSION_SOURCE',json.dumps(str(HERE/'session.cpp').replace('\\','/'))))
    jdk=ROOT/'.deps/jdk-17.0.16+8';llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';exe=out/'policy.exe'
    command=[llvm/'clang++.exe','-std=c++17','-O2','-static','-I',jdk/'include','-I',jdk/'include/win32','-I',out,'-I',ROOT/'native/minecraft-entry-probe-v2','-I',ROOT/'native/openjdk',source,'-o',exe]
    p=subprocess.run(list(map(str,command)),capture_output=True,text=True,timeout=90);(out/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,str(out/'compile.log')
    p=subprocess.run([str(exe)],capture_output=True,text=True,timeout=45);log=out/'run.log';log.write_text(p.stdout+p.stderr);assert p.returncode==0,str(log)
    assert 'checks=1000046 concurrentCalls=100000' in p.stdout,p.stdout
    result=dict(schema=1,status='production_trace_sampling_and_exit_gates_passed_synthetic_reference',outputDirectory=str(out),
        source=binding(HERE/'session.cpp'),test=binding(__file__),wrapper=binding(source),executable=binding(exe),log=binding(log),
        checks=1000046,concurrentObservationCalls=100000,observationsInjected=True,hardwareEvidence=False,gameExecuted=False,
        allFailuresRetained=True,incompleteVideoObservationsRejected=True,consoleTested=False,nativePlay=False)
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),checks=result['checks'])))

if __name__=='__main__':main()
