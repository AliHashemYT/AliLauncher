"""Compile actual Orbis adapters, and execute multimodal model plus real r4 bridge/store."""
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,subprocess
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
DEVICES=ROOT/'native/lwjgl/glfw/devices';R4=ROOT/'native/launcher-v185/r4'
def bind(p):
 p=Path(p).resolve()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def main():
 out=Path('G:/OrbisCraft-Builds/native-launcher-input-2.13')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 commands=[]
 def run(cmd,label):
  cmd=list(map(str,cmd));r=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',errors='replace',cwd=out,timeout=180)
  log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=cmd,exitCode=r.returncode,log=bind(log)));print(label,r.returncode,flush=True)
  assert not r.returncode,log.read_text()
 include=['-I',HERE,'-I',R4,'-I',DEVICES]
 run([LLVM/'clang++.exe','-std=c++17','-O2','-static',*include,HERE/'model.cpp',HERE/'r4_bridge.cpp',R4/'store.cpp',R4/'ui.cpp',HERE/'reference.cpp','-o',out/'reference.exe'],'compile-host-actual-model-r4-store-ui')
 run([out/'reference.exe',(out/'state').as_posix(),ROOT/'native/launcher-v185/assets/font.bin'],'execute-host-input-reference')
 run([LLVM/'clang++.exe','-std=c++17','-O2','-static','-DORBISCRAFT_INPUT_REFERENCE',*include,HERE/'model.cpp',HERE/'orbis_input.cpp',HERE/'physical_reference.cpp','-o',out/'physical-reference.exe'],'compile-actual-Orbis-adapter-host-firmware-fixture')
 run([out/'physical-reference.exe'],'execute-actual-Orbis-retry-ownership-fixture')
 sdk=ROOT/'.deps/openorbis-0.5.4'
 flags=['--target=x86_64-pc-freebsd12-elf','-fPIC','-fno-stack-protector','-D__ORBIS__=1','-D_GNU_SOURCE=1','-isysroot',sdk,'-isystem',sdk/'include','-isystem',sdk/'include/c++/v1','-std=c++17','-O2',*include]
 objects=[]
 for name in ['model','orbis_input','r4_bridge']:
  obj=out/(name+'.o');run([LLVM/'clang++.exe',*flags,'-c',HERE/(name+'.cpp'),'-o',obj],'compile-orbis-'+name);objects.append(bind(obj))
 # The physical game readers/keyboard loader are already linked by the working engine.
 symbols=subprocess.check_output([str(LLVM/'llvm-nm.exe'),'-u',str(out/'orbis_input.o')],text=True)
 assert 'ps4java_glfw_read_orbis_keyboard' in symbols and 'ps4java_glfw_read_orbis_mouse' in symbols
 result=dict(schema=1,status='PC_passed_actual_input_model_r4_bridge_and_Orbis_HID_compile',outputDirectory=str(out),commands=commands,objects=objects,sources=[bind(p)for p in HERE.glob('*')if p.suffix in ['.h','.cpp','.py']],image=bind(out/'native-input.ppm'),usesProvenGameFirmwareHidReaders=True,physicalPS4Tested=False,hotplugPhysicallyVerified=False,unicodeStorageVerified=True,nativeFontGlyphCoverage='ASCII fallback glyphs only',controllerRegressionPhysicallyVerified=False)
 target=ROOT/'artifacts/native-launcher-input-reference-2.13-v1.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(target)
if __name__=='__main__':main()
