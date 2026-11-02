"""Exercise the exact Orbis no-follow adapter with kernel-directory-shape replies."""
from pathlib import Path
from datetime import datetime,timezone
import subprocess,json
from common import ROOT,HERE,LLVM,bind
target=ROOT/'artifacts/native-launcher-nofollow-reference-1.85-v1.json';assert not target.exists()
out=Path('H:/PS4-Java-Builds/native-launcher-nofollow-reference-1.85')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
t=r'''
#include <string>
#include <string.h>
#include <errno.h>
#include <assert.h>
#include <stdio.h>
#define LC_DIRENT_REFERENCE 1
#define DT_LNK 10
#define DT_REG 8
#define DT_DIR 4
#define S_IFLNK 0120000
struct stat{unsigned st_mode;};
struct dirent{unsigned char d_type;char d_name[256];};
struct DIR{};static DIR directory;static dirent entry;static bool used;static int statCalls;
static DIR*opendir(const char*){used=false;return &directory;}
static dirent*readdir(DIR*){if(used)return nullptr;used=true;return &entry;}
static int closedir(DIR*){return 0;}
static int stat(const char*,struct stat*out){++statCalls;out->st_mode=0100644;return 0;}
#include "nofollow.h"
int main(){
 struct stat result={};strcpy(entry.d_name,"file");entry.d_type=DT_LNK;
 assert(!lc_orbis_lstat("/owned/file",&result)&&result.st_mode==S_IFLNK&&statCalls==0);
 entry.d_type=DT_REG;assert(!lc_orbis_lstat("/owned/file",&result)&&statCalls==1);
 entry.d_type=DT_DIR;assert(!lc_orbis_lstat("/owned/file",&result)&&statCalls==2);
 entry.d_type=0;assert(lc_orbis_lstat("/owned/file",&result)==-1&&errno==ENOTSUP&&statCalls==2);
 entry.d_type=DT_REG;assert(lc_orbis_lstat("/owned/missing",&result)==-1&&errno==ENOENT);
 assert(lc_orbis_lstat("../escape",&result)==-1);
 puts("NOFOLLOW_REFERENCE_PASS link_never_reaches_following_stat_unknown_type_fails_closed_regular_directory_and_missing=true physicalGetdentsNotExecuted=true");
}
'''
p=out/'nofollow-reference.cpp';p.write_text(t);commands=[]
for c,label in [([LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',HERE/'r4',p,'-o',out/'reference.exe'],'compile-exact-nofollow-adapter'),([out/'reference.exe'],'link_and_unknown_directory_type_checks')]:
 c=list(map(str,c));r=subprocess.run(c,capture_output=True,text=True,timeout=120);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(label+' passed')
target.write_text(json.dumps(dict(schema=1,status='target_scoped_nofollow_adapter_rejects_links_and_unknown_entry_type_on_host',source=bind(HERE/'r4/nofollow.h'),outputDirectory=str(out),commands=commands,physicalFilesystemValidated=False,scope='Exact native adapter with controlled directory replies; no changed global game libc functions.'),indent=2)+'\n')
