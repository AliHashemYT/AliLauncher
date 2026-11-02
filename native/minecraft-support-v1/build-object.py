"""Compile the exact host-tested support JNI session with the existing Orbis ABI."""
from datetime import datetime,timezone
import hashlib,json,os,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent

def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:s=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=s)

def main():
 target=ROOT/'artifacts/minecraft-support-orbis-object-v1.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/minecraft-support-orbis-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 inputs={}
 def bind(p,row=None):
  x=binding(p)
  if row:assert x==row,str(p)
  inputs[x['path']]=x;return x
 def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
 bind(__file__);reference=read('minecraft-support-session-reference-v1.json');baseline=read('gpu-java-window-build-1.31.json')
 assert reference['status']=='passed_actual_minecraft_support_jni_session_reference' and len(reference['cases'])==10 and reference['expectedChecks']==35 and reference['expectedMask']==63
 source=HERE/'session.cpp';bind(source,reference['sessionSource'])
 command=list(next(x['command'] for x in baseline['commands'] if '-c' in x['command'] and x['command'][x['command'].index('-c')+1]==baseline['bootstrapSource']['path']))
 assert any('--target=x86_64-pc-freebsd' in a for a in command) and '-std=c++17' in command
 obj=out/'minecraft_support_session.o';command[command.index('-c')+1]=str(source);command[command.index('-o')+1]=str(obj)
 bind(command[0]);env=dict(os.environ);env['PATH']=str(Path(command[0]).parent)+os.pathsep+env.get('PATH','')
 result=subprocess.run(command,env=env,capture_output=True,text=True,errors='replace',timeout=180)
 log=out/'compile.log';log.write_text(result.stdout+result.stderr);bind(log);assert result.returncode==0,str(log)
 ancestor={x['path']:x for x in baseline['inputs']}
 for line in result.stderr.splitlines():
  m=re.fullmatch(r'\.+ (.+)',line)
  if m and Path(m[1]).is_file():
   x=bind(m[1]);old=ancestor.get(x['path'])
   if old:assert x==old,str(m[1])
 bind(obj)
 nm=Path(command[0]).parent/'llvm-nm.exe';bind(nm)
 p=subprocess.run([str(nm),'--defined-only',str(obj)],capture_output=True,text=True,timeout=60);assert p.returncode==0
 symbols=out/'symbols.log';symbols.write_text(p.stdout+p.stderr);bind(symbols)
 for name in ('ps4java_gpu_java_minecraft_support','ps4java_gpu_java_minecraft_support_json'):assert re.search(r'\bT '+name+'$',p.stdout,re.M)
 report=dict(schema=1,status='compiled_actual_minecraft_support_orbis_jni_object',createdAtUtc=datetime.now(timezone.utc).isoformat(),outputDirectory=str(out),source=bind(source),object=bind(obj),hostSessionReference=bind(ROOT/'artifacts/minecraft-support-session-reference-v1.json'),compileRecipeBaseline=bind(ROOT/'artifacts/gpu-java-window-build-1.31.json'),command=command,exitCode=result.returncode,log=bind(log),inputs=list(inputs.values()),targetLinked=False,packaged=False,consoleTested=False,nativePlay=False,scope='Actual host-JNI-tested session compiles for x86_64 Orbis using unchanged ABI/compiler recipe. Not linked into a new runtime/package and not executed on PS4. Needs image/classpath, native lifecycle, typed receiver and licence/notice integration before delivery.')
 for x in inputs.values():assert binding(x['path'])==x
 target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=report['status'],report=str(target))))

if __name__=='__main__':main()
