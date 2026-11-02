from common import ROOT,HERE,LLVM,bind
from pathlib import Path
from datetime import datetime,timezone
import subprocess,json
b=json.loads((ROOT/'artifacts/native-launcher-build-1.85-v4.json').read_text())
c=next(x['command']for x in b['commands']if '-c'in x['command']and x['command'][x['command'].index('-o')+1]==b['objects']['main']['path'])
out=Path('H:/PS4-Java-Builds/launcher-native-reference-1.86')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
commands=[]
for key,p in [('store',HERE/'core/store.cpp'),('ui',HERE/'core/ui.cpp'),('platform',HERE/'core/platform.cpp'),('services',HERE/'core/services.cpp'),('catalog_ui',HERE/'core/catalog_ui.cpp'),('account',HERE/'core/account.cpp'),('r4_bridge',HERE/'core/r4_bridge.cpp')]:
 cmd=list(c);cmd[0]=str(LLVM/'clang++.exe');cmd=[x.replace('-std=gnu11','-std=c++17')for x in cmd];cmd[cmd.index('-c')+1]=str(p);cmd[cmd.index('-o')+1]=str(out/(key+'.o'))
 while '-include' in cmd:
  at=cmd.index('-include');del cmd[at:at+2]
 cmd[1:1]=['-I',str(HERE/'core'),'-I',str(HERE/'input'),'-I',str(ROOT/'native/lwjgl/glfw/devices'),'-I',str(ROOT/'.deps/openjdk17-bsd/src/java.base/share/native/include'),'-I',str(ROOT/'.deps/openjdk17-bsd/src/java.base/unix/native/include'),'-isystem',str(ROOT/'.deps/openorbis-0.5.4/include/c++/v1')]
 r=subprocess.run(cmd,capture_output=True,text=True);log=out/(key+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=cmd,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(key+' targetcompile passed',flush=True)
(out/'receipt.json').write_text(json.dumps(dict(schema=1,physicalPs4Verified=False,commands=commands),indent=2)+'\n');print(out/'receipt.json')
