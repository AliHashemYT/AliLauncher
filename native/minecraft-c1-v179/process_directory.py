"""Retain tested ProcessBuilder bytes, use bootstrap class-directory loading."""
from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess,shutil
from common import ROOT,HERE,LLVM,bind
JDK=ROOT/'.deps/jdk-17.0.16+8/bin'
def main():
 target=ROOT/'artifacts/process-compat-1.79-v1.json';assert not target.exists()
 oldp=ROOT/'artifacts/process-compat-1.78-v1.json';old=json.loads(oldp.read_text(encoding='utf-8'));origin=Path(old['outputDirectory'])
 out=Path('D:/PS4-Java-Builds/process-compat-1.79')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 classes=out/'classes';shutil.copytree(origin/'classes',classes);shutil.copytree(origin/'legal',out/'legal');shutil.copyfile(old['source']['path'],out/'ProcessBuilder.java');rows=[]
 for p in sorted(classes.rglob('*.class')):
  relative=p.relative_to(classes).as_posix();assert p.read_bytes()==(origin/'classes'/relative).read_bytes();rows.append(dict(relative=relative,file=bind(p)))
 assert len(rows)==12
 env=dict(os.environ)
 for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
 commands=[]
 def run(c,label):
  c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=90);log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);return r.stdout
 run([JDK/'javac.exe','-d',out,HERE/'ProcessCompatReference.java',HERE/'MinecraftOpenFileReference.java'],'compile-process-references')
 for setting in ['Orbis','Windows 11']:
  s=run([JDK/'java.exe','--patch-module=java.base='+str(classes),'-Dos.name='+setting,'-cp',out,'ProcessCompatReference',setting],'checked-Orbis'if setting=='Orbis'else'desktop-preserved');assert 'PROCESS_COMPAT_PASS'in s
 cfg=Path(json.loads((ROOT/'artifacts/minecraft-world-java-reference-v1.json').read_text(encoding='utf-8'))['hostConfiguration']['path']).read_text(encoding='utf-8');pairs=dict(l.split('=',1)for l in cfg.splitlines()if'='in l)
 cp=os.pathsep.join([str(out),pairs['client']]+[pairs['library.'+str(i)]for i in range(int(pairs['library.count']))])
 s=run([JDK/'java.exe','--patch-module=java.base='+str(classes),'-Dos.name=Orbis','-cp',cp,'org.ps4java.compat.MinecraftOpenFileReference'],'original-open-reference');assert 'ORIGINAL_MINECRAFT_OPEN_FILE_PASS platformHandlers=5'in s
 result=dict(schema=1,status='exploded_bootstrap_patch_same_12_class_bytes_and_checked_open_PC_verified',outputDirectory=str(out),directory=str(classes),classes=rows,previousBuild=bind(oldp),sourceCommit=old['sourceCommit'],source=bind(out/'ProcessBuilder.java'),commands=commands,sourceBuiltClassBytesUnchanged=True,bootstrapPatchIsJar=False,requiresNativeBootstrapZip=False,originalSignedGameChanged=False,runtimeImageChanged=False,consoleTested=False,builder=bind(__file__))
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(str(target))
if __name__=='__main__':main()
