"""Test genuine GLFW HID callbacks and public native adapters; no USB hardware claim."""
from datetime import datetime,timezone
import importlib.util
import json,os,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('build',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
def main():
    out=Path('D:/PS4-Java-Builds/glfw-hid')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[];env=dict(os.environ);env['PATH']=str(ROOT/'.deps/mesa-25.0.7/x64')+os.pathsep+str(b.LLVM)+os.pathsep+env['PATH']
    env['GALLIUM_DRIVER']='softpipe';env['LIBGL_ALWAYS_SOFTWARE']='true'
    def bind(path,sha=None):row=b.binding(path,sha);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode:raise ValueError('HID reference failed: '+str(log))
        return p.stdout
    bind(__file__);devices=read(ROOT/'artifacts/glfw-device-hooks-reference.json');native=read(ROOT/'artifacts/glfw34-native-build.json')
    desktop=read(ROOT/'artifacts/glfw34-foundation-desktop-reference.json');candidate=read(ROOT/'artifacts/diagnostic-1.35-candidate.json')
    for report in (devices,native,desktop):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    refs=read(ROOT/'artifacts/orbisgl-input-reference.json')
    for row in refs['files']:bind(row['path'],row['sha256'])
    here=Path(__file__).parent;private=Path(native['outputDirectory'])/'source'
    for name in ('hid_hooks.h','orbis_hid_source.h','orbis_mouse_abi.h','ORBisGL-LICENSE.txt','input_console.h','keyboard_loader.h'):bind(here/name)
    includes=['-I',private/'src','-I',private/'include','-I',here,'-I',ROOT/'.deps/mesa-source/mesa-25.0.7/include']
    target_objects=[]
    for name in ('hid_hooks.c','orbis_hid_source.c','keyboard_loader.c'):
        source=here/name;bind(source);obj=out/(source.stem+'-orbis.o');dep=out/(source.stem+'-orbis.d')
        run([b.LLVM/'clang.exe','--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-g','-fPIC','-fno-stack-protector',
            '-D__ORBIS__=1','-isysroot',b.SDK,'-isystem',b.SDK/'include',*includes,'-MD','-MF',dep,'-c',source,'-o',obj],'compile-orbis-'+source.stem)
        for token in re.split(r'(?<!\\)\s+',dep.read_text().replace('\\\n',' ').split(': ',1)[1].strip()):
            path=Path(token.replace('\\ ',' '))
            if path.is_file():bind(path)
        target_objects.append(bind(obj))
    console_source=here/'input_console.cpp';bind(console_source);console_obj=out/'input-console-orbis.o';console_dep=out/'input-console-orbis.d'
    run([b.LLVM/'clang++.exe','--target=x86_64-pc-freebsd12-elf','-std=c++17','-O2','-g','-fPIC','-fno-stack-protector','-fno-exceptions','-fno-rtti',
         '-D__ORBIS__=1','-isysroot',b.SDK,'-isystem',b.SDK/'include',*includes,'-MD','-MF',console_dep,'-c',console_source,'-o',console_obj],'compile-orbis-input-console')
    for token in re.split(r'(?<!\\)\s+',console_dep.read_text().replace('\\\n',' ').split(': ',1)[1].strip()):
        path=Path(token.replace('\\ ',' '))
        if path.is_file():bind(path)
    target_objects.append(bind(console_obj))
    archive=out/'libglfw_orbis_hid.a';run([b.LLVM/'llvm-ar.exe','rcs',archive,*[row['path'] for row in target_objects]],'archive-hid');bind(archive)
    link=list(next(row['command'] for row in devices['commands'] if row['log'].endswith('strict-orbis-layout-link.log')))
    elf=out/'hid-full-layout-link.elf';link[link.index('-o')+1]=str(elf)
    link[1:1]=[row['path'] for row in target_objects];link.extend([b.SDK/'lib/libSceKeyboard.so',b.SDK/'lib/libSceMouse.so'])
    for value in link:
        if Path(value).is_file():bind(value)
    run(link,'strict-orbis-hid-link');bind(elf)
    host=out/'hid-hooks-desktop.o';run([b.LLVM/'clang.exe','-std=gnu11','-O2',*includes,'-c',here/'hid_hooks.c','-o',host],'compile-desktop-hid');bind(host)
    prior=next(row['command'] for row in desktop['commands'] if row['log'].endswith('link-probe.log'))
    glfw_objects=[Path(arg) for arg in prior if str(arg).endswith('.o')];lib=next(Path(arg) for arg in prior if str(arg).endswith('libosmesa.dll.a'))
    gamepad=next(row['command'][-1] for row in devices['commands'] if row['log'].endswith('compile-desktop-device_hooks.log'))
    probe=here/'hid_probe.c';bind(probe);exe=out/'hid-probe.exe'
    run([b.LLVM/'clang.exe','-std=gnu11','-O2',*includes,probe,host,gamepad,*glfw_objects,lib,'-static','-o',exe],'link-hid-reference');bind(exe)
    output=run([exe],'execute-real-glfw-hid');match=re.search(r'GLFW_HID_REFERENCE_PASS checks=(\d+) physicalUSB=0',output)
    if not match:raise ValueError('Missing actual HID callback result')
    clock=Path(devices['outputDirectory'])/'clock_reference_api.h';bind(clock)
    source_obj=out/'orbis-hid-reference.o'
    host_includes=['-I',clock.parent,'-idirafter',b.SDK/'include',*includes]
    run([b.LLVM/'clang.exe','-std=gnu11','-O2','-DPS4JAVA_GLFW_PLATFORM_REFERENCE=1',*host_includes,'-c',here/'orbis_hid_source.c','-o',source_obj],'compile-public-hid-abi-reference');bind(source_obj)
    source_probe=here/'hid_source_reference.c';bind(source_probe);source_exe=out/'hid-source-reference.exe'
    run([b.LLVM/'clang.exe','-std=gnu11','-O2',*host_includes,source_probe,source_obj,'-static','-o',source_exe],'link-hid-source-reference');bind(source_exe)
    source_output=run([source_exe],'execute-hid-source-reference');source_match=re.search(r'GLFW_HID_SOURCE_REFERENCE_PASS checks=(\d+) physicalUSB=0',source_output)
    if not source_match:raise ValueError('Missing native source reference result')
    kernel=b.SDK/'include/orbis/libkernel.h';bind(kernel)
    signatures=re.findall(r'^uint32_t sceKernelLoadStartModule\([^\n]*\);',kernel.read_text(),re.M)
    if len(signatures)!=1:raise ValueError('Ambiguous firmware module loader declaration')
    loader_api=out/'keyboard_loader_reference_api.h';loader_api.write_text('#pragma once\n#include <stdint.h>\n#include <stddef.h>\n'+signatures[0]+'\n');bind(loader_api)
    loader_obj=out/'keyboard-loader-reference.o'
    run([b.LLVM/'clang.exe','-std=gnu11','-O2','-DPS4JAVA_GLFW_PLATFORM_REFERENCE=1','-I',out,*host_includes,'-c',here/'keyboard_loader.c','-o',loader_obj],'compile-keyboard-loader-reference');bind(loader_obj)
    loader_probe=here/'keyboard_loader_reference.c';bind(loader_probe);loader_exe=out/'keyboard-loader-reference.exe'
    run([b.LLVM/'clang.exe','-std=gnu11','-O2','-I',out,*host_includes,loader_probe,loader_obj,'-static','-o',loader_exe],'link-keyboard-loader-reference');bind(loader_exe)
    loader_output=run([loader_exe],'execute-keyboard-loader-reference');loader_match=re.search(r'KEYBOARD_LOADER_REFERENCE_PASS checks=(\d+) hardware=0',loader_output)
    if not loader_match:raise ValueError('Missing actual loader failure-path result')
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    report={'schema':1,'status':'passed_desktop_and_strict_linked_orbis_hid','outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,
        'callbackChecks':int(match[1]),'nativeSourceChecks':int(source_match[1]),'loaderChecks':int(loader_match[1]),'archive':b.binding(archive),'objects':target_objects,'strictLink':b.binding(elf),
        'realGlfwKeyCharCursorButtonScrollCallbacks':True,'gamepadRemainsAvailable':True,'controllerKeyboardEmulation':False,
        'consoleTested':False,'physicalKeyboardVerified':False,'physicalMouseVerified':False,'nativePlay':False,
        'scope':'Actual GLFW callbacks with supplied keyboard/mouse input, coexisting gamepad, repeat/modifiers/Unicode/relative cursor/disconnect and public ABI conversion/canary tests. Native USB services compile and strict link; no physical USB claim.'}
    data=json.dumps(report,indent=2)+'\n';(out/'reference-report.json').write_text(data);target=ROOT/'artifacts/glfw-hid-reference.json';target.write_text(data)
    print(json.dumps({'status':report['status'],'callbackChecks':report['callbackChecks'],'nativeSourceChecks':report['nativeSourceChecks'],'report':str(target)}))
if __name__=='__main__':main()
