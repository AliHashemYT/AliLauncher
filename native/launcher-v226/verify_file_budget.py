"""Execute the actual guarded native admission functions against OS result doubles."""
from common import ROOT,HERE,LLVM,bind
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess
target=ROOT/'artifacts/launcher-file-budget-reference-2.26-v4.json';assert not target.exists()
out=Path('G:/OrbisCraft-Builds/launcher-file-budget-reference-2.26')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
actual=HERE/'core/file_budget.cpp';t=actual.read_text()
def function(signature):
 a=t.index(signature);b=t.index('{',a);depth=1;i=b+1
 while depth:
  if t[i]=='{':depth+=1
  elif t[i]=='}':depth-=1
  i+=1
 return t[a:i]
prefix=r'''
#include <stdint.h>
#include <errno.h>
#include <assert.h>
#include <stdio.h>
struct Limit{uint64_t soft,hard;};
static constexpr uint64_t guard=0x894d697372736a21ULL;
static Limit current={64,4096};static int getCalls=0,sets=0,mode=0;
static int raw_getlimit(int resource,Limit*l){assert(resource==8);getCalls++;if(mode==1)return -1;if(mode==2)return 0;*l=current;if(mode==3)((uint64_t*)l)[2]=0;return 0;}
static int raw_setlimit(int resource,const Limit*l){assert(resource==8&&l->hard==current.hard&&l->soft<=l->hard);sets++;if(mode==4){errno=EPERM;return -1;}if(mode!=5)current=*l;return 0;}
'''
source=out/'actual-native-admission.cpp';source.write_text(prefix+function('static bool readLimit(')+'\n'+function('static int admit(')+r'''
int main(){Limit a={},b={};
 assert(admit(a,b)==0&&a.soft==64&&b.soft==1024&&b.hard==4096&&sets==1);
 current={2048,4096};sets=0;assert(admit(a,b)==0&&sets==0&&b.soft==2048);
 current={64,256};assert(admit(a,b)==0&&b.soft==256&&b.hard==256);
 for(int m:{1,2,3}){mode=m;sets=0;assert(admit(a,b)==EPROTO&&sets==0);}
 mode=0;current={4096,256};sets=0;assert(admit(a,b)==EPROTO&&sets==0);
 current={64,4096};mode=4;assert(admit(a,b)==EPERM&&current.soft==64);
 mode=5;assert(admit(a,b)==EPROTO&&current.soft==64);
 puts("FILE_BUDGET_REFERENCE_PASS nativeResource8=true canaries=true unwrittenRejected=true softOnly=true hardPreserved=true noReduction=true hardCap=true failureReadback=true physicalPS4=false");
}
'''.replace('for(int m:{1,2,3})','for(int m=1;m<=3;m++)'))
commands=[]
for command,label in [([LLVM/'clang++.exe','-O2','-std=c++17','-static',source,'-o',out/'reference.exe'],'compile'),([out/'reference.exe'],'execute')]:
 command=list(map(str,command));p=subprocess.run(command,capture_output=True,text=True,timeout=60);log=out/(label+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=command,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);print(label+' passed',flush=True)
target.write_text(json.dumps(dict(schema=1,nativeSource=bind(actual),reference=bind(source),commands=commands,physicalPs4Verified=False,actualPs4LimitMeasured=False,fdLeakEliminated=False),indent=2)+'\n');print(target)
