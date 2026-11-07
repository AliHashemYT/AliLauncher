"""Execute actual native UI actions/geometry. Platform/store boundaries remain stubs."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';base=ROOT/'native/launcher-v231'
out=Path('G:/OrbisCraft-Builds/alilauncher-ui251')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
def bind(p):
 p=Path(p);return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
files=[*[HERE/'core'/n for n in ['ui.cpp','ui_layout.cpp','ali_actions.cpp','catalog_ui.cpp','r4_bridge.cpp']],base/'input/model.cpp',HERE/'reference_usb_ui.cpp']
cmd=list(map(str,[LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',HERE/'core','-I',base/'core','-I',base/'input','-I',ROOT/'native/lwjgl/glfw/devices','-include','errno.h',*files,'-o',out/'reference.exe']))
p=subprocess.run(cmd,cwd=out,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=180);(out/'compile.log').write_text(p.stdout+p.stderr,encoding='utf8')
if p.returncode:print(p.stdout+p.stderr);raise SystemExit(p.returncode)
p=subprocess.run([out/'reference.exe',base/'assets/font.bin'],cwd=out,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=30);(out/'execute.log').write_text(p.stdout+p.stderr,encoding='utf8');print(p.stdout+p.stderr)
if p.returncode:raise SystemExit(p.returncode)
from PIL import Image
images=[]
for source in sorted(out.glob('ui251-*.ppm')):
 target=source.with_suffix('.png');Image.open(source).save(target);images.append(bind(target))
result=json.loads(p.stdout);result.update(schema=1,app='AliLauncher by AliHashemYT',outputDirectory=str(out),sources=[bind(x)for x in dict.fromkeys([*files,*sorted((HERE/'core').glob('*.h')),*sorted((HERE/'core').glob('*.inc')),base/'input/input.h',base/'core/font.h',base/'core/store.h'])],images=images,compiler=bind(LLVM/'clang++.exe'),command=cmd,status='PC_native_ui_actions_passed_not_PS4_acceptance')
p=ROOT/'artifacts/alilauncher-ui251-reference-v1.json';p.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(p)
