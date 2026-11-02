"""Exercise directory/JAR dispatch and class reads from the actual consumed VM source."""
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,os
from common import ROOT,HERE,LLVM,bind
def body(s,signature):
 a=s.index(signature);start=s.index('{',a);depth=1;i=start+1
 while depth:
  depth+=(s[i]=='{')-(s[i]=='}');i+=1
 return s[a:i]
def main():
 target=ROOT/'artifacts/bootstrap-directory-reference-1.79-v1.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/bootstrap-directory-1.79')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 consumed=Path('D:/PS4-Java-Builds/zero-runtime/run-20261009T091535535719Z/zero-class-loader.cpp');s=consumed.read_text(encoding='utf-8')
 inc=out/'actual_bootstrap_directory.inc';inc.write_text('\n\n'.join(body(s,sig)for sig in ['ClassFileStream* ClassPathDirEntry::open_stream(','ClassPathEntry* ClassLoader::create_class_path_entry('])+'\n',encoding='utf-8')
 patch=json.loads((ROOT/'artifacts/process-compat-1.79-v1.json').read_text(encoding='utf-8'));commands=[];env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 def run(c,label):
  c=list(map(str,c));p=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=60);log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);return p.stdout
 exe=out/'bootstrap-directory.exe';run([LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',out,HERE/'bootstrap_fixture.cpp','-o',exe],'compile-consumed-VM-directory-path')
 result=run([exe,patch['directory'],*[r['relative']for r in patch['classes']]],'actual-directory-class-reads');assert 'BOOTSTRAP_DIRECTORY_PASS classes=12'in result
 report=dict(schema=1,status='actual_consumed_bootstrap_directory_path_and_old_JAR_regression_PC_verified',outputDirectory=str(out),consumedVmClassLoaderSource=bind(consumed),extractedBodies=bind(inc),fixture=bind(HERE/'bootstrap_fixture.cpp'),patch=bind(ROOT/'artifacts/process-compat-1.79-v1.json'),commands=commands,result=result.strip(),nativeDirectoryBodiesChanged=False,actualPs4SyscallsExercised=False,scope='Actual consumed VM directory/JAR selection and file-read bodies. Host OS stat/read seam; all12 real class bytes compared, missing/short reads rejected, handles closed. Injected old-JAR raw-ZIP failure reproduces the console dependency; not a complete PS4 VM execution.')
 target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(result.strip())
if __name__=='__main__':main()
