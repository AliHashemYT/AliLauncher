"""Link a private C2 game target from the recorded C1 game and repaired C2 core.

AliLauncher — created and maintained by AliHashemYT. Work exclusively on new
objects. A failed link is useful evidence and never enables a launcher profile.
"""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'native/launcher-v251'))
from common import LLVM, bind, output, run, report
import c2_embed


def read(name):
    return json.loads((ROOT/'artifacts'/name).read_text())


def main():
    front = read('alilauncher-dev251-build-v1.json')
    prx = read('alilauncher-c2-prx252.json')
    game = read('native-launcher-build-2.27-v8.json')
    repaired = read('alilauncher-c2-runtime252.json')['patchedCore']
    assert bind(repaired['path']) == repaired
    core = json.loads(Path(repaired['path']).read_text())
    assert bind(core['archive']['path']) == core['archive']
    out = output('alilauncher-c2-game253')
    print(out,flush=True)
    link = list(front['commands'][-1]['command'])
    assert '--no-undefined' in link
    baseline = {Path(row['path']).name:row for row in front['retainedLinkProviders']}
    def replace(name, value):
        row = baseline[name]
        assert link.count(row['path']) == 1 and bind(row['path']) == row
        link[link.index(row['path'])] = str(value)
    # The application archives contain a second guard implementation.
    # Select the runtime's genuine guard without modifying either input.
    audio = 'liborbis-compat-audio.a'
    copy = out/audio
    shutil.copyfile(baseline[audio]['path'],copy)
    run([LLVM/'llvm-ar.exe','d',copy,'orbis_cxa_guard.o'],out,'single-guard-provider')
    replace(audio,copy)
    old_archive = baseline['libhotspot-orbis-c1-metadata.a']['path']
    archive = out/'embedded-c2.a'
    libdir = Path(prx['elf']['path']).parent
    helpers = c2_embed.prepare(core, archive, old_archive, libdir, out, LLVM, bind, run)
    replace('libhotspot-orbis-c1-metadata.a',archive)
    replace('zero_bootstrap_gpu.o',c2_embed.bootstrap(game,out,run))
    # Use the AMD64 assembly from the same runtime that passed on the console.
    libdir = Path(prx['elf']['path']).parent
    idx = link.index(str(archive))
    link[idx:idx] = [str(p) for p in helpers]
    link[idx:idx] = [str(libdir/n) for n in ('bsd_orbis_x86_64.o','safefetch_orbis_x86_64.o')]
    # JNI telemetry enters the VM and reads Method/nmethod. It must use the
    # C2 build configuration even if the names of outward JNI methods match.
    flags = core['units'][0]['command']
    flags = flags[:flags.index('-c')]
    srcdir = Path(baseline['game_status.o']['path']).parent
    for name,src in [('game_status',srcdir/'game_status.cpp'),('dispatch',srcdir/'dispatch.cpp'),
                     ('status',ROOT/'native/hotspot-c1-validation-v8/status.cpp')]:
        if name == 'game_status':
            text = src.read_text().replace('is_compiled_by_c1()', 'is_compiled_by_c2()')
            text = text.replace('CompLevel_simple','CompLevel_full_optimization').replace(
                'actualGameMethodCompiledByC1','actualGameMethodCompiledByC2').replace(
                'OpenJDK17_x86_C1','OpenJDK17_x86_C2').replace('c1GameIntegration','c2GameIntegration')
            src = out/'game_status.cpp'
            src.write_text(text)
        obj = out/(name+'.o')
        run([*flags,'-I',srcdir,'-I',ROOT/'native/minecraft-c1-v183','-I',ROOT/'native/ps4',
             '-c',src,'-o',obj],out,'compile-C2-ABI-'+name)
        replace(name+'.o',obj)
    link = [p for p in link if not p.startswith('--Map=')]
    link[link.index('-o')+1] = str(out/'game-c2.elf')
    frontend=read('frontend253.json')
    assert bind(frontend['executable']['path'])==frontend['executable']
    link=[frontend['replacements'].get(p,p) for p in link]
    step=run(link,out,'strict-game-link')
    report('game-c2-253.json',dict(executable=bind(out/'game-c2.elf'),link=step,core=repaired,objects=[bind(p) for p in helpers],physicalTested=False))


if __name__ == '__main__':
    main()
