"""Build native window presentation before Java, with real dispatch observers."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import uuid

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).parent


def binding(path):
    path=Path(path).resolve()
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    return {'path':str(path),'bytes':path.stat().st_size,'sha256':sha}


def main():
    inputs={};commands=[]
    def bind(path,row=None):
        path=Path(path).resolve()
        if str(path) in inputs:
            result=inputs[str(path)]
        else:
            result=binding(path);inputs[str(path)]=result
        if row is not None and result!=row:raise ValueError('Changed source-bound window input: '+str(path))
        return result
    old_path=ROOT/'artifacts/gpu-java-session-build-1.10.json';bind(old_path);prior=json.loads(old_path.read_text())
    glfw_path=ROOT/'artifacts/gpu-glfw-v117-native-build.json';bind(glfw_path);glfw=json.loads(glfw_path.read_text())
    if glfw['status']!='compiled_and_strict_linked_native_gpu_glfw_foundation' or glfw['requiredJavaFunctions']!=117:raise ValueError('Missing actual native GLFW GPU foundation')
    for row in glfw['inputs']:bind(row['path'],row)
    bind(glfw['archive']['path'],glfw['archive'])
    if prior['status']!='strict_linked_native_java_gpu_session':raise ValueError('Wrong actual Java GPU baseline')
    for row in prior['inputs']:bind(row['path'],row)
    for name in ('main.c','window.c','window.h','video_trace.c','video_trace.h','fault.c','fault.h','dispatch_trace.c','wsi_guard.c','wsi_layout.h','video_init.c','build.py'):bind(HERE/name)
    layout_path=ROOT/'artifacts/gpu-window-layout-1.17.json';bind(layout_path);layout=json.loads(layout_path.read_text())
    if layout['status']!='passed_public_mesa_target_layout_derivation' or binding(HERE/'wsi_layout.h')!=layout['header']:raise ValueError('Missing pinned public WSI layout proof')
    for row in layout['inputs']:bind(row['path'],row)
    out=Path('D:/PS4-Java-Builds/gpu-java-window-1.17')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    build_id=str(uuid.uuid4());identity=out/'identity.h'
    identity.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+prior['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+prior['eglArchiveSetSha256']+'"\n');bind(identity)
    llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
    def run(command,name):
        command=list(map(str,command));bind(command[0]);execution=list(command)
        response=None
        if name.startswith('strict') and len(subprocess.list2cmdline(command))>24000:
            response=out/(name+'.rsp')
            arguments=[arg.replace('\\','/') for arg in command[1:]]
            response.write_text('\n'.join(subprocess.list2cmdline([arg]) for arg in arguments)+'\n')
            if shlex.split(response.read_text())!=arguments:raise ValueError('Response-file arguments changed')
            bind(response);execution=[command[0],'@'+str(response)]
        process=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=180)
        log=out/(name+'.log');log.write_text(process.stdout+process.stderr);commands.append({'command':command,'executionCommand':execution,'responseFile':binding(response) if response else None,'exitCode':process.returncode,'log':bind(log)})
        if process.returncode:raise ValueError('Window build failed: '+str(log))
        if name.startswith('compile'):
            for line in process.stderr.splitlines():
                match=re.fullmatch(r'\.+ (.+)',line)
                if match:bind(match.group(1))
        return process.stdout
    template=list(next(c['command'] for c in prior['commands'] if '-c' in c['command'] and Path(c['command'][c['command'].index('-c')+1]).name=='main.c'))
    template=[str(out) if x==prior['outputDirectory'] else x for x in template]
    template[1:1]=['-I',str(ROOT/'.deps/glfw-3.4/include')]
    objects=[]
    for name in ('main.c','window.c','video_trace.c','fault.c','dispatch_trace.c','wsi_guard.c','video_init.c'):
        obj=out/(name+'.o');cmd=list(template);cmd[cmd.index('-c')+1]=str(HERE/name);cmd[cmd.index('-o')+1]=str(obj)
        run(cmd,'compile-'+name);objects.append(bind(obj))
    bootstrap=out/'zero_bootstrap_gpu.cpp';text=Path(prior['bootstrapSource']['path']).read_text()
    if text.count('/data/ps4java/gpu-probe/hs_err_gpu1.10.log')!=1:raise ValueError('Changed private fatal-log anchor')
    bootstrap.write_text(text.replace('/data/ps4java/gpu-probe/hs_err_gpu1.10.log','/data/ps4java/gpu-probe/hs_err_gpu1.17.log'));bind(bootstrap)
    old_bootstrap=next(r for r in prior['sessionObjects'] if Path(r['path']).name=='zero-bootstrap-gpu.o')
    cpp=list(next(c['command'] for c in prior['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==prior['bootstrapSource']['path']))
    obj=out/'zero-bootstrap-gpu.o';cpp[cpp.index('-c')+1]=str(bootstrap);cpp[cpp.index('-o')+1]=str(obj);run(cpp,'compile-private-bootstrap');bind(obj)
    cmd=list(next(c['command'] for c in prior['commands'] if '-pie' in c['command']))
    if cmd.count(prior['mainObject']['path'])!=1 or cmd.count(old_bootstrap['path'])!=1:raise ValueError('Wrong baseline main/bootstrap')
    cmd[cmd.index(prior['mainObject']['path'])]=objects[0]['path'];cmd[cmd.index(old_bootstrap['path'])]=str(obj)
    wraps=['sceVideoOutOpen','sceVideoOutClose','sceVideoOutRegisterBuffers','sceVideoOutSubmitFlip','sceVideoOutGetFlipStatus']
    dispatch_wraps=['driBindContext','wsi_CreateHeadlessSurfaceEXT','wsi_GetPhysicalDeviceSurfaceSupportKHR',
        'wsi_GetPhysicalDeviceSurfacePresentModesKHR','wsi_GetPhysicalDeviceSurfaceCapabilitiesKHR',
        'wsi_CreateSwapchainKHR','wsi_GetSwapchainImagesKHR','wsi_swapchain_init','wsi_create_image']
    old_fault=next(x for x in cmd if Path(x).name=='fault.c.o')
    cmd.remove(old_fault)
    cmd[1:1]=[r['path'] for r in objects[1:]]+['--wrap='+name for name in wraps+dispatch_wraps]
    elf=out/'gpu-java-window.elf';cmd[cmd.index('-o')+1]=str(elf)
    cmd[1:1]=['--whole-archive',glfw['archive']['path'],'--no-whole-archive','--wrap=_glfwConnectNull','--wrap=glfwInit','--wrap=glfwTerminate']
    for arg in cmd:
        if Path(arg).is_file():bind(arg)
    run(cmd,'strict-java-gpu-window-link');bind(elf)
    nm=run([llvm/'llvm-nm.exe','--extern-only','--defined-only',elf],'defined-window-symbols')
    defined={line.split()[-1] for line in nm.splitlines() if len(line.split())>=3}
    if not all('__wrap_'+name in defined for name in wraps):raise ValueError('Missing actual firmware observers')
    if not all('__wrap_'+name in defined for name in dispatch_wraps):raise ValueError('Missing actual native dispatch observers')
    for row in inputs.values():
        if binding(row['path'])!=row:raise ValueError('Window input changed during build')
    report={k:v for k,v in prior.items() if k not in ('inputs','commands','outputDirectory','buildId','executable','identityHeader','mainObject','sessionObjects','bootstrapSource','scope')}
    report.update(schema=1,status='strict_linked_native_java_gpu_session',appVersion='1.17',probe='native-java-gpu-window-v117',
        glfwBackendBuild=binding(glfw_path),glfwArchive=glfw['archive'],nativeGlfwWindowCandidate=True,initialWindowClearFlips=1,expectedVideoFlips=5,
        buildId=build_id,outputDirectory=str(out),inputs=list(inputs.values()),commands=commands,executable=binding(elf),identityHeader=binding(identity),
        mainObject=objects[0],sessionObjects=[binding(obj),*objects[1:]],bootstrapSource=binding(bootstrap),priorJavaGpuSession=bind(old_path),
        nativeFaultCaptureBeforeJvm=True,faultRestoredBeforeJvm=True,nativeWindowBeforeJvm=True,windowPresentationCandidate=True,windowSize=[1280,720],windowPatternFrames=4,windowFrameHoldMicros=600000,
        nativeWindowToken=1,immediateWsiPresentForCorrectness=True,firmwareObservationWrappers=wraps,
        nativeDispatchObservationWrappers=dispatch_wraps,
        explicitVideoOutModuleInitialization=True,videoOutInternalModuleId='0x80000022',videoOutInitializedBeforeWorker=True,
        observedVideoOutVerified=False,consoleTested=False,javaGpuIntegrationVerified=False,videoOutPresented=False,nativePlay=False,
        scope='Native EGL window/WSI presentation precedes Java. Transparent DRI/WSI dispatch observers preserve arguments/results. Actual submissions, acknowledgments, sampled frames and cleanup require console evidence; no gameplay/performance claim.')
    target=ROOT/'artifacts/gpu-java-window-build-1.17.json';target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes())
    print(json.dumps({'status':report['status'],'report':str(target),'windowPresentationCandidate':True}))


if __name__=='__main__':main()
