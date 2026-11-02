"""Replace only the consumed WSI object; preserve the tested RADV archive."""
from pathlib import Path
from datetime import datetime,timezone
import json,shlex,subprocess,os,hashlib,shutil
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def bind(p):
 p=Path(p).resolve()
 with p.open('rb')as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 report=ROOT/'artifacts/wsi-native-1.76-v2.json';assert not report.exists()
 old=Path('D:/PS4-Java-Builds/gpu-prototype/run-20261013T061201121139Z/mesa-target')
 out=Path('D:/PS4-Java-Builds/wsi-1.76')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 row=next(x for x in json.loads((old/'compile_commands.json').read_text(encoding='utf-8')) if x['file'].endswith('/wsi_orbis.c'))
 c=shlex.split(row['command']);c[c.index('-c')+1]=str(HERE/'wsi_orbis.c');c[c.index('-o')+1]=str(out/'wsi_orbis.c.o')
 c=[x for x in c if x!='-MD']
 for flag in ['-MF','-MQ']:i=c.index(flag);del c[i:i+2]
 c[1:1]=['-I',str(HERE)]
 p=subprocess.run(c,cwd=old,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace');log=out/'compile.log';log.write_text(p.stdout+p.stderr,encoding='utf-8');assert not p.returncode,str(log)
 oldar=old/'src/amd/vulkan/libvulkan_radeon.a';newar=out/oldar.name;shutil.copyfile(oldar,newar);newar.chmod(0o666)
 subprocess.run([LLVM/'llvm-ar.exe','r',newar,out/'wsi_orbis.c.o'],check=True)
 oldmembers=subprocess.check_output([LLVM/'llvm-ar.exe','t',oldar],text=True).splitlines();newmembers=subprocess.check_output([LLVM/'llvm-ar.exe','t',newar],text=True).splitlines();assert oldmembers==newmembers
 # Prove every other archive member is byte identical.
 untouched=[]
 members=[n for n in oldmembers if n!='wsi_orbis.c.o']
 for i in range(0,len(members),64):
  batch=members[i:i+64]
  a=subprocess.check_output([LLVM/'llvm-ar.exe','p',oldar,*batch]);b=subprocess.check_output([LLVM/'llvm-ar.exe','p',newar,*batch]);assert a==b,batch;untouched.append(dict(members=batch,sha256=hashlib.sha256(a).hexdigest()))
 result=dict(schema=1,source=bind(HERE/'wsi_orbis.c'),ownershipHeader=bind(HERE/'scanout_owner.h'),baselineArchive=bind(oldar),archive=bind(newar),outputDirectory=str(out),command=c,workingDirectory=str(old),replacement=bind(out/'wsi_orbis.c.o'),unchangedMembers=untouched,compileLog=bind(log),consoleTested=False,builder=bind(__file__))
 report.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(str(report),flush=True)
if __name__=='__main__':main()
