from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def bind(p):
 p=Path(p).resolve();data=p.read_bytes();return dict(path=str(p),bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
def main():
 target=ROOT/'artifacts/zero-fast-bits-reference-v1.json';assert not target.exists();out=Path('D:/PS4-Java-Builds/zero-fast-bits-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[]
 source=HERE/'zero-fastbits/cpu/zero/zeroInterpreter_zero.cpp';t=source.read_text(encoding='utf-8');a=t.index('int ZeroInterpreter::bit_conversion_entry(');b=t.index('InterpreterFrame *InterpreterFrame::build(',a);body=t[a:b]
 fixture=out/'fastbits_reference.cpp';fixture.write_text((HERE/'fastbits_reference.cpp.in').read_text(encoding='utf-8').replace('@@BODY@@',body),encoding='utf-8');llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
 def run(c,label):
  c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,timeout=120);p=out/(label+'.log');p.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(p)));assert not r.returncode,p;return r.stdout
 run([llvm/'clang.exe','-O2','-c',HERE/'worker_policy.c','-o',out/'worker.o'],'compile-actual-worker-policy')
 exe=out/'reference.exe';run([llvm/'clang++.exe','-O2','-static',fixture,out/'worker.o','-o',exe],'compile-exact-bit-entry-body');text=run([exe],'execute-exact-bit-entry-body');result=json.loads(re.search(r'FASTBITS_REFERENCE (\{.*\})',text)[1]);assert result['checks']==33542
 generator=HERE/'zero-fastbits/share/interpreter/zero/zeroInterpreterGenerator.cpp';abstract=HERE/'zero-fastbits/share/interpreter/abstractInterpreter.cpp';header=HERE/'zero-fastbits/cpu/zero/zeroInterpreter_zero.hpp'
 g=generator.read_text(encoding='utf-8');a=abstract.read_text(encoding='utf-8');assert a.index('#endif // ZERO')<a.index('case vmIntrinsics::_intBitsToFloat:')
 for name in ['java_lang_Float_intBitsToFloat','java_lang_Float_floatToRawIntBits','java_lang_Double_longBitsToDouble','java_lang_Double_doubleToRawLongBits']:
  assert 'method_entry('+name+');' in g and 'case Interpreter::'+name+':' in g
 report=dict(schema=1,status='exact_zero_fast_bit_leaf_and_fallback_body_host_fixture_passed',outputDirectory=str(out),checks=result['checks'],safepointDebugAndDisableFallbackCases=3,source=bind(source),abstractInterpreter=bind(abstract),entryGenerator=bind(generator),header=bind(header),fixture=bind(fixture),fixtureTemplate=bind(HERE/'fastbits_reference.cpp.in'),workerPolicy=bind(HERE/'worker_policy.c'),test=bind(__file__),targetVmExecuted=False,fixtureOnly=True,hostBitPatternPreservationChecks=32768,workerMasks=256,consoleTested=False,performanceImprovementClaimed=False,scope='Actual fast-leaf body is compiled/executed with mock Method/JavaThread/safepoint objects. Four entries preserve identical primitive stack locations and equal slot counts. Target compilation/link and Java correctness/benchmark on real Zero are still required.',commands=commands)
 target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),checks=report['checks'])),flush=True)
if __name__=='__main__':main()
