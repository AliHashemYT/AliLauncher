"""AliLauncher - created and maintained by AliHashemYT. 2.69 SDL input for game25: the controller can belong to Controlify.

On top of the 2.66 source (native/mega266/build_sdl_input.py):
- Button numbers. SDL numbers a virtual gamepad's buttons without gaps in button_mask order, but the code
  set them by their gamepad index. The pad has no Share/PS button in that list, so Options and everything after
  it arrived as the wrong button (Options as R3, L1 as D-pad up, D-pad down as D-pad right, ...). Nobody saw it because nothing opened
  the SDL gamepad until now. The buttons are now set in the same gapless order.
- Handover. The controls the player has today are this file turning the pad into keys and mouse. While the
  hint ALILAUNCHER_PAD_OWNER is "1" (set by the controller mod while Controlify has the pad) that stops, with
  every held key released, so a press does not act twice. It resumes as soon as the hint is gone.
  ALILAUNCHER_PAD_HANDOVER="1" tells the controller mod that this build can do that.

usage: python build_sdl_input.py [--source-only FOLDER]
Writes only under G:/OrbisCraft-Builds/controller269/sdl-input/; receipt.json there has the fields of
artifacts/sdl-input-266.json, so build_game25.py can read it in its place."""
import json, shutil, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'launcher-v251'))
from common import ROOT, LLVM, bind, run
BASE = Path('G:/OrbisCraft-Builds/controller269/sdl-input')

EDITS = [
    ('desc.name="DualShock 4 (native Orbis)";desc.naxes=6;desc.nbuttons=SDL_arraysize(buttons);',
     'desc.name="DualShock 4 (native Orbis)";desc.naxes=6;desc.nbuttons=0;'),
    ('if(buttons[n])desc.button_mask|=1u<<n;',
     'if(buttons[n]){desc.button_mask|=1u<<n;desc.nbuttons++;}'),
    ('    for(unsigned n=0;n<SDL_arraysize(buttons);n++)SDL_SetJoystickVirtualButton(joystick,n,(state.buttons&buttons[n])!=0);',
     '    // 2.69: SDL maps virtual buttons without gaps, in button_mask order.\n'
     '    int target=0;for(unsigned n=0;n<SDL_arraysize(buttons);n++)if(buttons[n])SDL_SetJoystickVirtualButton(joystick,target++,(state.buttons&buttons[n])!=0);'),
    ('    if(joystick){for(unsigned i=0;i<SDL_arraysize(buttons);i++)SDL_SetJoystickVirtualButton(joystick,i,false);',
     '    if(joystick){int target=0;for(unsigned i=0;i<SDL_arraysize(buttons);i++)if(buttons[i])SDL_SetJoystickVirtualButton(joystick,target++,false);'),
    ('static bool vanilla_devices;\n', 'static bool vanilla_devices,vanilla_handover,vanilla_announced;\n'),
    ('    if(!state.connected&&vanilla_devices){', '    if(!state.connected&&!vanilla_handover&&vanilla_devices){'),
    ('extern "C" void AliSDL_PumpInput(SDL_Window* window){\n',
     'extern "C" void AliSDL_PumpInput(SDL_Window* window){\n'
     '    // 2.69: the controller mod may take the pad over for Controlify.\n'
     '    if(!vanilla_announced)vanilla_announced=SDL_SetHint("ALILAUNCHER_PAD_HANDOVER","1");\n'
     '    vanilla_handover=SDL_GetHintBoolean("ALILAUNCHER_PAD_OWNER",false);\n'),
    ('    ali263pad::State state={vanilla_connected,b,', '    ali263pad::State state={vanilla_connected&&!vanilla_handover,b,'),
    ('    ali263pad::State none={false,0,128,128,128,128,0,0};vanilla_events(',
     '    vanilla_handover=false;vanilla_announced=false;\n    ali263pad::State none={false,0,128,128,128,128,0,0};vanilla_events('),
]

def patched(text):
    for a, b in EDITS:
        assert text.count(a) == 1, (text.count(a), a)
        text = text.replace(a, b)
    return text

def main():
    old = json.loads((ROOT / 'artifacts/sdl-input-266.json').read_text(encoding='utf8'))
    src, archive_in = Path(old['source']['path']), Path(old['archive']['path'])
    assert bind(src)['sha256'] == old['source']['sha256'] and bind(archive_in)['sha256'] == old['archive']['sha256']
    text = patched(src.read_text(encoding='utf8'))
    if '--source-only' in sys.argv:
        out = Path(sys.argv[sys.argv.index('--source-only') + 1]); out.mkdir(parents=True, exist_ok=True)
        (out / 'SDL_orbisinput.cpp').write_text(text, encoding='utf8'); return
    out = BASE / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ'); out.mkdir(parents=True)
    new_src, obj, archive = out / 'SDL_orbisinput.cpp', out / 'SDL_orbisinput.cpp.o', out / 'libsdl3-game25.a'
    new_src.write_text(text, encoding='utf8')
    cmd = list(old['commands'][0]['command'])
    cmd[cmd.index('-c') + 1] = str(new_src); cmd[cmd.index('-o') + 1] = str(obj)
    steps = [run(cmd, out, 'compile-controller-input')]
    shutil.copyfile(archive_in, archive); archive.chmod(0o666)
    steps.append(run([LLVM / 'llvm-ar.exe', 'r', archive, obj], out, 'replace-input-member'))
    t = lambda a: subprocess.check_output([LLVM / 'llvm-ar.exe', 't', a], text=True).splitlines()
    assert t(archive_in) == t(archive)
    undefined = lambda o: {l.split()[-1] for l in subprocess.check_output([LLVM / 'llvm-nm.exe', '-u', o], text=True).splitlines() if l.strip()}
    new = sorted(undefined(obj) - undefined(Path(old['outputDirectory']) / 'SDL_orbisinput.cpp.o'))
    linked = {l.split()[-1] for l in Path('G:/OrbisCraft-Builds/minecraft-game25-268/run-20261215T002900208312Z/final-symbols.log').read_text(encoding='utf8', errors='replace').splitlines() if l.split()}
    assert set(new) <= linked, set(new) - linked
    receipt = dict(schema=1, outputDirectory=str(out), source=bind(new_src), baseSource=bind(src), archive=bind(archive),
                   baseArchive=old['baseArchive'], previousArchive=bind(archive_in), newImports=new, commands=steps, physicalTested=False)
    for p in (out / 'receipt.json', BASE / 'sdl-input-269.json'): p.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf8')
    print(json.dumps({k: receipt[k] for k in ('archive', 'newImports')}, indent=1))

if __name__ == '__main__': main()
