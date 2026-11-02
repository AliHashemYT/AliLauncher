"""Separate native direct-Vulkan hardware probe using the current RADV archive.

No Java17/25, EGL or Zink is linked. The probe draws and reads back SPIR-V on
the AMD device, queries capabilities, writes independent run IDs, and exits.
It deliberately makes no SDL/Minecraft/HDMI-presentation success claim.
"""
from common import *
import re,uuid
out=output('alilauncher-263-vulkan');commands=[];inputs=[]
def read(name):
    p=ROOT/'artifacts'/name;inputs.append(bind(p));return json.loads(p.read_text(encoding='utf8'))
baseline=read('gpu-trace-link-1.07.json');driver=read('launcher-gpu-demand-2.14-v1.json');engine=read('alilauncher-build-2.31.json')
radv=driver['archive'];assert bind(radv['path'])==radv
fetch=read('gpu-source-fetch.json');sources={x['name']:Path(x['directory']) for x in fetch['sources']}
mesa=sources['mesa-ps4'];compat=sources['orbis-compat']
identity='alilauncher-263-vulkan-'+uuid.uuid4().hex[:16]
(out/'identity.h').write_text('#define PS4JAVA_GPU_BUILD_ID "'+identity+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+radv['sha256']+'"\n',encoding='utf8')
def checked(c,label,timeout=240):
    r=run(c,out,label,timeout);commands.append(r)
    if r['exitCode']:raise RuntimeError(r['log']['path'])
    return Path(r['log']['path']).read_text(encoding='utf8')
old=ROOT/'native/gpu/v107';objects=[]
for name in ['main.c','probe.c']:
    t=(old/name).read_text(encoding='utf8').replace('#include "../probe.h"','#include "'+(ROOT/'native/gpu/probe.h').as_posix()+'"')
    if name=='main.c':
        t=t.replace('/data/ps4java/gpu-probe','/data/ps4java/port263').replace('v107-%llu','p263-%llu').replace('1.07','0.01')
        anchor='    snprintf(path,sizeof(path),"%s-trace.jsonl",prefix);'
        assert t.count(anchor)==1;t=t.replace(anchor,'    setenv("ALI263_PROBE_PREFIX",prefix,1);\n'+anchor)
        t=t.replace('setenv("ORBIS_TRACE_SUBMITS","1",1)','setenv("ORBIS_TRACE_SUBMITS","0",1)')
        t=t.replace('setenv("ORBIS_DRM_TRACE","1",1)','setenv("ORBIS_DRM_TRACE","0",1)').replace('strcmp(getenv("ORBIS_DRM_TRACE"),"1")','strcmp(getenv("ORBIS_DRM_TRACE"),"0")')
    else:
        t='#include <vulkan/vulkan.h>\nextern void ali263_capabilities(VkPhysicalDevice);\n'+t
        # Features2 is core in Vulkan 1.1; never query it on a 1.0 instance.
        assert t.count('.apiVersion=VK_API_VERSION_1_0')==1
        t=t.replace('.apiVersion=VK_API_VERSION_1_0','.apiVersion=VK_API_VERSION_1_1')
        anchor='    uint32_t extensions=0;';assert t.count(anchor)==1;t=t.replace(anchor,'    ali263_capabilities(physical);\n'+anchor)
    target=out/name;target.write_text(t,encoding='utf8')
    obj=out/(name+'.o');checked([LLVM/'clang.exe','--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-g','-fPIC','-fno-stack-protector','-Wframe-larger-than=8192','-Werror','-D__ORBIS__=1','-D__PS4__=1','-D_GNU_SOURCE=1','-isysroot',SDK,'-isystem',compat/'include','-isystem',SDK/'include','-I',mesa/'include','-I',out,'-I',old,'-I',ROOT/'native/gpu',
        '-I',Path(next(x['path'] for x in json.loads((ROOT/'artifacts/gpu-prototype-build.json').read_text())['inputs'] if Path(x['path']).name=='probe_shaders.h')).parent,'-c',target,'-o',obj],'compile-'+name)
    objects.append(bind(obj));inputs.append(bind(target))
cap=out/'capabilities.o';checked([LLVM/'clang.exe','--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-g','-fPIC','-fno-stack-protector','-isysroot',SDK,'-isystem',SDK/'include','-I',mesa/'include','-c',HERE/'vulkan/capabilities.c','-o',cap],'compile-capabilities');objects.append(bind(cap))
old_link=list(next(x['command'] for x in baseline['commands'] if '-pie' in x['command']))
obsolete={x['path'] for x in baseline['probeObjects'] if Path(x['path']).name in ['main.c.o','probe.c.o']}
old_driver=baseline['driverArchive']['path'];elf=out/'alilauncher-263-vulkan.elf'
link=[x for x in old_link if x not in obsolete and x not in ['--whole-archive','--no-whole-archive']]
link[link.index('-o')+1]=str(elf)
assert old_driver in link;link[link.index(old_driver)]=radv['path']
link[1:1]=[x['path'] for x in objects]
# Resolve Mesa's weak dispatch tables to real backend/common entrypoints.
symbols=checked([LLVM/'llvm-nm.exe','-g','--defined-only','--format=posix',radv['path']],'driver-entrypoints')
retained=sorted({f[0] for line in symbols.splitlines() if len(f:=line.split())>=3 and f[1] in ['T','W'] and re.fullmatch(r'(?:radv|vk_common|wsi)_[A-Z][A-Za-z0-9_]*',f[0])})
assert len(retained)>100
link[1:1]=['--undefined='+x for x in retained]
# Reuse the current TLS/CRT layout that has run on PS4, not the old prototype CRT.
oldcrt=next(x for x in link if x.endswith('crt1.o'));link[link.index(oldcrt)]=engine['crtObject']['path']
for x in link:
    if x.endswith(('.o','.a','.ld')):inputs.append(bind(x))
rsp=out/'link.rsp';rsp.write_text('\n'.join('"'+str(x).replace('\\','/')+'"' for x in link[1:]),encoding='utf8')
checked([link[0],'@'+str(rsp)],'strict-link-direct-vulkan',600)
dynamic=checked([LLVM/'llvm-readelf.exe','--dynamic',elf],'dynamic-imports')
assert not any(x in dynamic.lower() for x in ['libegl','libglfw','libgl.so','libjvm'])
report('minecraft263-vulkan-build-v1.json',dict(schema=1,status='strict_linked_native_direct_Vulkan_probe_not_Minecraft',outputDirectory=str(out),
    buildId=identity,executable=bind(elf),driver=radv,commands=commands,linkCommand=link,inputs=inputs,objects=objects,
    javaRuntimeLinked=False,zinkLinked=False,eglLinked=False,consoleTested=False,videoOutPresented=False,
    logRoot='/data/ps4java/port263',savesAccessed=False,launcherReplaced=False))
