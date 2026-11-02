from pathlib import Path
from datetime import datetime,timezone
import sys,json,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import ROOT,HERE,LLVM,bind
out=Path('G:/OrbisCraft-Builds/launcher-platform-storage-2.24')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
headers=out/'include/orbis';headers.mkdir(parents=True)
sdk=ROOT/'.deps/openorbis-0.5.4/include/orbis'
# Use real public SaveData declarations and structure layout; mock only OS implementation.
for name in ['SaveData.h','_types/save_data.h']:
 p=headers/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((sdk/name).read_bytes())
(headers/'Sysmodule.h').write_text('#pragma once\ntypedef int OrbisSysModuleInternal;\n#define ORBIS_SYSMODULE_INTERNAL_SAVE_DATA ((int)0x8000000f)\nextern "C" int32_t sceSysmoduleLoadModuleInternal(OrbisSysModuleInternal);\n')
(headers/'UserService.h').write_text('#pragma once\nextern "C" int32_t sceUserServiceGetInitialUser(int32_t*);\n')
jdk=ROOT/'.deps/jdk-17.0.16+8/include';commands=[]
for command,label in [([LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',out/'include','-I',jdk,'-I',jdk/'win32','-I',HERE/'core',HERE/'auth/PlatformNativeReference.cpp','-o',out/'reference.exe'],'compile'),([out/'reference.exe'],'execute')]:
 command=list(map(str,command));r=subprocess.run(command,capture_output=True,text=True,timeout=60);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=command,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(label+' passed',flush=True)
target=ROOT/'artifacts/launcher-platform-storage-reference-2.24-v2.json';assert not target.exists();target.write_text(json.dumps(dict(schema=1,commands=commands,sources=[bind(HERE/'auth/platform_session.cpp'),bind(HERE/'auth/platform_session.h'),bind(HERE/'auth/PlatformNativeReference.cpp')],scope='Actual adapter with host OS/API doubles; not evidence of PS4 SaveData availability or encryption',physicalPs4Verified=False,credentialPersistenceVerified=False),indent=2)+'\n');print(target)
