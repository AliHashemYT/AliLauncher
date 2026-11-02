"""AliLauncher — created and maintained by AliHashemYT. Actual UI regression."""
from pathlib import Path
from datetime import datetime,timezone
import subprocess,json,hashlib,os
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;BASE=ROOT/'native/launcher-v231';LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';SDK=ROOT/'.deps/openorbis-0.5.4'
out=Path('G:/OrbisCraft-Builds/credits-ui')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[]
def bind(p):
 p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def run(c,label,env=None):
 c=list(map(str,c));r=subprocess.run(c,cwd=out,capture_output=True,text=True,encoding='utf8',errors='replace',env=env,timeout=180);log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));print(label,r.returncode,flush=True)
 if r.returncode:raise RuntimeError(str(log))
core=BASE/'core';over=HERE/'core'
stub=out/'platform.cpp';stub.write_text('extern "C" { bool orbiscraft_platform_session_enabled(){return true;} int orbiscraft_platform_session_preference(bool){return 0;} int orbiscraft_platform_session_forget(){return 0;} }',encoding='utf8')
files=[core/'store.cpp',over/'ui.cpp',over/'ui_layout.cpp',over/'r4_bridge.cpp',*[core/n for n in ['ali_actions.cpp','artwork.cpp','catalog_ui.cpp','account.cpp']],BASE/'input/model.cpp',HERE/'reference.cpp',stub]
run([LLVM/'clang++.exe','-std=c++17','-O2','-static','-pthread','-I',over,'-I',core,'-I',BASE/'input','-I',BASE/'auth','-I',ROOT/'native/lwjgl/glfw/devices','-I',BASE/'third_party/stb','-include','errno.h','-include',core/'host_posix.h',*files,'-o',out/'about-reference.exe'],'compile-host-actual-native-ui')
run([out/'about-reference.exe',(out/'isolated-ui-state').as_posix(),BASE/'assets/font.bin'],'execute-40-layout-states-and-About-actions',dict(os.environ,ALILAUNCHER_ASSETS=str(BASE/'assets')))
text=Path(commands[-1]['log']['path']).read_text(encoding='utf8');assert 'ABOUT_ACTUAL_NATIVE_UI_PC_PASS' in text and '40 native page states' in text
for name in ['ui.cpp','ui_layout.cpp','r4_bridge.cpp']:
 run([LLVM/'clang++.exe','--target=x86_64-pc-freebsd12-elf','-std=c++17','-O2','-D__ORBIS__=1','-D__PS4__=1','-D_GNU_SOURCE=1','-D_BSD_SOURCE=1','-fPIC','-fno-stack-protector','-fno-exceptions','-fno-rtti','-nostdinc++','-isysroot',SDK,'-isystem',SDK/'include','-isystem',SDK/'include/c++/v1','-I',over,'-I',core,'-I',BASE/'input','-I',BASE/'auth','-I',ROOT/'native/lwjgl/glfw/devices','-include','errno.h','-c',over/name,'-o',out/(name+'.o')],'compile-Orbis-'+name)
from PIL import Image
image=out/'about-credits.png';Image.open(out/'layout-about-credits.ppm').save(image)
result=dict(schema=1,status='PC_actual_native_About_UI_input_and_40_layout_states_passed_Orbis_units_compiled',commands=commands,image=bind(image),
 sources=[bind(p) for p in [*over.iterdir(),HERE/'reference.cpp']],frozenBaselineModified=False,packaged=False,physicalPs4Verified=False)
(ROOT/'artifacts/credits-ui-reference-v1.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(image)
