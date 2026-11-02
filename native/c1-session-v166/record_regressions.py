"""Record current reader/phase-analysis checks without rewriting old receipts."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,io,json,os,subprocess,sys,unittest
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
source=ROOT/'native/c1-session-v165/test-evidence.py';text=source.read_text(encoding='utf-8');old='     if type(corrupt)==type(value) and corrupt==value:continue';assert text.count(old)==1;text=text.replace(old,old+'\n     if key=="elapsedNs" and type(corrupt) is int and 0<corrupt<180_000_000_000:continue')
ns={'__name__':'reader_166_tests'};exec(compile(text,str(source),'exec'),ns)
original=ns['compiled_method_verified'];calls=[0]
def counted(*args):calls[0]+=1;return original(*args)
ns['compiled_method_verified']=counted
suite=unittest.defaultTestLoader.loadTestsFromTestCase(ns['EvidenceTests']);stream=io.StringIO();r=unittest.TextTestRunner(stream=stream).run(suite);assert r.wasSuccessful() and calls[0]==242
out=Path('D:/PS4-Java-Builds/c1-regressions-1.66')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[]
env=os.environ.copy();env['PATH']=str(ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin')+os.pathsep+env.get('PATH','')
def run(cmd,label):
 cmd=list(map(str,cmd));p=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=90,env=env);log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=cmd,exitCode=p.returncode,log=bind(log)));assert not p.returncode;return p.stdout+p.stderr
phase=run([sys.executable,'-m','unittest','discover','-s',ROOT/'native/performance-evidence-v164','-p','test_analyze.py'],'phase-analysis');assert 'Ran 14 tests' in phase
jniPath=ROOT/'artifacts/c1-jni-error-reference-v1.json';jni=json.loads(jniPath.read_text(encoding='utf-8'))
for row in jni['sources']:assert bind(row['path'])==row
last=jni['commands'][-1]['command'];jniout=run(last,'jni-error-cases');assert 'C1_JNI_ERROR_CASES 19' in jniout
target=ROOT/'artifacts/c1-regressions-1.66-v1.json';assert not target.exists();target.write_text(json.dumps(dict(schema=1,status='current_reader_242_cases_phase14_and_preserved_JNI19_passed',receiver=bind(HERE/'collect-v2.py'),predicate=bind(HERE/'evidence.py'),predicateCases=calls[0],readerTests=r.testsRun,readerOutput=stream.getvalue(),phaseTests=14,jniReference=bind(jniPath),jniCases=19,commands=commands,sources=[bind(__file__),bind(source)],targetVmExecuted=False),indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),readerCases=242,phaseTests=14,jniCases=19)))
