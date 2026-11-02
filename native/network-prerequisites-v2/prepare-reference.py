"""Extend the unchanged component reference with native setup failure paths."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
OLD=ROOT/'native/network-prerequisites-v1'

def once(text,old,new):
    assert text.count(old)==1,(old,text.count(old));return text.replace(old,new)

def put(name,text):
    path=HERE/name;assert not path.exists();path.write_text(text)

put('NetworkPrerequisitesProbe.java',(OLD/'NetworkPrerequisitesProbe.java').read_text())
text=(OLD/'build-reference-v2.py').read_text().replace('network-prerequisites-reference-v1','network-prerequisites-reference-v2')
anchor="    image_path=ROOT/'artifacts/java-zipfs-image-v2.json'"
text=once(text,anchor,"    previous_path=ROOT/'artifacts/network-prerequisites-reference-v1.json';bind(previous_path);previous=json.loads(previous_path.read_text())\n    bind(HERE/'native_net.hpp');bind(HERE/'source-delta.json')\n"+anchor)
anchor="    shim=out/'shim.hpp'"
text=once(text,anchor,"    sdk_headers=out/'sdk-headers';sdk=ROOT/'.deps/openorbis-0.5.4/include'\n    for name in ('orbis/Net.h','orbis/_types/net.h'):\n        source=sdk/name;bind(source);destination=sdk_headers/name;destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(source.read_bytes());bind(destination)\n"+anchor)
anchor='static int mode=0,opened=0,closed=0,reads=0;static int stages=0;'
text=once(text,anchor,anchor+'''
static int net_inits=0,net_pools=0,net_releases=0;
extern "C" int32_t sceNetInit(){++net_inits;return mode==10?-1234:mode==13?5:0;}
extern "C" int32_t sceNetPoolCreate(const char* name,int32_t size,int32_t flags){
 ++net_pools;if(strcmp(name,"ps4java-dns")||size!=262144||flags)abort();
 return mode==11?-4321:mode==12?0:mode==14?2147483647:77;}
extern "C" void sceNetPoolDestroy(int32_t id){++net_releases;if(id!=(mode==12?0:mode==14?2147483647:77))abort();}
''')
text=once(text,"'-I',JDK/'include/win32','-include',shim", "'-I',JDK/'include/win32','-I',sdk_headers,'-include',shim")
anchor="    for row in list(inputs.values()):assert binding(row['path'])==row,row['path']"
extra='''    for mode in (10,11,12,13,14):
        case=execute('native-setup-'+str(mode),controlled,mode);v=case['result']['networkPrerequisites'];n=v['nativeNet']
        assert n['initInvoked'] and n['initReturned'] and v['nativePrng']['result']==12 and v['nativePrng']['returned']
        if mode in (10,13):
            assert n['code']!=0 and n['initCode']!=0 and not n['poolCreateInvoked'] and not n['poolCreateReturned'] and not n['poolReleaseIssued'] and not v['dns']['invoked']
        elif mode==11:
            assert n['code']!=0 and n['poolId']==-4321 and n['poolCreateInvoked'] and n['poolCreateReturned'] and not n['poolReleaseIssued'] and not v['dns']['invoked']
        else:
            assert n['code']==n['initCode']==0 and n['poolId']==(0 if mode==12 else 2147483647) and n['poolReleaseIssued'] and v['dns']['result']==8 and v['code']==0
        cases.append(case)
    for case in cases:
        n=case['result']['networkPrerequisites']['nativeNet']
        if case['name'] not in ('missing-class','native-setup-10','native-setup-11','native-setup-13'):
            assert n['code']==n['initCode']==0 and n['initInvoked'] and n['initReturned'] and n['poolCreateInvoked'] and n['poolCreateReturned'] and n['poolReleaseIssued']
    assert binding(jar)['sha256']==previous['probeJar']['sha256'] and binding(jar)['bytes']==previous['probeJar']['bytes']
'''
text=once(text,anchor,extra+anchor)
text=once(text,'probeJar=bind(jar),source=',"probeJar=bind(previous['probeJar']['path'],previous['probeJar']),reproducedProbeJar=bind(jar),nativeNetworkSource=bind(HERE/'native_net.hpp'),sourceDelta=bind(HERE/'source-delta.json'),previousReference=bind(previous_path),nativeNetworkPoolBytes=262144,nativeNetworkStartupInjected=True,nonzeroInitPreventsDns=True,poolDestroyReturnType='void',nativeNetTermCalled=False,source=")
put('build-reference.py',text)
print('Prepared network-setup reference recipe')
