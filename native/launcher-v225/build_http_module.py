"""Compile the missing public JDK HTTP module without replacing the proven VM/image."""
from common import ROOT, HERE, bind
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, os, shutil, subprocess, zipfile

target=ROOT/'artifacts/launcher-modulepath-1.95-v1.json'
assert not target.exists()
previousPath=ROOT/'artifacts/launcher-modulepath-1.91-v2.json'
previous=json.loads(previousPath.read_text())
sourcePolicy=json.loads((ROOT/'artifacts/launcher-modules-1.89-v3.json').read_text())
original=json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text())
src=ROOT/'.deps/openjdk17-bsd'; jdk=ROOT/'.deps/jdk-17.0.16+8/bin'
out=Path('G:/OrbisCraft-Builds/launcher-http-module-2.25')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
out.mkdir(parents=True)
env=dict(os.environ)
for k in ['CLASSPATH','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','_JAVA_OPTIONS']: env.pop(k,None)
commands=[]
def run(c,label):
 c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=240)
 p=out/(label+'.log');p.write_text(r.stdout+r.stderr)
 commands.append(dict(command=c,exitCode=r.returncode,log=bind(p)))
 assert r.returncode==0,str(p)
 print(label+' passed',flush=True)

folder=src/'src/java.net.http/share/classes'
pin=sourcePolicy['sourceCommit']
tree=subprocess.check_output(['git','-c','safe.directory='+str(src),'-C',src,'ls-tree','-r',pin,folder.relative_to(src).as_posix()],text=True)
blobs={line.split('\t')[1]:line.split()[2] for line in tree.splitlines()}
selected=out/'source/java.net.http';classes=out/'classes/java.net.http';inputs=[];files=[]
for p in sorted(folder.rglob('*')):
 if not p.is_file() or p.suffix!='.java':continue
 data=p.read_bytes().replace(b'\r\n',b'\n')
 assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==blobs[p.relative_to(src).as_posix()]
 inputs.append(bind(p));q=selected/p.relative_to(folder);q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(data);files.append(q)
# Compile against source-built Orbis JDK signatures, including their qualified
# internal exports. No desktop bytecode or native library is copied.
jmods=Path(sourcePolicy['outputDirectory'])/'jmods'
rsp=out/'compile-http.rsp'
args=['--system','none','--module-path',str(jmods),'--patch-module','java.net.http='+str(selected),'-implicit:none','-XDstringConcat=inline','-d',str(classes),*map(str,files)]
rsp.write_text('\n'.join('"'+s.replace('\\','/')+'"' for s in args)+'\n')
run([jdk/'javac.exe','@'+str(rsp)],'compile-pinned-public-http-module')
jar=out/'java.net.http.jar'
with zipfile.ZipFile(jar,'x',compression=zipfile.ZIP_DEFLATED) as z:
 for p in sorted(classes.rglob('*')):
  if p.is_file():
   info=zipfile.ZipInfo(p.relative_to(classes).as_posix(),(2026,10,23,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,p.read_bytes())
run([jdk/'jar.exe','--describe-module','--file',jar],'describe-source-http-module')
with zipfile.ZipFile(jar) as z:
 assert 'java/net/http/HttpClient.class' in z.namelist()
 assert not any(n.endswith(('.dll','.so','.a','.dylib')) for n in z.namelist())
payloads=dict(previous['payloads'])
# Keep the original API jars byte-identical; collect them in one real module path.
for name,row in previous['payloads'].items():
 assert bind(row['path'])==row
 if name.endswith('.jar'):
  dest=out/Path(name).name;shutil.copyfile(row['path'],dest);assert bind(dest)['sha256']==row['sha256']
payloads['runtime/launcher-modules/java.net.http.jar']=bind(jar)
platform=previous['platformModules']+['java.net.http']
source=out/'source/java.base/jdk/internal/module/ModuleLoaderMap.java';source.parent.mkdir(parents=True)
pinned=src/'src/java.base/share/classes/jdk/internal/module/ModuleLoaderMap.java'
text=pinned.read_text()
for marker,names in [('@@BOOT_MODULE_NAMES@@',previous['bootModules']),('@@PLATFORM_MODULE_NAMES@@',platform)]:
 assert text.count(marker)==1;text=text.replace(marker,'", "'.join(names))
source.write_text(text)
loaderClasses=out/'loader-policy-classes'
run([jdk/'javac.exe','--system','none','--module-path',Path(original['outputDirectory'])/'jmods','--patch-module','java.base='+str(out/'source/java.base'),'-implicit:none','-XDstringConcat=inline','-d',loaderClasses,source],'compile-pinned-loader-module-name-policy')
patch=loaderClasses/'jdk/internal/module/ModuleLoaderMap$Modules.class'
payloads['runtime/ps4-process-compat-classes/jdk/internal/module/ModuleLoaderMap$Modules.class']=bind(patch)
legal=out/'legal';legal.mkdir()
for name in ['LICENSE','ASSEMBLY_EXCEPTION','ADDITIONAL_LICENSE_INFO']:shutil.copyfile(src/name,legal/name)
result=dict(previous)
result.update(status='PC_source_http_module_built_physical_behavior_pending',previousPolicy=bind(previousPath),outputDirectory=str(out),sourceCommit=pin,payloads=payloads,loaderPolicySource=bind(source),loaderPolicyClass=bind(patch),loaderPolicyPinnedSource=bind(pinned),platformModules=platform,commands=commands,httpSourceInputs=inputs,httpCompiledClasses=str(classes),httpJavaSourceCount=len(files),httpModule=bind(jar),systemImageChanged=False,hostClassesCopied=False,physicalPs4Verified=False)
target.write_text(json.dumps(result,indent=2)+'\n');print(target)
