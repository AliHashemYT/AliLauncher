"""AliLauncher by AliHashemYT. Native storage with injected OS mount provider."""
from pathlib import Path
import argparse,subprocess,json,os
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);state=out/'regular-file-fixture';state.mkdir()
 compiler=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe';exe=out/'storage-reference.exe';source=ROOT/'.deps/openjdk17-bsd/src/java.base'
 commands=[('compile',[compiler,'-std=c++17','-O2','-static','-UNDEBUG','-I',HERE/'auth','-I',ROOT/'native/launcher-v231/core','-I',source/'share/native/include','-I',source/'unix/native/include',HERE/'auth/StorageReference.cpp','-o',exe]),('execute',[exe,state])]
 rows=[]
 for name,cmd in commands:
  r=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,encoding='utf8',errors='replace',timeout=90);log=out/(name+'.log');log.write_text(r.stdout+r.stderr,encoding='utf8',newline='\n');rows.append(dict(step=name,exitCode=r.returncode))
  if r.returncode:raise RuntimeError(str(log))
  if name=='execute':assert 'SCOPED_NATIVE_STORAGE_PC_PASS' in r.stdout
 (out/'result.json').write_text(json.dumps(dict(status='PC_actual_transaction_code_passed_with_injected_mount',steps=rows,physicalPs4=False,encryptionProven=False,noFollowProven=False),indent=2)+'\n',encoding='utf8',newline='\n');print('SCOPED_NATIVE_STORAGE_PC_PASS physicalPs4=false encryptionProven=false')
if __name__=='__main__':main()
