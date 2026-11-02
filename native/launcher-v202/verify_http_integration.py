"""Bind the physical failure, upstream call site, final native options and added API."""
from common import ROOT,HERE,bind
from pathlib import Path
import json,subprocess,zipfile,os,shutil
from datetime import datetime,timezone

bp=ROOT/'artifacts/native-launcher-build-2.02-v5.json';b=json.loads(bp.read_text());out=Path(b['outputDirectory'])
policyPath=ROOT/'artifacts/launcher-modulepath-1.95-v1.json';p=json.loads(policyPath.read_text())
previous=json.loads((ROOT/'artifacts/native-launcher-build-1.94-v1.json').read_text())
httpReference=ROOT/'artifacts/launcher-modulepath-reference-1.95-v1.json';r=json.loads(httpReference.read_text())
assert r['modulePolicy']==bind(policyPath)
logs=''.join(Path(c['log']['path']).read_text(errors='replace') for c in r['commands'])
assert logs.count('SOURCE_HTTP_PASS asyncPost=true redirect=true timeout=true refusal=true trustedTls=true untrustedTlsRejected=true hostnameMismatchRejected=true')==2
assert b['externalModules']==bind(policyPath)
bootstrap=(out/'zero_bootstrap_gpu.cpp').read_text()
assert 'jdk.naming.dns,java.compiler,java.net.http' in bootstrap
for path,row in p['payloads'].items():
 assert b['minecraftLaunchPayloads'][path]==row and bind(row['path'])==row
 assert 'check_file("/app0/'+path+'",'+str(row['bytes'])+',"'+row['sha256']+'"' in bootstrap
vm=json.loads((ROOT/'artifacts/launcher-vm-policy-1.97-v1.json').read_text());assert b['activeJvmArchive']==vm['activeJvmArchive'] and vm['originalArchive']==previous['activeJvmArchive']
assert b['minecraftLaunchPayloads']['runtime/lib/modules']==previous['minecraftLaunchPayloads']['runtime/lib/modules']
retained=[]
for path,row in previous['minecraftLaunchPayloads'].items():
 if path.startswith(('runtime/fabric/','runtime/ps4-zipfs-pool-classes/')) and 'fabric-loader-' not in path:
  assert b['minecraftLaunchPayloads'][path]==row,path;retained.append(path)
oldPolicy=json.loads((ROOT/'artifacts/launcher-modulepath-1.91-v2.json').read_text())
for path,row in oldPolicy['payloads'].items():
 if path.endswith('.jar'):assert b['minecraftLaunchPayloads'][path]==row
controlify=next(v for k,v in b['minecraftLaunchPayloads'].items() if k.startswith('runtime/fabric/default-mods/controlify-') and k.endswith('.jar'))
result=subprocess.run([str(ROOT/'.deps/jdk-17.0.16+8/bin/javap.exe'),'-c','-p','-classpath',controlify['path'],'dev.isxander.controlify.gui.screen.SubmitUnknownControllerScreen'],capture_output=True,text=True,timeout=60)
assert result.returncode==0
assert 'java/net/http/HttpClient.newHttpClient' in result.stdout and 'java/net/http/HttpClient.send:' in result.stdout
disassembly=out/'upstream-Controlify-submit-disassembly.txt';disassembly.write_text(result.stdout)
with zipfile.ZipFile(p['httpModule']['path']) as z:
 assert all(n in z.namelist() for n in ['java/net/http/HttpClient.class','java/net/http/HttpRequest.class','java/net/http/HttpResponse.class','java/net/http/HttpResponse$BodyHandlers.class'])
fabric=(out/'java-source/FabricBoot.java').read_text();assert 'Class.forName("java.net.http.HttpClient",false,ClassLoader.getPlatformClassLoader())' in fabric
fixture=out/('http-integration-reference-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));fixture.mkdir()
source=fixture/'HttpModuleReference.java';shutil.copyfile(HERE/'fabric/HttpModuleReference.java',source)
env=dict(os.environ)
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
commands=[]
def run(c,label):
 c=list(map(str,c));executed=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=60)
 log=fixture/(label+'.log');log.write_text(executed.stdout+executed.stderr)
 commands.append(dict(command=c,exitCode=executed.returncode,log=bind(log)))
 assert not executed.returncode,str(log)
 print(label+' passed',flush=True)
run([ROOT/'.deps/jdk-17.0.16+8/bin/javac.exe','--module-path',p['outputDirectory'],'--add-modules','java.net.http','-d',fixture/'classes',source],'compile-upstream-style-synchronous-POST-reference')
for label,mode in [('interpreter',['-Xint']),('C1',['-XX:TieredStopAtLevel=1','-Xbatch'])]:
 run([r['hostJava'],*r['moduleOptions'],*mode,'-Xverify:all','-cp',fixture/'classes','org.ps4java.fabric.HttpModuleReference',Path(r['outputDirectory'])/'fixture.p12'],'execute-upstream-style-POST-and-TLS-'+label)
target=ROOT/'artifacts/launcher-http-integration-2.02-v3.json';assert not target.exists()
target.write_text(json.dumps(dict(schema=1,status='final_native_HTTP_module_and_authentic_Controlify_call_site_bound_PC',build=bind(bp),policy=bind(policyPath),executionReference=bind(httpReference),commands=commands,fixtureSource=bind(source),physicalFailure=bind(ROOT/'artifacts/native-launcher-1.94-outcome-v1.json'),controlifyJar=controlify,upstreamCallSite=bind(disassembly),oldModAndResourcePayloadsByteIdentical=retained,oldSourceApiJarsByteIdentical=True,workingImageByteIdentical=True,vmOnlyPolicyMemberChanged=True,certificateOrHostnameValidationDisabled=False,upstreamControllerSubmissionContactedByTests=False,physicalPs4Verified=False),indent=2)+'\n');print(target)
