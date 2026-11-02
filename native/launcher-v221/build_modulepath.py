"""Keep the PS4-proven boot image; add source-built APIs via standard module path."""
from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,os,zipfile,sys

revision=sys.argv[1]if len(sys.argv)>1 else 'v3';assert revision=='v2'
target=ROOT/('artifacts/launcher-modulepath-2.21-'+revision+'.json');assert not target.exists()
baselinePath=ROOT/'artifacts/native-launcher-build-1.88-v4.json'
baseline=json.loads(baselinePath.read_text())
extraPath=ROOT/'artifacts/launcher-modules-1.89-v3.json'
extra=json.loads(extraPath.read_text())
original=json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text())
out=Path('G:/OrbisCraft-Builds/launcher-modulepath-2.21')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
env=dict(os.environ)
for key in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(key,None)
commands=[];payloads={};sources=[]
def run(command,label):
 command=list(map(str,command));p=subprocess.run(command,env=env,capture_output=True,text=True,errors='replace',timeout=120);log=out/(label+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=command,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log)
 print(label+' passed',flush=True)
jar=ROOT/'.deps/jdk-17.0.16+8/bin/jar.exe'
for name,path in extra['compiledClasses'].items():
 classes=Path(path);assert (classes/'module-info.class').is_file()
 # These are the exact public-source compiler outputs from the audited 1.89
 # receipts, not host JDK classfiles or desktop native implementations.
 output=out/(name+'.jar')
 # Preserve module-info exactly; the jar CLI otherwise rewrites ModulePackages.
 with zipfile.ZipFile(output,'x',compression=zipfile.ZIP_DEFLATED) as z:
  for p in sorted(classes.rglob('*')):
   if p.is_file():
    info=zipfile.ZipInfo(p.relative_to(classes).as_posix(),(2026,10,23,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,p.read_bytes())
 run([jar,'--describe-module','--file',output],'describe-'+name)
 with zipfile.ZipFile(output) as z:
  expected={p.relative_to(classes).as_posix():p for p in classes.rglob('*')if p.is_file()}
  actual={n for n in z.namelist()if not n.endswith('/')and n!='META-INF/MANIFEST.MF'}
  assert actual==set(expected)
  for n,p in expected.items():assert z.read(n)==p.read_bytes()
  assert not any(n.endswith(('.dll','.so','.a','.dylib'))for n in actual)
 payloads['runtime/launcher-modules/'+output.name]=bind(output)
 sources += [bind(p)for p in classes.rglob('*')if p.is_file()]
boot=original['runtimeImage']
packagePath=ROOT/'artifacts/native-launcher-package-1.88-v1.json'
package=json.loads(packagePath.read_text());packaged=next(p['staged']for p in package['payloads']if p['target']=='runtime/lib/modules')
assert packaged['sha256']==boot['sha256'] and packaged['bytes']==boot['bytes']
assert bind(boot['path'])==boot
assert bind(baseline['activeJvmArchive']['path'])==baseline['activeJvmArchive']
# An Orbis image built with eight modules has a matching, generated loader map.
# Added java.* APIs must use the platform loader (the application loader rightly
# rejects java.* packages). Keep the existing six bootstrap assignments; extend
# only the platform module-name set. No ModuleBootstrap validation is bypassed.
source=out/'source/java.base/jdk/internal/module/ModuleLoaderMap.java';source.parent.mkdir(parents=True)
pinned=ROOT/'.deps/openjdk17-bsd/src/java.base/share/classes/jdk/internal/module/ModuleLoaderMap.java'
text=pinned.read_text()
for marker,names in [('@@BOOT_MODULE_NAMES@@',original['bootstrapModules']),('@@PLATFORM_MODULE_NAMES@@',original['platformModules']+list(extra['compiledClasses']))]:
 assert text.count(marker)==1;text=text.replace(marker,'", "'.join(names))
source.write_text(text)
classes=out/'loader-policy-classes'
run([ROOT/'.deps/jdk-17.0.16+8/bin/javac.exe','--system','none','--module-path',Path(original['outputDirectory'])/'jmods','--patch-module','java.base='+str(out/'source/java.base'),'-implicit:none','-XDstringConcat=inline','-d',classes,source],'compile-pinned-loader-module-name-policy')
patch=classes/'jdk/internal/module/ModuleLoaderMap$Modules.class';assert patch.is_file()
payloads['runtime/ps4-process-compat-classes/jdk/internal/module/ModuleLoaderMap$Modules.class']=bind(patch)
result=dict(schema=1,status='PC_modular_archive_integrity_pass_not_physical_startup',baseline=bind(baselinePath),baselinePackage=bind(packagePath),sourceModules=bind(extraPath),outputDirectory=str(out),bootImage=boot,bootJvmArchive=baseline['activeJvmArchive'],bootPrimitivesSource=baseline['primitivesSource'],payloads=payloads,modularClasses=sources,loaderPolicySource=bind(source),loaderPolicyClass=bind(patch),loaderPolicyPinnedSource=bind(pinned),bootModules=original['bootstrapModules'],platformModules=original['platformModules']+list(extra['compiledClasses']),commands=commands,systemImageChanged=False,hostClassesCopied=False,physicalPs4Verified=False)
target.write_text(json.dumps(result,indent=2)+'\n');print(target)
