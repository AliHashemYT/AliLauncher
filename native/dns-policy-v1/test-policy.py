"""Compile the production policy against typed SDK Net headers; inject OS calls."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
    p=Path(p).resolve();b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def main():
    target=ROOT/'artifacts/application-dns-policy-reference-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/application-dns-policy-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs=[binding(__file__),binding(HERE/'app_dns.cpp'),binding(HERE/'app_dns.h'),binding(HERE/'host/netdb.h')];headers=out/'sdk'
    for name in ('orbis/Net.h','orbis/_types/net.h'):
        source=ROOT/'.deps/openorbis-0.5.4/include'/name;inputs.append(binding(source));p=headers/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(source.read_bytes());inputs.append(binding(p))
    test=out/'test.cpp';test.write_text(r'''#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <netdb.h>
#include <orbis/Net.h>
#include "app_dns.h"
extern "C" int32_t __wrap_sceNetGetDnsInfo(OrbisNetDnsInfo*,int32_t);
extern "C" int __wrap_getaddrinfo(const char*,const char*,const addrinfo*,addrinfo**);
static int real_dns=0,real_gai=0,stages=0;
static void check(bool x){if(!x)abort();}
static void stage(const char* text){check(strstr(text,"password")==nullptr);++stages;errno=EINTR;}
extern "C" int32_t __real_sceNetGetDnsInfo(OrbisNetDnsInfo* out,int32_t flags){++real_dns;check(flags==0||flags==7);if(out){memset(out,0,sizeof(*out));unsigned char address[4]={8,8,8,8};memcpy(&out->primary_dns,address,4);}return 1;}
extern "C" int __real_getaddrinfo(const char* node,const char* service,const addrinfo* hints,addrinfo** result){++real_gai;check(service==nullptr&&hints==nullptr&&result==nullptr);check(!strcmp(node,"ok")||!strcmp(node,"error"));errno=EIO;return !strcmp(node,"ok")?0:EAI_SYSTEM;}
int main(int argc,char** argv){check(argc==2);int mode=atoi(argv[1]);
 const char* bad[]={"","localhost","127.0.0.1","127.1.2.3","0.0.0.0","224.0.0.1","255.255.255.255","256.1.1.1","1.2.3","1.2.3.4.5","192.168.001.1"," 192.168.1.1","192.168.1.1 ","1..2.3","1.2.3.-1","1.2.3.4\n"};
 char unterminated[16];memset(unterminated,'1',sizeof(unterminated));
 const char* primary=mode==0?nullptr:mode>=10&&mode<26?bad[mode-10]:mode==26?unterminated:"192.168.1.1";
 const char* secondary=mode==2?"1.1.1.1":mode==3?"192.168.1.1":mode==4?"0.0.0.0":nullptr;
 if(mode==5){primary=nullptr;secondary="1.1.1.1";}
 int code=ps4java_dns_configure(primary,secondary,stage);bool valid=mode<=2||mode==6;
 check((code==0)==valid);check(ps4java_dns_configure("8.8.8.8",nullptr,stage)==EALREADY);
 struct {unsigned before;OrbisNetDnsInfo info;unsigned after;} guard={0x12345678,{},0x87654321};
 int n=__wrap_sceNetGetDnsInfo(&guard.info,0);check(guard.before==0x12345678&&guard.after==0x87654321);
 if(!valid){check(n<0&&real_dns==0);Ps4ApplicationDnsReport r;ps4java_dns_report(&r);check(r.configured&&r.code!=0&&r.override_active==0);}
 else if(!mode){check(n==1&&real_dns==1);}
 else {
  check(n==(mode==2?2:1));const unsigned char bytes[4]={192,168,1,1};check(!memcmp(&guard.info.primary_dns,bytes,4));
  const unsigned char secondary_bytes[4]={1,1,1,1},zero[4]={};check(!memcmp(&guard.info.secondary_dns,mode==2?secondary_bytes:zero,4));
  check(__wrap_sceNetGetDnsInfo(nullptr,0)==-1&&errno==EINVAL);check(__wrap_sceNetGetDnsInfo(&guard.info,7)==1&&real_dns==1);
 }
 check(__wrap_getaddrinfo("ok",nullptr,nullptr,nullptr)==0&&errno==EIO);
 check(__wrap_getaddrinfo("error",nullptr,nullptr,nullptr)==EAI_SYSTEM&&errno==EIO);
 Ps4ApplicationDnsReport r;ps4java_dns_report(&r);check(r.gai_calls==r.gai_returned&&r.gai_calls==2&&r.gai_successes==1&&r.last_gai_code==EAI_SYSTEM&&r.last_gai_errno==EIO&&real_gai==2&&stages==4);
 check(r.wrapper_calls==(valid&&mode?3:1));check(r.override_calls==(valid&&mode?1:0));
 printf("POLICY_CASE_PASS %d\n",mode);}
''');inputs.append(binding(test));exe=out/'policy-test.exe';cmd=list(map(str,[LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',HERE/'host','-I',headers,'-I',HERE,HERE/'app_dns.cpp',test,'-o',exe]));env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    p=subprocess.run(cmd,env=env,capture_output=True,text=True,timeout=90);log=out/'compile.log';log.write_text(p.stdout+p.stderr);assert p.returncode==0,str(log);inputs.extend([binding(log),binding(exe),binding(cmd[0])]);cases=[]
    for mode in [0,1,2,3,4,5,6,*range(10,27)]:
        p=subprocess.run([str(exe),str(mode)],env=env,capture_output=True,text=True,timeout=10);assert p.returncode==0,(mode,p.returncode,p.stderr);assert p.stdout.strip()=='POLICY_CASE_PASS '+str(mode);cases.append(mode)
    for row in inputs:assert binding(row['path'])==row
    value=dict(schema=1,status='passed_compiled_application_dns_policy_control_flow',caseCount=len(cases),cases=cases,command=cmd,source=binding(HERE/'app_dns.cpp'),header=binding(HERE/'app_dns.h'),hostNetdb=binding(HERE/'host/netdb.h'),strictIpv4AndCanaries=True,systemModeAndUnknownFlagsForwarded=True,invalidExplicitPolicyFailsClosed=True,singleConfigurationEnforced=True,gaiReturnAndErrnoPreserved=True,dnsTransportReimplemented=False,systemSettingsWritten=False,hostFirmwareCallsInjected=True,consoleTested=False,nativePlay=False,inputs=inputs,scope='Actual production parser/wrappers with typed SDK structures and controlled firmware/addrinfo responses. Host declarations are injection-only, not target ABI or console DNS evidence.')
    target.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(status=value['status'],cases=value['caseCount'],report=str(target))))
if __name__=='__main__':main()
