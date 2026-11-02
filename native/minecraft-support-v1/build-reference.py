"""Exercise the next actual Minecraft Java support libraries on PC only.

No HTTP requests, DNS, sockets, game assets, entitlement/login operation, disk
archive extraction or desktop native library loading is requested by the probe.
Official third-party files are read from the existing immutable audited cache.
"""
from datetime import datetime,timezone
import hashlib,json,os,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
JDK=ROOT/'.deps/jdk-17.0.16+8'
EXTRA=('com.ibm.icu:icu4j:71.1','com.mojang:authlib:4.0.43','com.mojang:datafixerupper:6.0.8',
       'org.apache.commons:commons-compress:1.21','io.netty:netty-codec:4.1.82.Final',
       'io.netty:netty-handler:4.1.82.Final','io.netty:netty-transport:4.1.82.Final',
       'io.netty:netty-resolver:4.1.82.Final','org.apache.commons:commons-lang3:3.12.0',
       'net.sf.jopt-simple:jopt-simple:5.0.4','org.apache.httpcomponents:httpclient:4.5.13',
       'org.apache.httpcomponents:httpcore:4.4.15','commons-logging:commons-logging:1.2')

def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:s=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=s)

def main():
 target=ROOT/'artifacts/minecraft-support-reference-v1.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/minecraft-support-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 inputs={};commands=[]
 def bind(p,row=None):
  x=binding(p)
  if row:assert x==row,str(p)
  inputs[x['path']]=x;return x
 def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
 bind(__file__);prior=read('minecraft-libraries-reference-v1.json');audit=read('minecraft-java-dependency-audit-1.20.1.json');image=read('java-logging-image-v1.json')
 available={x['name']:x for x in audit['libraries']};names=[x['name'] for x in prior['libraries']]+list(EXTRA);assert len(names)==len(set(names))==28
 libraries=[available[n] for n in names]
 for x in libraries:
  bind(x['file']['path'],x['file']);p=Path(x['file']['path'])
  with p.open('rb') as f:assert hashlib.file_digest(f,'sha1').hexdigest()==x['official']['sha1']
  assert p.stat().st_size==x['official']['size']
 bind(prior['probeJar']['path'],prior['probeJar'])
 env=dict(os.environ)
 for k in ('JAVA_TOOL_OPTIONS','_JAVA_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
 def run(c,name,exit_code=0):
  c=list(map(str,c));bind(c[0]);p=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=120)
  log=out/(name+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert p.returncode==exit_code,str(log);return p.stdout
 sources=[HERE/'MinecraftSupportProbe.java',HERE/'CombinedReference.java']
 for p in sources:bind(p)
 cp=os.pathsep.join([prior['probeJar']['path'],*[x['file']['path'] for x in libraries]])
 classes=out/'classes'
 run([JDK/'bin/javac.exe','-source','17','-target','17','-encoding','UTF-8','-XDstringConcat=inline','-cp',cp,'-d',classes,*sources],'compile-real-support-probe')
 for p in classes.glob('*.class'):bind(p)
 jar=out/'ps4-minecraft-support-probe.jar';run([JDK/'bin/jar.exe','--create','--file',jar,'--date=2026-07-21T00:00:00Z','-C',classes,'.'],'create-support-jar');bind(jar)
 host=list(image['hostMinecraftLibraryReference'].get('command',[]))
 # Reuse exact source patch paths from the prior independently recorded host command.
 host=next(c['command'] for c in image['commands'] if c['command'][-1]=='MinecraftLibrariesProbe')
 patch_args=[]
 for i,arg in enumerate(host):
  if arg=='--patch-module':patch_args.extend(host[i:i+2])
 patch_dirs=[Path(patch_args[i+1].split('=',1)[1]) for i in range(0,len(patch_args),2)]
 for d in patch_dirs:
  for p in sorted(d.rglob('*.class')):bind(p)
 modules='java.base,java.logging,java.management,jdk.unsupported'
 options=[JDK/'bin/java.exe','--limit-modules',modules,'--add-modules',modules,'-Xmx32m',*patch_args,
          '-Dio.netty.noUnsafe=true','-Dio.netty.noPreferDirect=true','-Dps4java.support.hostDiagnostics=true']
 cases=[]
 for name,exclude,expected_mask,expected_checks in [('all-support',None,63,35),('missing-icu','com.ibm.icu:icu4j:71.1',61,30),('missing-netty-codec','io.netty:netty-codec:4.1.82.Final',47,28)]:
  paths=[str(jar),*[x['file']['path'] for x in libraries if x['name']!=exclude]]
  stdout=run([*options,'-cp',os.pathsep.join(paths),'MinecraftSupportProbe'],name,0 if exclude is None else 1)
  rows=[json.loads(l.removeprefix('SUPPORT_RESULT ')) for l in stdout.splitlines() if l.startswith('SUPPORT_RESULT ')];assert len(rows)==1
  result=rows[0];assert result['passedMask']==expected_mask and result['checks']==expected_checks,result
  if exclude is None:assert result['failureTypes']==['']*6
  else:
   index=1 if 'icu' in exclude else 4;assert result['failureTypes'][index]=='java.lang.NoClassDefFoundError' and all(not v for j,v in enumerate(result['failureTypes']) if j!=index),result
  cases.append(dict(name=name,result=result))
 stdout=run([*options,'-cp',os.pathsep.join([str(jar),cp]),'CombinedReference'],'combined-existing-and-support')
 combined=json.loads(next(l.removeprefix('COMBINED_RESULT ') for l in stdout.splitlines() if l.startswith('COMBINED_RESULT ')))
 assert combined==dict(libraries=255,libraryChecks=41,support=63,supportChecks=35),combined
 report=dict(schema=1,status='passed_actual_minecraft_support_host_reference',createdAtUtc=datetime.now(timezone.utc).isoformat(),outputDirectory=str(out),minecraftVersion='1.20.1',source=bind(sources[0]),probeJar=bind(jar),libraries=libraries,libraryCount=28,addedLibraryCount=13,groups=['datafixer-codecs','icu-unicode','authlib-profile-values','gzip-zip-streams','netty-embedded-codecs','cli-uri-configuration'],expectedMask=63,expectedChecks=35,existingCombinedChecks=41,combined=combined,cases=cases,heapBytes=32*1024*1024,limitedModules=modules.split(','),nettyAllocationPolicy='Explicit heap preference and Unsafe disabled; no direct-buffer or socket claim',sourceLoggingAndLoaderPatch=True,sourceBaseRuntimeExecuted=False,sourceImageBuild=bind(ROOT/'artifacts/java-logging-image-v1.json'),originalLibraryReference=bind(ROOT/'artifacts/minecraft-libraries-reference-v1.json'),gameJarDownloaded=False,actualMinecraftStartupTested=False,authenticationAttempted=False,networkTested=False,consoleTested=False,nativePlay=False,commands=commands,inputs=list(inputs.values()),scope='Real official third-party libraries executed on host Java17 under the current four-module limit and32MiB heap with source logging/loader patches. Host base/native services, not Orbis. In-memory data/profile/config/codec tests only; no login, ownership, sockets/DNS/TLS, Java channel I/O, JNA/OSHI, native classifiers, game/world/Fabric or performance claim. New JAR fixture redistribution is not cleared by this reference.')
 for x in inputs.values():assert binding(x['path'])==x
 target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=report['status'],checks=35,combinedChecks=76,report=str(target))))

if __name__=='__main__':main()
