"""AliLauncher by AliHashemYT: isolated SDL input revision for Vanilla26.3."""
import json,sys,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    out=output('minecraft263-vanilla-input');commands=[]
    old=json.loads((ROOT/'artifacts/sdl3-orbis-library-v5.json').read_text(encoding='utf8'));assert bind(old['archive']['path'])==old['archive']
    row=next(r for r in old['units'] if Path(r['source']['path']).name=='SDL_orbisinput.cpp')
    source=(HERE/'sdl/SDL_orbisinput.cpp').read_text(encoding='utf8')
    source=source.replace('static int pad=-1,user=-1;','static int pad=-1,user=-1;\nstatic OrbisPadData vanilla_state={};static bool vanilla_connected;')
    source=source.replace('if(code||!state.connected){release_pad();return;}','vanilla_state=state;vanilla_connected=!code&&state.connected;\n    if(!vanilla_connected){release_pad();return;}')
    source=source.replace('if(!joystick){','if(!joystick&&(SDL_WasInit(SDL_INIT_JOYSTICK)&SDL_INIT_JOYSTICK)){',1)
    source=source.replace('    for(int i=0;i<6;i++)SDL_SetJoystickVirtualAxis','    if(!joystick)return;\n    for(int i=0;i<6;i++)SDL_SetJoystickVirtualAxis',1)
    source='#define AliSDL_PumpInput AliSDL_PumpInputRaw263\n#define AliSDL_CloseInput AliSDL_CloseInputRaw263\n'+source+'\n#undef AliSDL_PumpInput\n#undef AliSDL_CloseInput\n'+(HERE/'game/gamepad_append.cpp').read_text(encoding='utf8')
    p=out/'SDL_orbisinput.cpp';p.write_text(source,encoding='utf8');obj=out/'SDL_orbisinput.cpp.o'
    c=list(row['command']);c[1:1]=['-I',str(HERE/'game')];c[c.index('-c')+1]=str(p);c[c.index('-o')+1]=str(obj)
    r=run(c,out,'compile-native-Vanilla-DS4-bindings');commands.append(r);assert not r['exitCode'],r['log']['path']
    archive=out/'libsdl3-game263.a';shutil.copyfile(old['archive']['path'],archive)
    r=run([LLVM/'llvm-ar.exe','r',archive,obj],out,'replace-only-game-input-member');commands.append(r);assert not r['exitCode']
    report('minecraft263-input-v1.json',dict(schema=1,status='native_Vanilla_input_compiled_not_PS4_verified',outputDirectory=str(out),archive=bind(archive),baselineArchive=old['archive'],source=bind(p),policy=bind(HERE/'game/gamepad_policy.h'),append=bind(HERE/'game/gamepad_append.cpp'),commands=commands,pollingLimitHz=125,customMinecraftMod=False,existingControlifyPathChanged=False,physicalPs4Tested=False))
if __name__=='__main__':main()
