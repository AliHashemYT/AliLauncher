from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,os,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def bind(p):
 p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
out=Path('D:/PS4-Java-Builds/c1-jni-error-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';jdk=ROOT/'.deps/jdk-17.0.16+8/include';env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','');commands=[]
def run(c,name):
 c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=90);p=out/(name+'.log');p.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(p)));assert not r.returncode,str(p);return r.stdout
exe=out/'reference.exe';run([llvm/'clang++.exe','-std=c++17','-O2','-I',jdk,'-I',jdk/'win32',HERE/'mock_jni.cpp',HERE/'session.cpp','-o',exe],'compile-actual-jni-session-with-error-model');text=run([exe],'jni-all-errors');assert 'C1_JNI_ERROR_CASES 19' in text
target=ROOT/'artifacts/c1-jni-error-reference-v1.json';assert not target.exists();target.write_text(json.dumps(dict(schema=1,status='19_actual_JNI_harness_error_and_cleanup_cases_passed',sources=[bind(__file__),bind(HERE/'mock_jni.cpp'),bind(HERE/'session.cpp')],commands=commands,cases=19,scope='Injected JNI contract and pending-exception cleanup tests only; no target VM or compiled method executed.'),indent=2)+'\n',encoding='utf-8');print(target)
