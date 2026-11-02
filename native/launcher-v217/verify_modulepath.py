"""Execute added source modules on a host image that does not already contain them."""
from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess,zipfile,struct

target=ROOT/'artifacts/launcher-modulepath-reference-1.95-v1.json';assert not target.exists()
policyPath=ROOT/'artifacts/launcher-modulepath-1.95-v1.json';policy=json.loads(policyPath.read_text())
out=Path('G:/OrbisCraft-Builds/launcher-modulepath-reference-2.17')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
jdk=ROOT/'.deps/jdk-17.0.16+8';env=dict(os.environ)
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
commands=[]
def run(c,label):
 c=list(map(str,c));p=subprocess.run(c,env=env,cwd=out,capture_output=True,text=True,errors='replace',timeout=180);log=out/(label+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log);print(label+' passed',flush=True);return p.stdout
roots='java.base,java.logging,java.management,java.xml,jdk.unsupported,jdk.zipfs,jdk.crypto.ec'
# Stock desktop java.base pins hashes of its own sibling modules, unlike the
# source-built Orbis base. Remove only that host-fixture attribute so it can
# resolve the genuine source-built modular JARs. Never package this host image.
def remove_hashes(data):
 at=8;count=struct.unpack_from('>H',data,at)[0];at+=2;utf={};i=1
 while i<count:
  tag=data[at];at+=1
  if tag==1:
   n=struct.unpack_from('>H',data,at)[0];at+=2;utf[i]=data[at:at+n].decode();at+=n
  elif tag in (3,4,9,10,11,12,17,18):at+=4
  elif tag in (5,6):at+=8;i+=1
  elif tag in (7,8,16,19,20):at+=2
  elif tag==15:at+=3
  else:raise AssertionError(tag)
  i+=1
 at+=6;n=struct.unpack_from('>H',data,at)[0];at+=2+2*n
 for kind in range(2):
  n=struct.unpack_from('>H',data,at)[0];at+=2
  for _ in range(n):
   at+=6;ac=struct.unpack_from('>H',data,at)[0];at+=2
   for _ in range(ac):size=struct.unpack_from('>I',data,at+2)[0];at+=6+size
 begin=at;n=struct.unpack_from('>H',data,at)[0];at+=2;attributes=[];removed=0
 for _ in range(n):
  index,size=struct.unpack_from('>HI',data,at);raw=data[at:at+6+size];at+=6+size
  if utf[index]=='ModuleHashes':removed+=1
  else:attributes.append(raw)
 assert at==len(data)
 return data[:begin]+struct.pack('>H',len(attributes))+b''.join(attributes),removed
hostmods=out/'host-jmods';hostmods.mkdir()
for original in (jdk/'jmods').glob('*.jmod'):
 if original.name!='java.base.jmod':continue
 with zipfile.ZipFile(original) as z:
  changed,removed=remove_hashes(z.read('classes/module-info.class'));assert removed==1
  with (hostmods/original.name).open('xb') as f:
   f.write(b'JM\x01\x00')
   with zipfile.ZipFile(f,'w',compression=zipfile.ZIP_DEFLATED) as dest:
    for name in z.namelist():dest.writestr(name,changed if name=='classes/module-info.class'else z.read(name))
# Assert this host-only accommodation is unnecessary for the actual PS4 base.
originalPolicy=json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text())
with zipfile.ZipFile(originalPolicy['moduleArchives']['java.base']['path']) as z:
 _,removed=remove_hashes(z.read('classes/module-info.class'));assert removed==0
run([jdk/'bin/jlink.exe','--module-path',str(hostmods)+os.pathsep+str(jdk/'jmods'),'--add-modules',roots,'--output',out/'host-base-image','--no-man-pages','--no-header-files'],'create-host-base-without-added-modules')
java=out/'host-base-image/bin/java.exe'
listing=run([java,'--list-modules'],'check-base-does-not-contain-additions')
names=[Path(k).stem for k in policy['payloads']if k.endswith('.jar')]
assert all(not any(line.startswith(name+'@')for line in listing.splitlines())for name in names)
modulepath=policy['outputDirectory']
http=HERE/'fabric/HttpModuleReference.java'
run([jdk/'bin/javac.exe','--module-path',modulepath,'--add-modules',','.join(names),'-d',out/'classes',http],'compile-source-HTTP-reference')
key=out/'fixture.p12'
run([jdk/'bin/keytool.exe','-genkeypair','-alias','fixture','-keystore',key,'-storetype','PKCS12','-storepass','fixture-only','-keypass','fixture-only','-dname','CN=Loopback fixture','-ext','SAN=IP:127.0.0.1','-keyalg','RSA','-keysize','2048','-validity','2','-noprompt'],'generate-local-only-TLS-fixture')
source=out/'ModulePathReference.java';source.write_text('''
import java.lang.module.*;
import java.net.*;
import java.util.*;
public class ModulePathReference {
 public static void main(String[] args)throws Exception {
  for(String name:args){
   var r=ModuleLayer.boot().configuration().findModule(name).orElseThrow().reference();
   if(!r.location().orElseThrow().getScheme().equals("file"))throw new AssertionError("Host module substituted "+name);
   System.out.println("SOURCE_MODULE "+name+" file=true");
  }
  for(String name:List.of("java.sql.Time","javax.sql.DataSource","javax.transaction.xa.XAResource","javax.naming.directory.DirContext","javax.security.sasl.Sasl","com.sun.jndi.dns.DnsContextFactory","javax.annotation.processing.Messager"))Class.forName(name);
  if(!java.sql.Time.valueOf("01:02:03").toString().equals("01:02:03"))throw new AssertionError();
  System.out.println("MODULE_PATH_REFERENCE_PASS SQL=true JNDI=true DNS=true SASL=true compilerAPI=true physicalPS4=false");
 }
}''')
run([jdk/'bin/javac.exe','--module-path',modulepath,'--add-modules',','.join(names),'-d',out/'classes',source],'compile-module-reference')
patchRoot=out/'actual-orbis-loader-policy';patch=patchRoot/'jdk/internal/module/ModuleLoaderMap$Modules.class';patch.parent.mkdir(parents=True);patch.write_bytes(Path(policy['loaderPolicyClass']['path']).read_bytes())
options=['--patch-module','java.base='+str(patchRoot),'--module-path',modulepath,'--add-modules',','.join(names)]
# 17.0.20 HTTP uses CleanerFactory; the 17.0.16 Windows fixture descriptor
# predates that qualified export. The actual source-built Orbis base already
# grants it. Match that descriptor in this fixture only, never weaken TLS.
description=run([jdk/'bin/jmod.exe','describe',originalPolicy['moduleArchives']['java.base']['path']],'check-real-Orbis-base-HTTP-exports')
assert 'qualified exports jdk.internal.ref to java.desktop java.net.http' in description
options += ['--add-exports','java.base/jdk.internal.ref=java.net.http']
for label,mode in [('interpreter',['-Xint']),('c1',['-XX:TieredStopAtLevel=1','-Xbatch','-XX:CompileThreshold=1000'])]:
 run([java,*options,*mode,'-Xverify:all','-cp',out/'classes','ModulePathReference',*names],'execute-source-modules-'+label)
 run([java,*options,*mode,'-Xverify:all','-cp',out/'classes','org.ps4java.fabric.HttpModuleReference',key],'execute-source-http-'+label)
libraries=[p for p in Path('D:/PS4-Java-Builds/minecraft-launch-content-v1/desktop-libraries').rglob('*.jar')if '-natives-'not in p.name]
client=ROOT/'.deps/gradle-cache/caches/fabric-loom/1.20.1/minecraft-client.jar'
cp=os.pathsep.join(map(str,[out/'classes',client,*libraries]))
run([jdk/'bin/javac.exe','-proc:none','-cp',cp,'-d',out/'classes',HERE/'services/OutgoingReference.java'],'compile-real-outgoing-reference')
run([java,*options,'-Xverify:all','-Dlog4j2.configurationFile=D:/PS4-Java-Builds/minecraft-launch-content-delivery-v1/run-20261020T224255252551Z/game-log4j2.xml','-cp',cp,'org.ps4java.services.OutgoingReference'],'external-source-modules-real-Minecraft-resolver-Netty-TCP-refusal-DNS-deadline')
result=dict(schema=1,status='PC_source_modular_jars_executed_with_no_host_substitution',modulePolicy=bind(policyPath),outputDirectory=str(out),hostJava=str(java),moduleOptions=options,commands=commands,physicalPs4Verified=False,modulesDoNotContainNativeLibraries=True)
target.write_text(json.dumps(result,indent=2)+'\n');print(target)
