"""Execute the old failing option setup and actual replacement with getcwd unsupported."""
from common import ROOT,HERE,LLVM,bind
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess
buildPath=ROOT/'artifacts/native-launcher-build-2.11-v2.json';b=json.loads(buildPath.read_text())
old=json.loads((ROOT/'artifacts/native-launcher-build-1.92-v5.json').read_text());before=(Path(old['outputDirectory'])/'zero_bootstrap_gpu.cpp').read_text();after=(Path(b['outputDirectory'])/'zero_bootstrap_gpu.cpp').read_text()
oldLine=next(x.strip()for x in before.splitlines()if 'char actual_cwd[4096]'in x)
newLine=next(x.strip()for x in after.splitlines()if 'char cwd_option[512]'in x)
assert 'getcwd('not in after and 'chdir('not in after and '-Dsun.nio.fs.chdirAllowed=true'in after
assert 'orbiscraft_java_directory(),"PS4JavaTest"'in after
platform=(HERE/'core/platform.cpp').read_text();assert 'chdir('not in platform and 'orbiscraft_directory_select(selected.id)'in platform
out=Path('G:/OrbisCraft-Builds/launcher-directory-reference-2.11')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
source=out/'actual-options-reference.cpp'
source.write_text(r'''#include <stdio.h>
#include <string.h>
#include <errno.h>
#include <assert.h>
#include <string>
#include "directory_policy.h"
static int getCalls=0;
static char* unsupported_getcwd(char*,size_t){getCalls++;errno=78;return nullptr;}
static void mark(const char*){}
struct Report{int code=0;};
static int oldOptions(){Report report;auto*r=&report;
'''+oldLine.replace('getcwd(','unsupported_getcwd(')+r'''
return r->code;}
static std::string newOptions(){Report report;auto*r=&report;
'''+newLine.replace('return r->code=EOVERFLOW','return "OVERFLOW"')+r'''
return cwd_option;}
int main(){
 assert(oldOptions()==78&&getCalls==1);
 assert(!strcmp(orbiscraft_java_directory(),"/data/ps4java/launcher/v1"));
 assert(newOptions()=="-Duser.dir=/data/ps4java/launcher/v1"&&getCalls==1);
 const char*bad[]={nullptr,"","i-","../bad","i-../bad","i-a/b","i-evil\\path","i-a:b","i-UPPER","i-""aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"};
 for(const char*s:bad){assert(orbiscraft_directory_select(s)==EINVAL);assert(!strcmp(orbiscraft_java_directory(),"/data/ps4java/launcher/v1"));}
 assert(!orbiscraft_directory_select("i-reference-1"));
 assert(newOptions()=="-Duser.dir=/data/ps4java/launcher/v1/instances/i-reference-1/game"&&getCalls==1);
 assert(!orbiscraft_directory_select("i-reference-1"));assert(orbiscraft_directory_select("i-other")==EBUSY);
 assert(newOptions()=="-Duser.dir=/data/ps4java/launcher/v1/instances/i-reference-1/game");
 puts("DIRECTORY_REFERENCE_PASS oldStubError78=true newUnsupportedCwdIndependent=true absoluteExplicitJavaPolicy=true invalidIdRejected=true oneInstancePerProcess=true physicalPS4=false");
}
''')
commands=[]
for c,label in [([LLVM/'clang++.exe','-O2','-std=c++17','-static','-I',HERE/'core',source,HERE/'core/directory_policy.cpp','-o',out/'reference.exe'],'compile'),([out/'reference.exe'],'execute')]:
 c=list(map(str,c));p=subprocess.run(c,capture_output=True,text=True,timeout=60);log=out/(label+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);print(label+' passed',flush=True)
target=ROOT/'artifacts/launcher-directory-reference-2.11-v2.json';assert not target.exists()
target.write_text(json.dumps(dict(schema=1,status='actual_old_78_reproduced_new_policy_pass_with_unsupported_getcwd',build=bind(buildPath),physicalFailure=bind(ROOT/'artifacts/native-launcher-1.92-outcome-v1.json'),nativeSource=bind(HERE/'core/directory_policy.cpp'),bootstrap=bind(Path(b['outputDirectory'])/'zero_bootstrap_gpu.cpp'),fixture=bind(source),commands=commands,physicalPs4Verified=False,nativeChdirSuccessClaimed=False,javaIoRelativeNativeOperationsNotUniversallyPorted=True),indent=2)+'\n');print(target)
