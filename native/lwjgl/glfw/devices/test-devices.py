"""Actual GLFW device-hook reference on PC and strict Orbis link; no console claim."""
from datetime import datetime,timezone
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess

ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('build',ROOT/'native/libnio/build.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)

def main():
    out=Path('D:/PS4-Java-Builds/glfw-devices')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    env=dict(os.environ);env['PATH']=str(ROOT/'.deps/mesa-25.0.7/x64')+os.pathsep+str(b.LLVM)+os.pathsep+env['PATH']
    env['GALLIUM_DRIVER']='softpipe';env['LIBGL_ALWAYS_SOFTWARE']='true'
    def bind(path,expected=None):
        row=b.binding(path,expected);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0])
        result=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=180)
        log=out/(name+'.log');log.write_text(result.stdout+result.stderr)
        commands.append({'command':cmd,'exitCode':result.returncode,'log':str(log)})
        if result.returncode:raise ValueError('Device reference failed: '+str(log))
        return result.stdout
    bind(__file__)
    native=read(ROOT/'artifacts/glfw34-native-build.json')
    desktop=read(ROOT/'artifacts/glfw34-foundation-desktop-reference.json')
    candidate=read(ROOT/'artifacts/diagnostic-1.35-candidate.json')
    for report in (native,desktop):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    private=Path(native['outputDirectory'])/'source';here=Path(__file__).parent
    for name in ('device_hooks.h','orbis_pad_source.h','orbis_video_consumer.h'):bind(here/name)
    includes=['-I',private/'src','-I',private/'include','-I',here,'-I',ROOT/'.deps/mesa-source/mesa-25.0.7/include']
    sources=[here/name for name in ('device_hooks.c','frame_copy.c','orbis_pad_source.c','orbis_video_consumer.c')]
    target_objects=[]
    for source in sources:
        bind(source);obj=out/(source.stem+'-orbis.o');dep=out/(source.stem+'-orbis.d')
        run([b.LLVM/'clang.exe','--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-g','-fPIC','-fno-stack-protector',
            '-D__ORBIS__=1','-isysroot',b.SDK,'-isystem',b.SDK/'include',*includes,'-MD','-MF',dep,'-c',source,'-o',obj],
            'compile-orbis-'+source.stem)
        for token in re.split(r'(?<!\\)\s+',dep.read_text().replace('\\\n',' ').split(': ',1)[1].strip()):
            path=Path(token.replace('\\ ',' '))
            if path.is_file():bind(path)
        target_objects.append(bind(obj))
    archive=out/'libglfw_orbis_devices.a'
    run([b.LLVM/'llvm-ar.exe','rcs',archive,*[row['path'] for row in target_objects]],'archive-orbis-devices');bind(archive)
    record=Path(candidate['directory'])/'build-commands.jsonl';bind(record)
    linked=next(row for row in reversed([json.loads(line) for line in record.read_text(encoding='utf-8-sig').splitlines()]) if row['program'].endswith('ld.lld.exe'))
    link=[linked['program'],*linked['arguments']];elf=out/'devices-full-layout-link.elf';link[link.index('-o')+1]=str(elf)
    point=link.index('--eh-frame-hdr') if '--eh-frame-hdr' in link else 1
    link[point:point]=[row['path'] for row in target_objects]
    for arg in link:
        if Path(arg).is_file():bind(arg)
    run(link,'strict-orbis-layout-link');bind(elf)
    # Retain the genuine GLFW/Mesa desktop foundation, adding only the project
    # hook and frame-copy objects. The Pad source uses a labeled test driver.
    prior=next(row['command'] for row in desktop['commands'] if row['log'].endswith('link-probe.log'))
    old_objects=[Path(arg) for arg in prior if str(arg).endswith('.o')]
    lib=next(Path(arg) for arg in prior if str(arg).endswith('libosmesa.dll.a'))
    objects=[]
    for source in sources[:2]:
        obj=out/(source.stem+'-desktop.o')
        run([b.LLVM/'clang.exe','-std=gnu11','-O2',*includes,'-c',source,'-o',obj],'compile-desktop-'+source.stem)
        objects.append(obj);bind(obj)
    probe=here/'device_probe.c';bind(probe);exe=out/'devices.exe'
    run([b.LLVM/'clang.exe','-std=gnu11','-O2',*includes,probe,*objects,*old_objects,lib,'-static','-o',exe],'link-real-glfw-reference');bind(exe)
    output=run([exe],'execute-real-glfw-devices')
    match=re.search(r'GLFW_DEVICES_PASS checks=(\d+) physicalPad=0 videoOut=0',output)
    if not match:raise ValueError('Missing actual reference result')
    # Kernel-clock declarations are extracted from the real public SDK; Windows
    # has no Orbis pthread typedefs required by the complete libkernel header.
    kernel=b.SDK/'include/orbis/libkernel.h';bind(kernel)
    declarations=[]
    for name in ('sceKernelGetProcessTime','sceKernelUsleep'):
        rows=re.findall(r'^.*\b'+name+r'\([^\n]*\);',kernel.read_text(),re.M)
        if len(rows)!=1:raise ValueError('Ambiguous public clock API '+name)
        declarations.append(rows[0])
    clock=out/'clock_reference_api.h';clock.write_text('#pragma once\n#include <stdint.h>\n'+'\n'.join(declarations)+'\n');bind(clock)
    platform_objects=[]
    for source in sources[2:]:
        obj=out/(source.stem+'-desktop.o')
        run([b.LLVM/'clang.exe','-std=gnu11','-O2','-DPS4JAVA_GLFW_PLATFORM_REFERENCE=1','-I',out,'-idirafter',b.SDK/'include',
             *includes,'-c',source,'-o',obj],'compile-reference-'+source.stem)
        platform_objects.append(obj);bind(obj)
    platform_probe=here/'platform_reference.c';bind(platform_probe);platform_exe=out/'platform-reference.exe'
    run([b.LLVM/'clang.exe','-std=gnu11','-O2','-I',out,'-idirafter',b.SDK/'include',*includes,
         platform_probe,objects[1],*platform_objects,'-static','-o',platform_exe],'link-platform-reference');bind(platform_exe)
    platform_output=run([platform_exe],'execute-platform-failure-paths')
    platform_match=re.search(r'GLFW_PLATFORM_REFERENCE_PASS checks=(\d+) physicalPad=0 videoOut=0',platform_output)
    if not platform_match:raise ValueError('Missing platform failure-path result')
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    report={'schema':1,'status':'passed_desktop_and_strict_linked_orbis_device_hooks','outputDirectory':str(out),
            'inputs':list(inputs.values()),'commands':commands,'checks':int(match[1]),'platformReferenceChecks':int(platform_match[1]),'platformFailurePathsVerified':True,'archive':b.binding(archive),
            'strictLink':b.binding(elf),'actualGlfwAndMesaExecuted':True,'gamepadMappingsAndRangesVerified':True,
            'staleDisconnectRecoveryVerified':True,'swapConsumerAndPixelCopyVerified':True,'physicalPadSourceCompiled':True,'nativeVideoOutConsumerCompiled':True,
            'consoleTested':False,'controllerEventsVerified':False,'videoOutPresented':False,'nativePlay':False,
            'scope':'Real GLFW gamepad API, supplied Pad samples, disconnect/error/stale handling and OSMesa swap-to-consumer with pixel/origin/canary tests. Actual OpenOrbis scePad source and bounded VideoOut consumer compiled and full target link only; hardware input/presentation unverified.'}
    data=json.dumps(report,indent=2)+'\n';(out/'reference-report.json').write_text(data)
    target=ROOT/'artifacts/glfw-device-hooks-reference.json';target.write_text(data)
    print(json.dumps({'status':report['status'],'checks':report['checks'],'report':str(target)}))

if __name__=='__main__':main()
