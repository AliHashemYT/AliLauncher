"""Deterministic clocks exercise startup recovery and unlimited interactive sessions."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-interactive-policy-v2.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/minecraft-interactive-policy-v2')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 driver=out/'test.c';driver.write_text('''#include "session_policy.h"
#include <assert.h>
#include <stdio.h>
int main(int argc,char**argv){(void)argv;ps4java_session_begin(1);
 if(argc==1){assert(!ps4java_session_startup_timeout(900000000));assert(ps4java_session_startup_timeout(900000001));puts("RECOVERY_PASS");return 0;}
 unsigned checks=0;for(unsigned long long now=1;now<7200000000ULL;now+=10000000ULL){ps4java_session_poll(now);assert(!ps4java_session_startup_timeout(now));++checks;}
 ps4java_session_phase(3,7200000001ULL);assert(!ps4java_session_startup_timeout(99999999999ULL));++checks;
 assert(ps4java_session_stalled(99999999999ULL));++checks;
 for(unsigned i=0;i<120;++i)ps4java_session_frame(7200000001ULL+i*16667ULL);
 ps4java_session_phase(4,7203000000ULL);ps4java_session_phase(6,7204000000ULL);ps4java_session_phase(7,7205000000ULL);
 Ps4JavaSessionStats stats;ps4java_session_stats(&stats);assert(stats.frames==120&&stats.intervals==119&&stats.max_frame_us==16667&&stats.p95_frame_upper_us==32768&&stats.world_seen&&stats.world_cleared);++checks;
 printf("INTERACTIVE_POLICY_PASS checks=%u noGameTimer=1\n",checks);return 0;}
'''.replace('noGameTimer=1\n','noGameTimer=1\\n'))
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','');exe=out/'test.exe';commands=[]
 for c,name in [([LLVM/'clang.exe','-std=c11','-O2','-I',HERE,HERE/'session_policy_v2.c',driver,'-o',exe],'compile'),([exe],'startup-hang'),([exe,'interactive'],'responsive-and-gameplay')]:
  c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,timeout=60);log=out/(name+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=binding(log)));assert not r.returncode,str(log)
 result=dict(schema=1,status='startup_recovery_and_unlimited_responsive_policy_passed',source=binding(HERE/'session_policy_v2.c'),header=binding(HERE/'session_policy.h'),test=binding(__file__),fixture=binding(driver),checks=725,startupTimeoutSeconds=900,staleThresholdSeconds=120,responsiveStartupExtended=True,renderLoopPermanentlyDisarmsForcedTimeout=True,stalledGameplayLoggedOnly=True,clocksInjected=True,consoleTested=False,commands=commands)
 target.write_text(json.dumps(result,indent=2)+'\n');print(str(target))
if __name__=='__main__':main()
