from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
out=Path('D:/PS4-Java-Builds/c1-codecache-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
session=json.loads((ROOT/'artifacts/c1-standalone-build-1.65-v3.json').read_text(encoding='utf-8'));llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';commands=[]
def run(c,name):
 c=list(map(str,c));r=subprocess.run(c,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=90);p=out/(name+'.log');p.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(p)));assert not r.returncode,str(p);return r.stdout
obj=out/'cache.o';run([llvm/'clang++.exe','-std=c++17','-O2','-I',session['outputDirectory'],'-I',ROOT/'native/ps4','-include',HERE/'cache_test_redirect.h','-c',HERE/'codecache.cpp','-o',obj],'compile-exact-cache-core')
exe=out/'reference.exe';run([llvm/'clang++.exe','-std=c++17','-O2',HERE/'test_cache.cpp',obj,'-o',exe],'compile-injected-ops')
text=run([exe],'all-cache-policy-cases');cases=[]
for line in text.splitlines():
 _,n,code,body=line.split(' ',3);d=json.loads(body);assert d['code']==int(code);assert (int(n)==0)==(int(code)==0);cases.append(dict(case=int(n),actual=d))
assert len(cases)==8 and not cases[5]['actual']['canaries'] and not cases[4]['actual']['containsQueriedPages'];assert all(not c['actual']['javaHeapExecutable'] for c in cases)
result=dict(schema=1,status='exact_codecache_gate_injected_cleanup_tests_passed',script=bind(__file__),source=bind(HERE/'codecache.cpp'),fixture=bind(HERE/'test_cache.cpp'),redirect=bind(HERE/'cache_test_redirect.h'),cases=cases,commands=commands,hostCases=8,actualPs4RwxPolicyVerified=False,generatedCodeExecuted=False)
target=ROOT/'artifacts/c1-codecache-reference-v1.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),cases=8)))
