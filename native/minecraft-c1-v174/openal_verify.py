"""Real HRTF queries, JNI, mixer and cleanup with controlled host cwd failure."""
from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess
from openal_build import ROOT,HERE,LLVM,bind
JDK=ROOT/'.deps/jdk-17.0.16+8/bin'

def main():
 target=ROOT/'artifacts/openal-cwd-reference-1.74-v1.json';assert not target.exists()
 bp=ROOT/'artifacts/openal-cwd-build-1.74-v1.json';b=json.loads(bp.read_text())
 parent=json.loads((ROOT/'artifacts/minecraft-c1-build-1.73-v1.json').read_text());java=json.loads((ROOT/'artifacts/openal-lwjgl-java-build.json').read_text())
 out=Path('D:/PS4-Java-Builds/openal-cwd-reference-1.74')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 classes=out/'classes';commands=[];cases=[]
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','');env['ALSOFT_DRIVERS']='orbis';env['ALSOFT_LOGLEVEL']='0'
 for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH','ALSOFT_LOCAL_PATH'):env.pop(k,None)
 cp=os.pathsep.join([str(classes),parent['observerJar']['path'],java['coreJar']['path'],java['jar']['path']])
 def run(c,label):
  c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=40);p=out/(label+'.log');p.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(p),localPath=env.get('ALSOFT_LOCAL_PATH')));assert not r.returncode,str(p);print(label+' passed',flush=True);return r.stdout
 run([JDK/'javac.exe','--release','17','-cp',cp,'-d',classes,HERE/'AudioHrtfReference.java'],'compile-real-HRTF-mixer-reference')
 fixture=out/'data';fixture.mkdir()
 for label in ('host','host-cwd-unavailable'):
  variant=b['variants'][label];dll=Path(variant['jniLibrary']['path']);assert bind(dll)==variant['jniLibrary']
  for mode in ('unset','explicit-existing','explicit-missing'):
   env.pop('ALSOFT_LOCAL_PATH',None)
   if mode!='unset':env['ALSOFT_LOCAL_PATH']=str(fixture if mode=='explicit-existing'else out/'missing-optional-directory')
   stdout=run([JDK/'java.exe','-Xmx128m','-Xcheck:jni','-Dos.name=Orbis','-Dos.arch=amd64','-Dorg.lwjgl.system.allocator=system','-Dorg.lwjgl.openal.explicitInit=true','-Djava.library.path='+str(dll.parent),'-cp',cp,'OpenALReferenceDriver'],label+'-'+mode)
   assert 'AUDIO_HRTF_REAL_MIXER_HOST_PASS'in stdout
   d=json.loads(next(line[7:]for line in stdout.splitlines()if line.startswith('DRIVER ')))
   assert d['opens']==d['closes']==1 and d['writes']>0 and d['energy']>0 and not d['portRetained']
   cases.append(dict(variant=label,localPathMode=mode,cwdFailureInjected=variant['cwdFailureInjected'],actualHrtfQueries=4,driver=d))
 report=dict(schema=1,status='real_LWJGL_HRTF_queries_and_OpenAL_mixer_host_verified',build=bind(bp),outputDirectory=str(out),
  actualJavaHrtfQueries=24,caseCount=6,cases=cases,commands=commands,source=bind(HERE/'AudioHrtfReference.java'),
  actualMixerAndJniExecuted=True,hostAudioOutResponsesInjected=True,hostCwdErrorsInjectedInSelectedVariants=True,
  fabricatedHrtfResults=False,consoleAudibilityVerified=False,consoleCrashFixedVerified=False)
 target.write_text(json.dumps(report,indent=2)+'\n');print(str(target))

if __name__=='__main__':main()
