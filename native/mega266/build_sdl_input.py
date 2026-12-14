"""AliLauncher by AliHashemYT. 2.66 SDL input for game25: Shift, Ctrl, Alt and GUI reach Minecraft.

The PS4 keyboard reports modifiers only as a bitmask (HID byte 0), never in the key array. The GLFW path
(1.20.1) already turns bit n into usage 224+n (native/lwjgl/glfw/devices/hid_hooks.c); the SDL path (26.x)
did not, so Shift (sneak), Ctrl (sprint) and Alt never arrived. This adds those usages to the sample before
the shared keyboard model sees it, in a copy of the 2.62 SDL_orbisinput.cpp, compiled with the 2.62 command
and put into a copy of the 2.62 SDL archive. Nothing else in the archive changes.
"""
import json, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'launcher-v251'))
from common import ROOT, LLVM, bind, output, report, run

ANCHOR = '    model.keyboardSample(keyboard,kc,now,ps4java_glfw_orbis_key_char,&hid,events);'
PATCH = ('    // 2.66: modifier bits -> usages 224..231 (LCtrl LShift LAlt LGUI RCtrl RShift RAlt RGUI), as the GLFW path does.\n'
         '    if(!kc&&keyboard.modifiers<=255)for(unsigned bit=0;bit<8;bit++)if(keyboard.modifiers&(1u<<bit)){\n'
         '        bool present=false;for(unsigned i=0;i<keyboard.count&&i<32;i++)if(keyboard.usages[i]==224+bit)present=true;\n'
         '        if(!present&&keyboard.count<32)keyboard.usages[keyboard.count++]=uint16_t(224+bit);}\n')

def main():
    old = json.loads((ROOT / 'artifacts/minecraft263-game262.json').read_text(encoding='utf8'))
    base = Path(old['outputDirectory'])
    src = base / 'SDL_orbisinput.cpp'
    archive_in = base / 'libsdl3-game263.a'
    cmd = list(next(c['command'] for c in old['commands'] if 'compile-frame-timed-input' in c['log']['path']))
    out = output('alilauncher-sdl-input266')
    print(out, flush=True)
    text = src.read_text(encoding='utf8')
    assert text.count(ANCHOR) == 1
    text = text.replace(ANCHOR, PATCH + ANCHOR)
    new_src = out / 'SDL_orbisinput.cpp'
    new_src.write_text(text, encoding='utf8')
    obj = out / 'SDL_orbisinput.cpp.o'
    cmd[cmd.index('-c') + 1] = str(new_src)
    cmd[cmd.index('-o') + 1] = str(obj)
    steps = [run(cmd, out, 'compile-modifier-input')]
    assert not steps[-1]['exitCode'], steps[-1]['log']['path']
    archive = out / 'libsdl3-game25.a'
    shutil.copyfile(archive_in, archive)
    archive.chmod(0o666)
    steps.append(run([LLVM / 'llvm-ar.exe', 'r', archive, obj], out, 'replace-input-member'))
    assert not steps[-1]['exitCode']
    t = lambda a: subprocess.check_output([LLVM / 'llvm-ar.exe', 't', a], text=True).splitlines()
    assert t(archive_in) == t(archive)
    report('sdl-input-266.json', dict(schema=1, outputDirectory=str(out), source=bind(new_src), baseSource=bind(src),
           archive=bind(archive), baseArchive=bind(archive_in), commands=steps, physicalTested=False))

if __name__ == '__main__':
    main()
