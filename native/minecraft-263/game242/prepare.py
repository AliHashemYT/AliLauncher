"""AliLauncher by AliHashemYT. Bounded observer JAR and typed hook inputs."""
import json,os,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
WRAPS=['Java_org_lwjgl_util_vma_Vma_nvmaCreateAllocator','vk_common_GetPhysicalDeviceProperties2','radv_GetPhysicalDeviceMemoryProperties2','shaderc_compiler_initialize','shaderc_compile_into_spv','FT_Init_FreeType','SDL_CreateWindow','spvc_context_create','spvc_context_parse_spirv']
def includes():
    game=json.loads((ROOT/'artifacts/minecraft263-game-build-v241.json').read_text(encoding='utf8'));old=str(Path(game['outputDirectory'])/'game-graphics.o');c=next(r['command'] for r in game['commands'] if '-c' in r['command'] and r['command'][r['command'].index('-o')+1]==old);paths=[]
    for i,x in enumerate(c):
        if x=='-I':paths.append(c[i+1])
    graphics=json.loads((ROOT/'artifacts/minecraft263-graphics-build-v1.json').read_text(encoding='utf8'));lock=json.loads((HERE/'game/graphics-sources.lock.json').read_text(encoding='utf8'));sources={r['name']:Path(r['directory']) for r in lock['sources']}
    paths += [str(Path(graphics['outputDirectory'])/'freetype/include'),str(sources['freetype']/'include'),str(sources['shaderc']/'libshaderc/include'),str(sources['spirv-cross']),str(HERE/'game242')]
    assert (sources['shaderc']/'libshaderc/include/shaderc/shaderc.h').is_file()
    return list(dict.fromkeys(paths))
def main():
    out=output('minecraft263-observer242');game=json.loads((ROOT/'artifacts/minecraft263-game-build-v241.json').read_text(encoding='utf8'));row=next(r for r in game['packaged'] if r['target']=='game263/boot.jar');base=row['file'];assert bind(base['path'])==base;commands=[]
    classes=out/'classes';r=run([JDK/'javac.exe','--release','25','-d',classes,HERE/'game242/StartupObserver242.java'],out,'compile-bounded-startup-observer',120);commands.append(r);assert not r['exitCode']
    with zipfile.ZipFile(base['path']) as z:entries={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
    added=[]
    for p in classes.rglob('*.class'):
        n=p.relative_to(classes).as_posix();assert n not in entries and n.startswith('org/alilauncher/port263/StartupObserver242') and int.from_bytes(p.read_bytes()[6:8],'big')==69;entries[n]=p.read_bytes();added.append(n)
    assert added==['org/alilauncher/port263/StartupObserver242.class'];jar=out/'boot.jar'
    with zipfile.ZipFile(jar,'x',zipfile.ZIP_DEFLATED) as z:
        for n,data in sorted(entries.items()):i=zipfile.ZipInfo(n,(2026,11,3,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,data)
    with zipfile.ZipFile(base['path']) as a,zipfile.ZipFile(jar) as b:
        assert all(a.read(n)==b.read(n) for n in a.namelist() if not n.endswith('/'))
    report('minecraft263-observer-components-v242.json',dict(schema=1,status='bounded_startup_observer_built_not_PS4_executed',directory=str(out),jar=bind(jar),baselineJar=base,addedClasses=added,existingBootClassesChanged=False,source=bind(HERE/'game242/StartupObserver242.java'),boundarySource=bind(HERE/'game242/native_boundaries.c'),includePaths=includes(),wrapSymbols=WRAPS,commands=commands,worldsTouched=False,gameDeadlineAdded=False,physicalPs4Tested=False))
if __name__=='__main__':main()
