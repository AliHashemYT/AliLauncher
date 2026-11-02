"""Preserve candidates and emit a CRT with the exact no-frame entry contract."""
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,shlex
from build import ROOT,LLVM,bind
def main():
 target=ROOT/'artifacts/minecraft-c1-build-1.72-v3.json';assert not target.exists()
 before=ROOT/'artifacts/minecraft-c1-build-1.72-v2.json';b=json.loads(before.read_text());out=Path(b['outputDirectory'])/datetime.now(timezone.utc).strftime('crt-entry-relink-%Y%m%dT%H%M%S%fZ');out.mkdir();commands=[]
 def run(c,label):
  c=list(map(str,c));actual=c
  if '-pie'in c:
   args=[x.replace('\\','/')for x in c[1:]];rsp=out/(label+'.rsp');rsp.write_text('\n'.join(subprocess.list2cmdline([x])for x in args)+'\n');assert shlex.split(rsp.read_text())==args;actual=[c[0],'@'+str(rsp)]
  p=subprocess.run(actual,capture_output=True,text=True,timeout=180);log=out/(label+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);print(label+' passed',flush=True)
 c=list(next(x['command']for x in b['commands']if '-c'in x['command']and Path(x['command'][x['command'].index('-c')+1]).name=='orbis_crt1.c'));c[1:1]=['-fomit-frame-pointer'];old=c[c.index('-o')+1];obj=out/'orbis_crt1.o';c[c.index('-o')+1]=str(obj);run(c,'compile-no-frame-CRT')
 link=list(next(x['command']for x in b['commands']if '-pie'in x['command']));assert old in link;link[link.index(old)]=str(obj);link=[x for x in link if not x.startswith('--Map=')];elf=out/'minecraft-c1.elf';link[link.index('-o')+1]=str(elf);link+=['--Map='+str(out/'link.map')];run(link,'strict-no-frame-CRT-gameplay-link')
 b.update(executable=bind(elf),linkMap=bind(out/'link.map'),crtObject=bind(obj),supersedesUnpublished=bind(before),commands=[x for x in b['commands']if '-pie'not in x['command']]+commands,sources=b['sources']+[bind(__file__)])
 target.write_text(json.dumps(b,indent=2)+'\n');print(json.dumps(dict(report=str(target),elf=str(elf))))
if __name__=='__main__':main()
