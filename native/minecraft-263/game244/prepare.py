"""AliLauncher by AliHashemYT. Preserve old boot classes; add reliable sink."""
import json,sys,zipfile,runpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
previous=runpy.run_path(str(HERE/'game242/prepare.py'),run_name='derive244')
WRAPS=previous['WRAPS']+['SDL_SetWindowMinimumSize','SDL_GetCurrentVideoDriver','SDL_GetWindowPosition','SDL_GetWindowSizeInPixels','SDL_Vulkan_CreateSurface','SDL_SyncWindow','SDL_ShowWindow','SDL_SetWindowPosition','wsi_GetPhysicalDeviceSurfaceSupportKHR','wsi_GetPhysicalDeviceSurfaceCapabilitiesKHR','wsi_GetPhysicalDeviceSurfaceFormatsKHR','wsi_GetPhysicalDeviceSurfacePresentModesKHR','wsi_GetPhysicalDeviceSurfaceCapabilities2KHR','wsi_CreateSwapchainKHR']
def includes():return previous['includes']()+[str(HERE/'game244')]
def main():
    out=output('minecraft263-observer244');game=json.loads((ROOT/'artifacts/minecraft263-game-build-v243.json').read_text());base=next(r['file'] for r in game['packaged'] if r['target']=='game263/boot.jar');assert bind(base['path'])==base
    classes=out/'classes';c=run([JDK/'javac.exe','--release','25','-d',classes,HERE/'game244/StartupObserver244.java'],out,'compile-captured-original-stream-observer',120);assert not c['exitCode']
    with zipfile.ZipFile(base['path']) as z:entries={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
    added=[]
    for p in classes.rglob('*.class'):
        n=p.relative_to(classes).as_posix();assert n not in entries and int.from_bytes(p.read_bytes()[6:8],'big')==69;entries[n]=p.read_bytes();added.append(n)
    assert added==['org/alilauncher/port263/StartupObserver244.class'];jar=out/'boot.jar'
    with zipfile.ZipFile(jar,'x',zipfile.ZIP_DEFLATED) as z:
        for n,data in sorted(entries.items()):i=zipfile.ZipInfo(n,(2026,11,3,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,data)
    with zipfile.ZipFile(base['path']) as a,zipfile.ZipFile(jar) as b:assert all(a.read(n)==b.read(n) for n in a.namelist() if not n.endswith('/'))
    report('minecraft263-observer-components-v244.json',dict(schema=1,status='captured_output_observer_and_extended_window_trace_built_not_PS4_executed',directory=str(out),jar=bind(jar),baselineJar=base,addedClasses=added,existingBootClassesChanged=False,source=bind(HERE/'game244/StartupObserver244.java'),boundarySource=bind(HERE/'game244/native_boundaries.c'),windowBoundarySource=bind(HERE/'game244/window_boundaries.c'),wrapSymbols=WRAPS,commands=[c],worldsTouched=False,gameDeadlineAdded=False,physicalPs4Tested=False))
if __name__=='__main__':main()
