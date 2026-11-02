"""Create a separate module-loaded network candidate; never edit completed inputs."""
from pathlib import Path
import ast, hashlib, json
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
OLD=ROOT/'native/network-prerequisites-v2'

def binding(p):
    p=Path(p).resolve();b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def once(t,a,b):
    assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
def put(p,t):
    p=Path(p);assert not p.exists(),str(p);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(t if isinstance(t,bytes) else t.encode('utf-8'));return binding(p)
def current(t):return t.replace('1.49','1.50').replace('v149','v150')
def lineage(t):return current(t).replace('1.48','1.49').replace('v148','v149')

net=(OLD/'native_net.hpp').read_text()
net=once(net,'#include <orbis/Net.h>','#include <orbis/Net.h>\n#include <orbis/Sysmodule.h>')
net=once(net,'    int code=ECANCELED, init_code=ECANCELED, pool_id=-1;',
    '    int code=ECANCELED, module_code=ECANCELED, init_code=ECANCELED, pool_id=-1;\n    bool module_invoked=false, module_returned=false;')
net=once(net,'    if(value.init_invoked)return EINVAL;', '''    if(value.module_invoked)return EINVAL;
    if(stage)stage("Native SceNet module load begin");
    value.module_invoked=true;
    value.module_code=static_cast<int32_t>(sceSysmoduleLoadModuleInternal(ORBIS_SYSMODULE_INTERNAL_NET));
    value.module_returned=true;
    ps4java_net_code(stage,"Native SceNet module load code",value.module_code);
    // Import stubs alone do not initialize this firmware service. Preserve all
    // nonzero results and never enter Net/DNS after a failed module load.
    if(value.module_code)return value.code=EIO;''')
put(HERE/'native_net.hpp',net)
session=(OLD/'session.cpp').read_text()
session=once(session,'\\"nativeNet\\":{\\"code\\":%d,\\"initCode\\":%d',
    '\\"nativeNet\\":{\\"code\\":%d,\\"moduleCode\\":%d,\\"moduleLoadInvoked\\":%s,\\"moduleLoadReturned\\":%s,\\"initCode\\":%d')
session=once(session,'n.code,n.init_code,n.pool_id,',
    'n.code,n.module_code,n.module_invoked?"true":"false",n.module_returned?"true":"false",n.init_code,n.pool_id,')
put(HERE/'session.cpp',session)
put(HERE/'random_device.hpp',(OLD/'random_device.hpp').read_bytes())
put(HERE/'NetworkPrerequisitesProbe.java',(OLD/'NetworkPrerequisitesProbe.java').read_bytes())
put(HERE/'source-delta.json',json.dumps(dict(schema=1,previous=binding(OLD/'session.cpp'),current=binding(HERE/'session.cpp'),
    nativeSetup=binding(HERE/'native_net.hpp'),previousNativeSetup=binding(OLD/'native_net.hpp'),
    randomDeviceUnchanged=True,upstreamResolverChanged=False,javaFixtureChanged=False,
    newFirmwareApis=['sceSysmoduleLoadModuleInternal'],newUndefinedImports=[],moduleId=0x8000001c,
    firmwarePoolBytes=262144,nonzeroInitCodeAccepted=False,nonzeroModuleCodeAccepted=False,
    poolDestroySdkReturnType='void',globalNetTermCalled=False,crashCauseProvenOnHardware=False,
    inputs=[binding(__file__)]),indent=2)+'\n')

ref=(OLD/'build-reference-v2.py').read_text().replace('network-prerequisites-reference-v2','network-prerequisites-reference-v3')
ref=once(ref,"    bind(HERE/'build-reference.py');bind(ROOT/'artifacts/network-setup-host-wrapper-failed-v2.json')\n",'')
ref=once(ref,"previous_path=ROOT/'artifacts/network-prerequisites-reference-v1.json'","previous_path=ROOT/'artifacts/network-prerequisites-reference-v2.json'")
ref=once(ref,"('orbis/Net.h','orbis/_types/net.h')","('orbis/Net.h','orbis/_types/net.h','orbis/Sysmodule.h','orbis/_types/sysmodule.h')")
ref=once(ref,'#include <orbis/Net.h>','#include <orbis/Net.h>\n#include <orbis/Sysmodule.h>')
ref=once(ref,'static int net_inits=0,net_pools=0,net_releases=0;', '''static int net_inits=0,net_pools=0,net_releases=0,net_modules=0;
extern "C" uint32_t sceSysmoduleLoadModuleInternal(enum OrbisSysModuleInternal id){
 if(id!=ORBIS_SYSMODULE_INTERNAL_NET||net_modules||net_inits||net_pools)abort();
 ++net_modules;return mode==15?static_cast<uint32_t>(-9876):mode==16?1U:0U;}
''')
ref=once(ref,'extern "C" int32_t sceNetInit(){++net_inits;',
    'extern "C" int32_t sceNetInit(){if(net_modules!=1||mode==15||mode==16)abort();++net_inits;')
anchor="    for case in cases:\n        n=case['result']['networkPrerequisites']['nativeNet']"
ref=once(ref,anchor,"""    for mode in (15,16):
        case=execute('native-module-'+str(mode),controlled,mode);v=case['result']['networkPrerequisites'];n=v['nativeNet']
        assert n['moduleLoadInvoked'] and n['moduleLoadReturned'] and n['moduleCode']==(-9876 if mode==15 else 1)
        assert n['code']!=0 and not n['initInvoked'] and not n['initReturned'] and not n['poolCreateInvoked'] and not n['poolReleaseIssued'] and not v['dns']['invoked']
        assert v['nativePrng']['returned'] and v['nativePrng']['result']==12
        cases.append(case)
"""+anchor)
ref=once(ref,"('missing-class','native-setup-10','native-setup-11','native-setup-13'):","('missing-class','native-setup-10','native-setup-11','native-setup-13','native-module-15','native-module-16'):")
ref=once(ref,"nativeNetworkStartupInjected=True,","nativeNetworkStartupInjected=True,nativeNetworkModuleLoadInjected=True,moduleId=0x8000001c,nonzeroModulePreventsNetAndDns=True,")
put(HERE/'build-reference.py',ref)

build=lineage((OLD/'build-session.py').read_text()).replace('network-prerequisites-reference-v2','network-prerequisites-reference-v3')
build=once(build,"{'javaStage':'Java DNS invoke'}","{'javaStage':'Native SceNet initialization begin'}")
build=once(build,"ref['caseCount']==19","ref['caseCount']==21 and ref['nonzeroModulePreventsNetAndDns']")
build=build.replace('explicit SceNet setup','explicit SceNet module load and setup').replace('Initializes SceNet and a262144-byte pool','Loads the public SceNet module, initializes SceNet and a262144-byte pool')
put(HERE/'build-session.py',build)
audit=lineage((OLD/'audit-final.py').read_text())
audit=once(audit,"added==['sceNetInit','sceNetPoolCreate','sceNetPoolDestroy']","added==[]")
audit=once(audit,"for name in added}","for name in ('sceSysmoduleLoadModuleInternal','sceNetInit','sceNetPoolCreate','sceNetPoolDestroy')}")
audit=once(audit,"all(counts[name]>=1 for name in added)","all(count>=1 for count in counts.values())")
audit=audit.replace('passed_actual_scenet_setup_import_and_call_retention','passed_actual_scenet_module_setup_call_retention')
put(HERE/'audit-final.py',audit)

oldtools=ROOT/'native/gpu/window-delivery-v149';newtools=ROOT/'native/gpu/window-delivery-v150'
for folder in ('native/gpu/audio-v149','native/gpu/elf-fast-v149'):
    for p in (ROOT/folder).glob('*.py'):put(ROOT/folder.replace('v149','v150')/p.name,current(p.read_text()))
for name in ('package.py','stage.py','record.py','schema-reference.py'):
    text=current((oldtools/name).read_text())
    if name=='package.py':text=once(text,"for folder in ('native/network-prerequisites-v2'","for folder in ('native/network-prerequisites-v3','native/network-prerequisites-v2'")
    if name=='stage.py':text=text.replace('freeze_148.py','freeze_149.py').replace('ancestor148','ancestor149')
    if name=='schema-reference.py':text=text.replace('network-prerequisites-reference-v2.json','network-prerequisites-reference-v3.json')
    if name=='record.py':
        extra='''
_before_module_net_summary=network_summary
def network_summary(value):
    require(type(value) is dict and type(value.get('nativeNet')) is dict,'Missing module setup')
    previous=dict(value);net=dict(value['nativeNet']);extra={}
    for key in ('moduleCode','moduleLoadInvoked','moduleLoadReturned'):
        require(key in net,'Missing module field '+key);extra[key]=net.pop(key)
    previous['nativeNet']=net;result=_before_module_net_summary(previous)
    require(native.number(extra['moduleCode']) and type(extra['moduleLoadInvoked']) is bool and type(extra['moduleLoadReturned']) is bool,'Module field types')
    result['nativeNet'].update(extra);return result

_before_module_net_validation=validate_network_success
def validate_network_success(row,operations):
    _before_module_net_validation(row,operations)
    net=network_summary(row['networkPrerequisites'])['nativeNet']
    require(net['moduleCode']==0 and net['moduleLoadInvoked'] and net['moduleLoadReturned'],'Network module load failed')
    names=['Native OS random device returned','Native SceNet module load begin','Native SceNet module load code 0','Native SceNet initialization begin']
    positions=[]
    for name in names:
        found=[i for i,event in enumerate(operations) if event.get('javaStage')==name];require(len(found)==1,'Missing/repeated module stage '+name);positions.append(found[0])
    require(positions==sorted(positions),'Network module must precede initialization')

'''
        text=once(text,"if __name__ == '__main__':\n    raise SystemExit(main())",extra+"if __name__ == '__main__':\n    raise SystemExit(main())")
    put(newtools/name,text)
put(newtools/'freeze_149.py',lineage((oldtools/'freeze_148.py').read_text()))
put(newtools/'test-freeze-149.py',lineage((oldtools/'test-freeze-148.py').read_text()).replace('freeze_148.py','freeze_149.py').replace('ancestor148','ancestor149'))
put(ROOT/'native/gpu/stb-runtime-v150/test-session-link.py',current((ROOT/'native/gpu/stb-runtime-v149/test-session-link.py').read_text()))

test=current((OLD/'test-receipt.py').read_text()).replace('network-prerequisites-reference-v2','network-prerequisites-reference-v3')
test=test.replace("'Native SceNet initialization begin'","'Native SceNet module load begin','Native SceNet module load code 0','Native SceNet initialization begin'")
test=once(test,"for key in ('code','initCode','poolId'):","for key in ('code','initCode','poolId','moduleCode'):")
test=once(test,"for key in ('initInvoked','initReturned','poolCreateInvoked','poolCreateReturned','poolReleaseIssued'):","for key in ('initInvoked','initReturned','poolCreateInvoked','poolCreateReturned','poolReleaseIssued','moduleLoadInvoked','moduleLoadReturned'):")
test=once(test,"[('code',5),('initCode',5),('poolId',-1)]","[('code',5),('initCode',5),('poolId',-1),('moduleCode',1),('moduleCode',-9876)]")
put(HERE/'test-receipt.py',test)

for name in ('capture.py','capture-vm-error.py','record-partial.py','record-delivery.py','record-success.py'):
    text=current((ROOT/'native/network-evidence-v149'/name).read_text()).replace("ref['caseCount']==19","ref['caseCount']==21").replace("setup['caseCount']==19","setup['caseCount']==21")
    if name=='record-success.py':text=once(text,"nativeNetworkInitializationVerifiedOnPs4=True,","nativeNetworkModuleLoadVerifiedOnPs4=True,nativeNetworkInitializationVerifiedOnPs4=True,")
    put(ROOT/'native/network-evidence-v150'/name,text)
print('Prepared separate1.50 source and verification tools; network gate awaits exact host case count.')
