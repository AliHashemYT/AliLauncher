"""Extend the checked LWJGL Orbis loader for real game native modules.

AliLauncher — created and maintained by AliHashemYT. Each allowed scope must
have a real provider in the linked executable; unavailable symbols stay errors.
"""
import json,os,re,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    out=output('minecraft263-java-bindings');commands=[]
    pin=json.loads((HERE/'lwjgl343-source.lock.json').read_text(encoding='utf8'));src=Path(pin['sourceDirectory'])
    core=json.loads((ROOT/'artifacts/lwjgl343-java-port-v1.json').read_text(encoding='utf8'))
    baseJar=next(r['jar'] for r in core['jars'] if r['module']=='lwjgl');assert bind(baseJar['path'])==baseJar
    originalLibrary=next(r for r in core['sources'] if Path(r['path']).name=='Library.java');assert bind(originalLibrary['path'])==originalLibrary
    library=Path(originalLibrary['path']).read_text(encoding='utf8')
    old='if (!"lwjgl".equals(name)) throw new UnsatisfiedLinkError("Unported Orbis JNI library: " + name);'
    assert library.count(old)==1
    library=library.replace(old,'if (!"lwjgl".equals(name) && !"lwjgl_stb".equals(name) && !"lwjgl_vma".equals(name)) throw new UnsatisfiedLinkError("Unported Orbis JNI library: " + name);')
    librarySource=out/'Library.java';librarySource.write_text(library,encoding='utf8')
    orbis=(HERE/'lwjgl343/OrbisLibrary.java').read_text(encoding='utf8')
    anchor='        throw new UnsatisfiedLinkError("Unported Orbis native library: "+module+" / "+name);';assert orbis.count(anchor)==1
    additions=''
    for mod,native in [('openal','openal'),('freetype','freetype'),('shaderc','shaderc'),('spvc','spirv-cross')]:
        additions+='        if("org.lwjgl.'+mod+'".equals(module)&&("'+native+'".equals(name)||"lib'+native+'.so".equals(name)))return new OrbisLibrary("'+native+'");\n'
    orbisSource=out/'OrbisLibrary.java';orbisSource.write_text(orbis.replace(anchor,additions+anchor),encoding='utf8')
    alcSource=src/'modules/lwjgl/openal/src/main/java/org/lwjgl/openal/ALC.java'
    alc=alcSource.read_text(encoding='utf8');anchor='            case FREEBSD:';assert alc.count(anchor)==1
    alc=alc.replace(anchor,'            case ORBIS:\n'+anchor)
    alteredAlc=out/'ALC.java';alteredAlc.write_text('/* AliLauncher Orbis platform case; upstream notices retained. */\n'+alc,encoding='utf8')
    official=json.loads((ROOT/'artifacts/minecraft263-content-v1.json').read_text(encoding='utf8'))
    jars={r['coordinate'].split(':')[1]:Path(r['file']['path']) for r in official['files'] if r['kind']=='library' and r['coordinate'].startswith('org.lwjgl:')}
    classes=out/'classes';cp=os.pathsep.join(map(str,[Path(baseJar['path']),jars['lwjgl-openal'],Path(core['annotation']['path'])]))
    r=run([JDK/'javac.exe','--release','8','-encoding','UTF-8','-implicit:none','-cp',cp,'-d',classes,librarySource,orbisSource,alteredAlc],out,'compile-explicit-game-scopes');commands.append(r);assert not r['exitCode'],r['log']['path']
    outputs=[]
    for module,original in [('lwjgl',Path(baseJar['path'])),('lwjgl-openal',jars['lwjgl-openal'])]:
        with zipfile.ZipFile(original) as z:entries={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
        changed=[]
        for p in classes.rglob('*.class'):
            name=p.relative_to(classes).as_posix()
            if (name.startswith('org/lwjgl/openal/'))!=(module=='lwjgl-openal'):continue
            entries[name]=p.read_bytes();changed.append(name)
        jar=out/(module+'-orbis-game-3.4.3.jar')
        with zipfile.ZipFile(jar,'x',zipfile.ZIP_DEFLATED) as z:
            for n,b in sorted(entries.items()):
                info=zipfile.ZipInfo(n,(2026,11,2,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,b)
        outputs.append(dict(module=module,jar=bind(jar),upstream=bind(original),changedEntries=changed))
    outputs.append(next(r for r in core['jars'] if r['module']=='lwjgl-vulkan'))
    report('minecraft263-java-bindings-v1.json',dict(schema=1,status='explicit_game_native_scopes_compiled',outputDirectory=str(out),jars=outputs,sources=[bind(p) for p in [librarySource,orbisSource,alteredAlc]],commands=commands,ps4Executed=False))
if __name__=='__main__':main()
