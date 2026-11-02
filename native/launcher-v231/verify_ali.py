from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,os
from common import ROOT,HERE,LLVM,bind
out=Path('G:/OrbisCraft-Builds/alilauncher-reference-231')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
baseline=json.loads((ROOT/'artifacts/alilauncher-build-2.30.json').read_text(encoding='utf8'));commands=[]
def run(c,label,env=None):
 p=subprocess.run(list(map(str,c)),cwd=out,env=env,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=180);log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf8');commands.append(dict(command=list(map(str,c)),exitCode=p.returncode,log=bind(log)));print(label,p.returncode,flush=True)
 if p.returncode:print(p.stdout+p.stderr);raise SystemExit(p.returncode)
jdk=ROOT/'.deps/jdk-17.0.16+8/bin';classes=out/'classes'
run([jdk/'javac.exe','--release','17','-encoding','UTF-8','-cp',baseline['observerJar']['path'],'-d',classes,*[HERE/'services'/f for f in ['LauncherServicesWorker.java','ContentLibrary.java','ContentReference.java','ServicesReference.java']]],'compile-service')
run([jdk/'java.exe','-ea','-cp',str(classes)+';'+baseline['observerJar']['path'],'org.ps4java.services.ContentReference',out/'content-state'],'execute-content-acceptance')
run([jdk/'java.exe','-ea','-cp',str(classes)+';'+baseline['observerJar']['path'],'org.ps4java.services.ServicesReference',out/'service-regression'],'execute-existing-service-regressions')
pack=json.loads((ROOT/'artifacts/fabulously-optimized-seed-1.96-v1.json').read_text());fo=(Path(pack['packageRoot'])/'runtime/fabric/fabulously-optimized-5.2.8').as_posix();resource=json.loads((ROOT/'artifacts/fabric-resource-pool-1.94-v1.json').read_text());ready=(Path(resource['packageRoot'])/'runtime/fabric/ready.ini').as_posix()
template=json.loads((ROOT/'artifacts/launcher-standard-template-2.15-v1.json').read_text());row=template['files'][0];overlay=Path(row['path'])
for part in Path(row['relative']).parts:overlay=overlay.parent
host=out/'store.cpp';host.write_text((HERE/'core/store.cpp').read_text(encoding='utf8').replace('/app0/runtime/fabric/fabulously-optimized-5.2.8',fo).replace('/app0/runtime/fabric/ready.ini',ready).replace('/app0/launcher/templates/fabric-1.20.1-standard',overlay.as_posix()),encoding='utf8')
stub=out/'platform.cpp';stub.write_text('extern "C" { static bool enabled=true; bool orbiscraft_platform_session_enabled(){return enabled;} int orbiscraft_platform_session_preference(bool v){enabled=v;return 0;} int orbiscraft_platform_session_forget(){return 0;} }',encoding='utf8')
core=HERE/'core';files=[host,*[core/f for f in ['ui.cpp','ui_layout.cpp','ali_actions.cpp','artwork.cpp','catalog_ui.cpp','account.cpp','r4_bridge.cpp']],HERE/'input/model.cpp',HERE/'reference_ali.cpp',stub]
run([LLVM/'clang++.exe','-std=c++17','-O2','-static','-pthread','-I',core,'-I',HERE/'input','-I',HERE/'auth','-I',ROOT/'native/lwjgl/glfw/devices','-I',HERE/'third_party/stb','-include','errno.h','-include',core/'host_posix.h',*files,'-o',out/'reference.exe'],'compile-native-ui')
env=dict(os.environ,ALILAUNCHER_ASSETS=str(HERE/'assets'));run([out/'reference.exe',(out/'ui-state').as_posix(),HERE/'assets/font.bin'],'execute-native-ui',env)
run([LLVM/'clang++.exe','-std=c++17','-O2','-static','-pthread','-I',core,'-I',HERE/'input','-I',HERE/'auth','-I',ROOT/'native/lwjgl/glfw/devices','-I',HERE/'third_party/stb','-idirafter',ROOT/'.deps/openorbis-0.5.4/include','-include','errno.h','-include',core/'host_posix.h',*files[:-2],HERE/'input/touchpad.cpp',HERE/'reference_touchpad.cpp',stub,'-o',out/'touchpad.exe'],'compile-touchpad-ui')
run([out/'touchpad.exe',(out/'touchpad-state').as_posix()],'execute-touchpad-and-cursor')
run([LLVM/'clang++.exe','-std=c++17','-O2','-static','-pthread','-I',core,'-I',HERE/'input','-I',HERE/'auth','-I',ROOT/'native/lwjgl/glfw/devices','-I',HERE/'third_party/stb','-include','errno.h','-include',core/'host_posix.h',*files[:-2],HERE/'reference_layout.cpp',stub,'-o',out/'layout.exe'],'compile-full-native-layout')
run([out/'layout.exe',(out/'layout-state').as_posix(),HERE/'assets/font.bin'],'execute-all-page-geometry-and-render',env)
from verify_preflight import verify
preflight=verify(baseline,out,run)
from PIL import Image
images=[]
for name in ['library','content','create','cursor-720','cursor-1080']:
 p=out/(name+'.png');Image.open(out/(name+'.ppm')).save(p);images.append(bind(p))
for raw in sorted(out.glob('layout-*.ppm')):
 p=raw.with_suffix('.png');Image.open(raw).save(p);images.append(bind(p))
report=dict(schema=1,app='AliLauncher by AliHashemYT',baseline=bind(ROOT/'artifacts/alilauncher-build-2.30.json'),outputDirectory=str(out),commands=commands,images=images,physicalPS4Verified=False,scope='PC execution of actual native C++ renderer/input/store and Java content services; fixture metadata is not PS4 mod verification')
report['gamePreflight']=preflight
target=ROOT/'artifacts/alilauncher-reference-2.31.json';target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(target)
