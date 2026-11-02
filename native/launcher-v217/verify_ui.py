from common import ROOT,HERE,LLVM,bind
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess
target=ROOT/'artifacts/launcher-core-actions-reference-2.17-v2.json';assert not target.exists()
out=Path('G:/OrbisCraft-Builds/launcher-core-reference-2.17')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
pack=json.loads((ROOT/'artifacts/fabulously-optimized-seed-1.96-v1.json').read_text());fo=(Path(pack['packageRoot'])/'runtime/fabric/fabulously-optimized-5.2.8').as_posix()
original=(HERE/'core/store.cpp').read_text();assert original.count('/app0/runtime/fabric/fabulously-optimized-5.2.8')==1
resource=json.loads((ROOT/'artifacts/fabric-resource-pool-1.94-v1.json').read_text());ready=(Path(resource['packageRoot'])/'runtime/fabric/ready.ini').as_posix();assert Path(ready).is_file()
template=json.loads((ROOT/'artifacts/launcher-standard-template-2.15-v1.json').read_text());row=template['files'][0];overlay=Path(row['path'])
for part in Path(row['relative']).parts:overlay=overlay.parent
host=out/'store.cpp';host.write_text(original.replace('/app0/runtime/fabric/fabulously-optimized-5.2.8',fo).replace('/app0/runtime/fabric/ready.ini',ready).replace('/app0/launcher/templates/fabric-1.20.1-standard',overlay.as_posix()))
stub=out/'platform.cpp';stub.write_text('extern "C" { static bool enabled=true; bool orbiscraft_platform_session_enabled(){return enabled;} int orbiscraft_platform_session_preference(bool v){enabled=v;return 0;} int orbiscraft_platform_session_forget(){return 0;} }')
commands=[]
def run(c,label):
 c=list(map(str,c));p=subprocess.run(c,cwd=out,capture_output=True,text=True,errors='replace',timeout=180);log=out/(label+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);print(label+' passed',flush=True)
core=HERE/'core';files=[host,core/'ui.cpp',core/'ui_layout.cpp',core/'catalog_ui.cpp',core/'account.cpp',core/'r4_bridge.cpp',HERE/'input/model.cpp',HERE/'reference_ui.cpp',stub]
run([LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',core,'-I',HERE/'input','-I',HERE/'auth','-I',ROOT/'native/lwjgl/glfw/devices','-include','errno.h','-include',core/'host_posix.h',*files,'-o',out/'reference.exe'],'compile-actual-native-layout-input-ui-store')
run([out/'reference.exe',(out/'state').as_posix(),ROOT/'native/launcher-v185/assets/font.bin'],'execute-native-profile-content-input-and-save-isolation')
from PIL import Image
images=[]
for name in ['library','profile','browse','content','loading']:
 p=out/(name+'.png');Image.open(out/(name+'.ppm')).save(p);images.append(bind(p))
bp=ROOT/'artifacts/native-launcher-build-2.17-v2.json'
target.write_text(json.dumps(dict(schema=1,status='PC_actual_current_native_render_layout_input_store_actions_executed',build=bind(bp),newBuildNotYetCompiled=False,outputDirectory=str(out),commands=commands,images=images,sources=[bind(p)for p in files if p!=stub],fixtureOnlyPathMapping={"pack":fo,"ready":ready},worldSentinelPreserved=True,defaultPackActualJarCount=49,physicalPs4Verified=False),indent=2)+'\n');print(target)
