from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/jit-arithmetic-java-reference-v1.json';assert not target.exists();out=Path('D:/PS4-Java-Builds/jit-arithmetic-java-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);classes=out/'classes';classes.mkdir();old=json.loads((ROOT/'artifacts/minecraft-world-storage-java-v2.json').read_text());command=list(old['commands'][0]['command']);java=Path(command[0]).with_name('java.exe');jar=Path(command[0]).with_name('jar.exe');command[command.index('-d')+1]=str(classes);command[-1]=str(HERE/'JitArithmeticBenchmark.java');commands=[]
 def run(c,n):
  c=list(map(str,c));r=subprocess.run(c,capture_output=True,text=True,errors='replace',timeout=60);p=out/(n+'.log');p.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(p)));assert not r.returncode,str(p);return r.stdout
 run(command,'compile-against-actual-target-modules');pack=out/'ps4-jit-arithmetic-probe.jar';run([jar,'--create','--file',pack,'--date=2026-10-01T00:00:00Z','-C',classes,'.'],'package-probe');text=run([java,'-Xint','-cp',pack,'JitArithmeticBenchmark'],'actual-host-interpreter-correctness');metrics=[json.loads(line.split(' ',1)[1]) for line in text.splitlines() if line.startswith('JIT_ARITHMETIC_METRIC ')];assert len(metrics)==3 and 'JIT_ARITHMETIC_CORRECTNESS 96' in text
 r=dict(schema=1,status='pure_java_deterministic_vectors_and_three_kernels_pass_host_interpreter',source=bind(HERE/'JitArithmeticBenchmark.java'),builder=bind(__file__),generator=bind(HERE/'prepare-java.py'),probeJar=bind(pack),expectedResult=7,goldenChecks=96,hostUsedXint=True,actualTargetModulesUsed=True,measurements=metrics,commands=commands,consoleTested=False,performanceImprovementMeasuredOnConsole=False,hotspotJitEnabled=False,scope='Independent Python golden vectors. Host -Xint is functional evidence only, not PS4 throughput. Java16384x2 vs native131072x8 operation counts differ; normalize explicitly and do not claim a JIT speedup.')
 target.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),probeJar=str(pack))),flush=True)
if __name__=='__main__':main()
