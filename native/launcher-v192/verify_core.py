from common import ROOT,HERE,LLVM,bind
from pathlib import Path
from datetime import datetime,timezone
import subprocess,json
out=Path('H:/PS4-Java-Builds/launcher-core-reference-1.92')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
seed=json.loads((ROOT/'artifacts/native-fabric-seed-1.87-v3.json').read_text());preset=(Path(seed['packageRoot'])/'runtime/fabric/default-mods').as_posix()
hostStore=out/'host_store.cpp';original=(HERE/'core/store.cpp').read_text();assert original.count('/app0/runtime/fabric/default-mods')==2;config=(Path(seed['packageRoot'])/'runtime/fabric/default-config').as_posix();hostStore.write_text(original.replace('/app0/runtime/fabric/default-mods',preset).replace('/app0/runtime/fabric/default-config',config))
cmd=[LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',HERE/'core','-I',HERE/'input','-I',ROOT/'native/lwjgl/glfw/devices',hostStore,HERE/'core/ui.cpp',HERE/'core/catalog_ui.cpp',HERE/'core/account.cpp',HERE/'core/r4_bridge.cpp',HERE/'input/model.cpp',HERE/'reference_core.cpp','-o',out/'reference.exe']
# Host model for the OS boundary only; real SaveData remains a physical acceptance gate.
stub=out/'platform_stub.cpp';stub.write_text('extern "C" { static bool on=true; bool orbiscraft_platform_session_enabled(){return on;} int orbiscraft_platform_session_preference(bool v){on=v;return 0;} int orbiscraft_platform_session_forget(){return 0;} }')
cmd.insert(-2,stub)
commands=[]
cmd[1:1]=['-I',HERE/'auth','-include','errno.h','-include',HERE/'core/host_posix.h']
for c,label in [(cmd,'compile'),([out/'reference.exe',(out/'state').as_posix(),ROOT/'native/launcher-v185/assets/font.bin'],'execute')]:
 r=subprocess.run(list(map(str,c)),cwd=out,capture_output=True,text=True);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=list(map(str,c)),exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log)
print(json.dumps(dict(status='PC_only',commands=commands,image=bind(out/'core-reference.ppm'))))
(out/'receipt.json').write_text(json.dumps(dict(schema=1,status='PC_only_actual_core_UI_store_actions',commands=commands,physicalPs4Verified=False,fixturePathMapping={'from':'/app0/runtime/fabric/default-mods','to':preset},targetSource=bind(HERE/'core/store.cpp'),hostSource=bind(hostStore)),indent=2)+'\n')
print(out/'receipt.json')
