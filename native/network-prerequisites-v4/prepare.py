"""Prepare the selected-router application DNS candidate, preserving all ancestors."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;OLD=ROOT/'native/network-prerequisites-v3'
def binding(p):
    p=Path(p).resolve();b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def once(t,a,b):assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
def put(p,t):
    p=Path(p);assert not p.exists(),str(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(t if isinstance(t,bytes) else t.encode('utf-8'))
def current(t):return t.replace('1.50','1.51').replace('v150','v151')
def lineage(t):return current(t).replace('1.49','1.50').replace('v149','v150')
for name in ('random_device.hpp','native_net.hpp','NetworkPrerequisitesProbe.java'):put(HERE/name,(OLD/name).read_bytes())
text=(OLD/'session.cpp').read_text()
text=once(text,'#include "native_net.hpp"','#include "native_net.hpp"\n#include "../dns-policy-v1/app_dns.h"')
text=once(text,'Ps4NetSetup net;','Ps4NetSetup net;Ps4ApplicationDnsReport policy={};')
text=once(text,'    jclass cls=env->FindClass("NetworkPrerequisitesProbe");','''    if(stage)stage("Application DNS configuration begin");
    int policy_code=ps4java_dns_configure("192.168.1.1",nullptr,stage);
    if(stage){char line[96];snprintf(line,sizeof(line),"Application DNS configuration code %d",policy_code);stage(line);}
    jclass cls=env->FindClass("NetworkPrerequisitesProbe");''')
text=once(text,'if(!ps4java_net_acquire(state.net,stage)){','if(!policy_code&&!ps4java_net_acquire(state.net,stage)){')
text=once(text,'    state.code=state.device.code', '''    ps4java_dns_report(&state.policy);
    if(stage){char line[160];snprintf(line,sizeof(line),"Application DNS summary code %d active %d override %d real %d gai %d returned %d success %d",state.policy.code,state.policy.override_active,state.policy.override_calls,state.policy.real_calls,state.policy.gai_calls,state.policy.gai_returned,state.policy.gai_successes);stage(line);}
    state.code=state.policy.code||!state.policy.configured||state.policy.override_active!=1||state.policy.override_calls<1||state.policy.gai_successes<1||state.device.code''')
text=once(text,'    const auto& v=state.device;', '''    const auto& p=state.policy;
    fprintf(file,",\\\"applicationDns\\\":{\\\"code\\\":%d,\\\"configured\\\":%s,\\\"overrideActive\\\":%d,\\\"wrapperCalls\\\":%d,\\\"overrideCalls\\\":%d,\\\"realCalls\\\":%d,\\\"gaiCalls\\\":%d,\\\"gaiReturned\\\":%d,\\\"gaiSuccesses\\\":%d,\\\"lastGaiCode\\\":%d,\\\"lastGaiErrno\\\":%d,\\\"primary\\\":\\\"%s\\\",\\\"secondary\\\":\\\"%s\\\"}",p.code,p.configured?"true":"false",p.override_active,p.wrapper_calls,p.override_calls,p.real_calls,p.gai_calls,p.gai_returned,p.gai_successes,p.last_gai_code,p.last_gai_errno,p.primary,p.secondary);
    const auto& v=state.device;''')
put(HERE/'session.cpp',text)
put(HERE/'source-delta.json',json.dumps(dict(schema=1,previous=binding(OLD/'session.cpp'),current=binding(HERE/'session.cpp'),nativeSetup=binding(HERE/'native_net.hpp'),randomDeviceUnchanged=True,nativeNetSetupUnchanged=True,upstreamResolverChanged=False,javaFixtureChanged=False,newFirmwareApis=[],globalNetTermCalled=False,consoleSystemDnsChanged=False,selectedDnsServers=['192.168.1.1'],dnsPolicySource=binding(ROOT/'native/dns-policy-v1/app_dns.cpp'),dnsPolicyHeader=binding(ROOT/'native/dns-policy-v1/app_dns.h'),dnsPolicyReference=binding(ROOT/'artifacts/application-dns-policy-reference-v1.json'),routerObservation=binding(ROOT/'artifacts/router-dns-reference-v1.json'),wrapOptions=['-Wl,--wrap=sceNetGetDnsInfo','-Wl,--wrap=getaddrinfo'],inputs=[binding(__file__)]),indent=2)+'\n')
ref=(OLD/'build-reference.py').read_text().replace('network-prerequisites-reference-v3','network-prerequisites-reference-v4')
ref=once(ref,"previous_path=ROOT/'artifacts/network-prerequisites-reference-v2.json'","previous_path=ROOT/'artifacts/network-prerequisites-reference-v3.json'")
ref=once(ref,"    bind(HERE/'native_net.hpp');bind(HERE/'source-delta.json')", "    bind(HERE/'native_net.hpp');bind(HERE/'source-delta.json')\n    for p in (ROOT/'native/dns-policy-v1/app_dns.cpp',ROOT/'native/dns-policy-v1/app_dns.h',ROOT/'native/dns-policy-v1/host/netdb.h',ROOT/'artifacts/application-dns-policy-reference-v1.json',ROOT/'artifacts/router-dns-reference-v1.json'):bind(p)")
ref=once(ref,'#include <orbis/Sysmodule.h>','#include <orbis/Sysmodule.h>\n#include <netdb.h>\n#include "app_dns.h"')
ref=once(ref,'static int net_inits=0,net_pools=0,net_releases=0,net_modules=0;', '''static int net_inits=0,net_pools=0,net_releases=0,net_modules=0;
extern "C" int32_t __wrap_sceNetGetDnsInfo(OrbisNetDnsInfo*,int32_t);
extern "C" int __wrap_getaddrinfo(const char*,const char*,const addrinfo*,addrinfo**);
extern "C" int32_t __real_sceNetGetDnsInfo(OrbisNetDnsInfo*,int32_t){abort();}
extern "C" int __real_getaddrinfo(const char* name,const char*,const addrinfo*,addrinfo**){
 if(strcmp(name,"piston-meta.mojang.com"))abort();
 OrbisNetDnsInfo info={};if(__wrap_sceNetGetDnsInfo(&info,0)!=1)abort();
 const unsigned char expected[4]={192,168,1,1};if(memcmp(&info.primary_dns,expected,4))abort();return 0;}
''')
ref=once(ref,'static void stage(const char* name){++stages;printf("NETWORK_STAGE %s\\n",name);}', 'static void stage(const char* name){++stages;printf("NETWORK_STAGE %s\\n",name);if(!strcmp(name,"Java DNS invoke")&&__wrap_getaddrinfo("piston-meta.mojang.com",nullptr,nullptr,nullptr))abort();}')
ref=once(ref,"'-I',sdk_headers,'-include',shim,HERE/'session.cpp',wrapper", "'-I',sdk_headers,'-I',ROOT/'native/dns-policy-v1','-I',ROOT/'native/dns-policy-v1/host','-include',shim,HERE/'session.cpp',ROOT/'native/dns-policy-v1/app_dns.cpp',wrapper")
ref=once(ref,"nativeNetworkStartupInjected=True,", "nativeNetworkStartupInjected=True,dnsPolicySource=bind(ROOT/'native/dns-policy-v1/app_dns.cpp'),dnsPolicyHeader=bind(ROOT/'native/dns-policy-v1/app_dns.h'),dnsPolicyReference=bind(ROOT/'artifacts/application-dns-policy-reference-v1.json'),routerObservation=bind(ROOT/'artifacts/router-dns-reference-v1.json'),selectedDnsServers=['192.168.1.1'],hostTargetDnsCallsInjected=True,hostRealDnsUsesTargetPolicy=False,consoleSystemDnsChanged=False,")
put(HERE/'build-reference.py',ref)
build=lineage((OLD/'build-session.py').read_text()).replace('network-prerequisites-reference-v3','network-prerequisites-reference-v4')
build=once(build,"rejection=read('network-prerequisites-1.50-crash-observation.json')","rejection=read('gpu-window-console-1.50-partial.json')")
a="    assert rejection['buildId']==old['buildId'] and rejection['userReportedCrash'] and rejection['runs'] and all(run['lastTraceRecord']=={'javaStage':'Native SceNet initialization begin'} for run in rejection['runs']) and not rejection['fullCombinedSuccess']"
b="    assert rejection['buildId']==old['buildId'] and rejection['cleanExitUserConfirmed'] and not rejection['userReportedCrash'] and rejection['rawSummary']['networkPrerequisites']['dns']['exceptionType']=='java.net.UnknownHostException' and rejection['rawSummary']['networkPrerequisites']['nativePrng']['result']==12 and not rejection['fullCombinedSuccess']"
build=once(build,a,b)
anchor="    elf=out/'gpu-initialized-network.elf';replacements[old['executable']['path']]=str(elf)"
build=once(build,anchor,"    dns_obj=out/'application_dns.o';dns_source=ROOT/'native/dns-policy-v1/app_dns.cpp';dns_header=ROOT/'native/dns-policy-v1/app_dns.h';bind(dns_source);bind(dns_header)\n    cmd,unused=compile_command(old['bootstrapSource']['path'],dns_source,dns_obj);run(cmd,'compile-application-dns');bind(dns_obj)\n"+anchor)
build=once(build,"    run(link,'strict-initialized-network-link');bind(elf)","    link.insert(link.index(str(network_obj))+1,str(dns_obj));link+=['-Wl,--wrap=sceNetGetDnsInfo','-Wl,--wrap=getaddrinfo']\n    run(link,'strict-initialized-network-link');bind(elf)")
build=once(build,"dict(sources=sources,componentDelta=ref['sourceDelta'])","dict(sources=sources,componentDelta=ref['sourceDelta'],applicationDns=dict(source=bind(dns_source),header=bind(dns_header),object=bind(dns_obj),selectedServers=['192.168.1.1'],wrapOptions=['-Wl,--wrap=sceNetGetDnsInfo','-Wl,--wrap=getaddrinfo']))")
build=once(build,"sessionObjects=[bind(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']],","sessionObjects=[bind(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']]+[bind(dns_obj)],")
build=build.replace('Loads the public SceNet module, initializes SceNet','Uses the user-selected192.168.1.1 router for application-only DNS through the unchanged SDK resolver, retains public SceNet module loading and initializes SceNet')
put(HERE/'build-session.py',build)

oldtools=ROOT/'native/gpu/window-delivery-v150';newtools=ROOT/'native/gpu/window-delivery-v151'
for folder in ('native/gpu/audio-v150','native/gpu/elf-fast-v150'):
    for p in (ROOT/folder).glob('*.py'):put(ROOT/folder.replace('v150','v151')/p.name,current(p.read_text()))
for name in ('package.py','stage.py','record.py','schema-reference.py'):
    text=current((oldtools/name).read_text())
    if name=='package.py':text=once(text,"for folder in ('native/network-prerequisites-v3'","for folder in ('native/network-prerequisites-v4','native/dns-policy-v1','native/network-prerequisites-v3'")
    if name=='stage.py':text=text.replace('freeze_149.py','freeze_150.py').replace('ancestor149','ancestor150')
    if name=='schema-reference.py':text=text.replace('network-prerequisites-reference-v3.json','network-prerequisites-reference-v4.json')
    if name=='record.py':
        extra='''
_before_application_dns_summary=network_summary
def network_summary(value):
    require(type(value) is dict and 'applicationDns' in value,'Missing application DNS')
    previous=dict(value);policy=previous.pop('applicationDns');result=_before_application_dns_summary(previous)
    fields={'code','configured','overrideActive','wrapperCalls','overrideCalls','realCalls','gaiCalls','gaiReturned','gaiSuccesses','lastGaiCode','lastGaiErrno','primary','secondary'}
    require(type(policy) is dict and set(policy)==fields,'Application DNS fields')
    for key in fields-{'configured','primary','secondary'}:require(native.number(policy[key],-2**31,2**31-1),'Application DNS integer '+key)
    require(type(policy['configured']) is bool and type(policy['primary']) is str and type(policy['secondary']) is str and len(policy['primary'])<=15 and len(policy['secondary'])<=15,'Application DNS scalar fields')
    result['applicationDns']=policy;return result

_before_application_dns_validation=validate_network_success
def validate_network_success(row,operations):
    _before_application_dns_validation(row,operations)
    p=network_summary(row['networkPrerequisites'])['applicationDns']
    require(p['code']==0 and p['configured'] and p['overrideActive']==1 and p['primary']=='192.168.1.1' and p['secondary']=='','Selected application DNS was not configured')
    require(p['wrapperCalls']==p['overrideCalls']>=1 and p['realCalls']==0 and p['gaiCalls']==p['gaiReturned']>=1 and 1<=p['gaiSuccesses']<=p['gaiCalls'],'Application DNS did not serve real resolver calls')
    names=['Application DNS configuration begin','Application DNS configuration code 0','Native SceNet module load begin','Java DNS invoke','Java DNS returned','Application DNS summary code 0 active 1 override %d real 0 gai %d returned %d success %d'%(p['overrideCalls'],p['gaiCalls'],p['gaiReturned'],p['gaiSuccesses']),'Java NETWORK prerequisites end']
    positions=[]
    for name in names:
        found=[i for i,event in enumerate(operations) if event.get('javaStage')==name];require(len(found)==1,'Missing/repeated application DNS stage '+name);positions.append(found[0])
    require(positions==sorted(positions),'Application DNS stage order')
    begins=[i for i,event in enumerate(operations) if event.get('javaStage')=='Application getaddrinfo begin'];ends=[]
    for i,event in enumerate(operations):
        match=re.fullmatch(r'Application getaddrinfo returned code (-?[0-9]+) errno ([0-9]+)',event.get('javaStage',''))
        if match:ends.append((i,int(match[1]),int(match[2])))
    require(len(begins)==len(ends)==p['gaiCalls'] and all(positions[3]<a<b<positions[4] for a,(b,code,err) in zip(begins,ends)),'Application getaddrinfo invocation order/count')
    require(sum(code==0 for i,code,err in ends)==p['gaiSuccesses'] and (ends[-1][1],ends[-1][2])==(p['lastGaiCode'],p['lastGaiErrno']),'Application getaddrinfo results mismatch')

'''
        text=once(text,"if __name__ == '__main__':\n    raise SystemExit(main())",extra+"if __name__ == '__main__':\n    raise SystemExit(main())")
    put(newtools/name,text)
put(newtools/'freeze_150.py',lineage((oldtools/'freeze_149.py').read_text()))
put(newtools/'test-freeze-150.py',lineage((oldtools/'test-freeze-149.py').read_text()).replace('freeze_149.py','freeze_150.py').replace('ancestor149','ancestor150'))
put(ROOT/'native/gpu/stb-runtime-v151/test-session-link.py',current((ROOT/'native/gpu/stb-runtime-v150/test-session-link.py').read_text()))
for name in ('capture.py','capture-vm-error.py','record-partial.py','record-delivery.py','record-success.py'):
    text=current((ROOT/'native/network-evidence-v150'/name).read_text())
    if name=='record-success.py':text=once(text,'dnsLookupVerifiedOnPs4=True,',"applicationDnsRouter='192.168.1.1',consoleSystemDnsChanged=False,dnsLookupVerifiedOnPs4=True,")
    put(ROOT/'native/network-evidence-v151'/name,text)
print('Prepared separate application-only DNS session and1.51 tools; parser reference and gate follow.')
