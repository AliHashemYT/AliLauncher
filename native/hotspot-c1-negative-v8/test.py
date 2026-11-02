"""Compile exact v8 session against injected contracts; never execute a VM."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
out=Path('D:/PS4-Java-Builds/c1-jni-error-reference-v8')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';jdk=ROOT/'.deps/jdk-17.0.16+8/include';env=os.environ.copy();env['PATH']=str(llvm)+os.pathsep+env.get('PATH','');commands=[]
session=ROOT/'native/hotspot-c1-validation-v8/session.cpp';reference=ROOT/'artifacts/hotspot-c1-validation-v8.json';r=json.loads(reference.read_text(encoding='utf-8'));assert bind(session)==next(x for x in r['sources'] if Path(x['path']).name=='session.cpp')
def run(cmd,label):
 cmd=list(map(str,cmd));p=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=90,env=env);log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=cmd,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);return p.stdout
exe=out/'reference.exe';run([llvm/'clang++.exe','-std=c++17','-O2','-include',HERE/'redirect.h','-Dfsync=c1_test_fsync','-I',jdk,'-I',jdk/'win32',session,HERE/'mock_jni.cpp','-o',exe],'compile-exact-v8-session')
result=json.loads(run([exe],'injected-session-contract-cases'));assert result['cases']>150 and result['syntheticOnly'] and not result['targetVmExecuted']
target=ROOT/'artifacts/c1-jni-error-reference-v8.json';assert not target.exists();target.write_text(json.dumps(dict(schema=1,status='exact_v8_session_injected_JNI_guard_cleanup_and_durability_cases_passed',reference=bind(reference),sources=[bind(session),bind(HERE/'mock_jni.cpp'),bind(HERE/'redirect.h'),bind(__file__)],commands=commands,result=result,scope='The exact completed v8 session is compiled unmodified except fsync symbol substitution for deterministic durability errors. Native method/GC/TLS observations are explicitly synthetic contract fixtures. No VM, Java program or PS4 compiled code is executed. Target correctness must come from the actual console collector.'),indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),**result)))
