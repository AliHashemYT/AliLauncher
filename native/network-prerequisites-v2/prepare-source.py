"""Create a separate initialized-network revision; preserve frozen1.48 sources."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
OLD=ROOT/'native/network-prerequisites-v1'

def binding(path):
    path=Path(path).resolve();data=path.read_bytes()
    return dict(path=str(path),bytes=len(data),sha256=hashlib.sha256(data).hexdigest())

def once(text,old,new):
    assert text.count(old)==1,(old,text.count(old));return text.replace(old,new)

def put(name,text):
    path=HERE/name;assert not path.exists();path.write_text(text);return binding(path)

text=(OLD/'session.cpp').read_text()
text=once(text,'#include "random_device.hpp"','#include "random_device.hpp"\n#include "native_net.hpp"')
text=once(text,'Ps4RandomDeviceResult device={};','Ps4RandomDeviceResult device={};Ps4NetSetup net;')
text=once(text,'    jclass cls=env->FindClass("NetworkPrerequisitesProbe");',
    '    if(stage){char line[128];snprintf(line,sizeof(line),"Native random result code %d bytes %d reads %d close %d guards %d",state.device.code,state.device.bytes,state.device.reads,state.device.close_code,state.device.guards);stage(line);}\n    jclass cls=env->FindClass("NetworkPrerequisitesProbe");')
text=once(text,'        if(stage)stage("Java DNS invoke");run_group(env,cls,"dns",8,state.dns);\n        if(stage)stage("Java DNS returned");',
    '        if(!ps4java_net_acquire(state.net,stage)){\n            if(stage)stage("Java DNS invoke");run_group(env,cls,"dns",8,state.dns);\n            if(stage)stage("Java DNS returned");\n        }else if(stage)stage("Java DNS skipped after native network setup failure");\n        ps4java_net_release(state.net,stage);')
text=once(text,'state.code=state.device.code||state.dns.code||state.entropy.code?EPROTO:0;',
    'state.code=state.device.code||state.net.code||!state.net.pool_release_issued||state.dns.code||state.entropy.code?EPROTO:0;')
anchor='    const auto& v=state.device;'
text=once(text,anchor,'    const auto& n=state.net;\n    fprintf(file,",\\\"nativeNet\\\":{\\\"code\\\":%d,\\\"initCode\\\":%d,\\\"poolId\\\":%d,\\\"initInvoked\\\":%s,\\\"initReturned\\\":%s,\\\"poolCreateInvoked\\\":%s,\\\"poolCreateReturned\\\":%s,\\\"poolReleaseIssued\\\":%s}",n.code,n.init_code,n.pool_id,n.init_invoked?"true":"false",n.init_returned?"true":"false",n.pool_invoked?"true":"false",n.pool_returned?"true":"false",n.pool_release_issued?"true":"false");\n'+anchor)
current=put('session.cpp',text)
put('random_device.hpp',(OLD/'random_device.hpp').read_text())
manifest=HERE/'source-delta.json';assert not manifest.exists()
manifest.write_text(json.dumps(dict(schema=1,previous=binding(OLD/'session.cpp'),current=current,
    nativeSetup=binding(HERE/'native_net.hpp'),randomDeviceUnchanged=binding(OLD/'random_device.hpp')['sha256']==binding(HERE/'random_device.hpp')['sha256'],
    upstreamResolverChanged=False,javaFixtureChanged=False,newFirmwareApis=['sceNetInit','sceNetPoolCreate','sceNetPoolDestroy'],
    firmwarePoolBytes=262144,nonzeroInitCodeAccepted=False,poolDestroySdkReturnType='void',
    globalNetTermCalled=False,crashCauseProvenOnHardware=False,inputs=[binding(__file__)]),indent=2)+'\n')
print(json.dumps(dict(status='prepared_separate_network_setup_revision',source=str(HERE/'session.cpp'))))
