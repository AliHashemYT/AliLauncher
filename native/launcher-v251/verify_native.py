"""AliLauncher by AliHashemYT. Target compilation plus explicit kernel fixtures."""
import json, subprocess
from common import *

def main():
    out=output('alilauncher-native251-checks');steps=[]
    exe=out/'reference.exe'
    steps.append(run([LLVM/'clang++.exe','-std=c++17','-O2','-static',HERE/'native/reference_usb.cpp','-o',exe],out,'compile-kernel-boundary-reference'))
    steps.append(run([exe],out,'execute-kernel-boundary-reference'))
    summary=json.loads(Path(steps[-1]['log']['path']).read_text(encoding='utf8'))
    mountExe=out/'mount-reference.exe'
    steps.append(run([LLVM/'clang++.exe','-std=c++17','-O2','-static',HERE/'native/reference_usb_mount.cpp','-o',mountExe],out,'compile-storage-map-reference'))
    steps.append(run([mountExe],out,'execute-storage-map-reference'))
    mountSummary=json.loads(Path(steps[-1]['log']['path']).read_text(encoding='utf8'))
    base=json.loads(BASE.read_text(encoding='utf8'))
    command=list(next(row['command'] for row in base['commands'] if '-c' in row['command'] and Path(row['command'][row['command'].index('-c')+1]).name=='services.cpp'))
    obj=out/'usb-probe.o';command[command.index('-c')+1]=str(HERE/'native/usb_probe.cpp');command[command.index('-o')+1]=str(obj)
    steps.append(run(command,out,'compile-real-orbis-kernel-bridge'))
    steps.append(run([LLVM/'llvm-nm.exe','--undefined-only',obj],out,'verify-real-kernel-imports'))
    symbols=Path(steps[-1]['log']['path']).read_text(encoding='utf8')
    for symbol in ['sceKernelOpen','sceKernelGetdents','sceKernelClose','sceKernelGetModuleList','sceKernelDlsym','sceKernelQueryMemoryProtection','sceSysmoduleLoadModule','__error']:assert symbol in symbols
    report('alilauncher-native251-reference-v1.json',dict(schema=1,summary=summary,mountSummary=mountSummary,commands=steps,
        targetObject=bind(obj),sources=[bind(p) for p in [HERE/'native/usb_probe.cpp',HERE/'native/usb_probe.h',HERE/'native/reference_usb.cpp',HERE/'native/reference_usb_mount.cpp',HERE/'services/NativeUsb.java',HERE.parent/'runtime-next251/usb_mount_policy.h']],
        publicSDKBound=True,nativeKernelImportsVerified=True,physicalPS4Tested=False))

if __name__=='__main__':main()
