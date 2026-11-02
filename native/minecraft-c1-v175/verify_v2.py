from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess
from build import ROOT,HERE,LLVM,bind,checked

def main():
 target=ROOT/'artifacts/minecraft-c1-reference-1.75-v2.json';assert not target.exists()
 bp=ROOT/'artifacts/minecraft-c1-build-1.75-v3.json';b=json.loads(bp.read_text());priorp=ROOT/'artifacts/minecraft-c1-reference-1.75-v1.json';prior=json.loads(priorp.read_text());old=json.loads(checked(prior['build']).read_text())
 for c in prior['commands']:checked(c['log']);assert c['exitCode']==c.get('expectedExitCode',0)
 assert b['activeJvmArchive']==old['activeJvmArchive']and b['audioOutArchive']==old['audioOutArchive'];assert b['observerJar']['sha256']==old['observerJar']['sha256'];checked(b['activeJvmArchive']);checked(b['audioOutArchive'])
 for row in b['sources']+b['javaSources']:checked(row)
 out=Path('D:/PS4-Java-Builds/minecraft-c1-reference-1.75-final')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[];env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 def run(c,label):
  c=list(map(str,c));p=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=90);log=out/(label+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);return p.stdout
 def worker(t):return t[t.index('static void* worker('):t.index('\nint main(void)')]
 actual=worker((Path(b['outputDirectory'])/'main.c').read_text());assert actual==worker((Path(old['outputDirectory'])/'main.c').read_text());(out/'actual_worker.inc').write_text(actual)
 exe=out/'worker.exe';run([LLVM/'clang.exe','-std=c11','-O2','-static','-I',out,ROOT/'native/minecraft-c1-v173/worker_reference.c','-o',exe],'compile-final-worker');assert 'checks=78 cases=26'in run([exe],'actual-final-worker')
 components=[]
 for name in ['video-generation-reference-1.75-v2.json','display-native-1.75-v3.json','minecraft-c1-evidence-reference-1.75-v1.json']:
  p=ROOT/'artifacts'/name;r=json.loads(p.read_text());components.append(bind(p))
  for c in r.get('commands',[]):checked(c['log']);assert c['exitCode']==c.get('expectedExitCode',0)
 result=dict(prior);result.update(status='final_candidate_scanout_generation_and_vsync_preservation_PC_verified',build=bind(bp),priorReference=bind(priorp),componentReferences=prior['componentReferences']+components,commands=commands,retainedRegressionCommandsBoundNotRerun=True,finalObserverAndAudioPayloadsUnchanged=True,videoGenerationChecks=86,legacySuitesDefaultDisabled=True,consoleTested=False)
 target.write_text(json.dumps(result,indent=2)+'\n');print(str(target))
if __name__=='__main__':main()
