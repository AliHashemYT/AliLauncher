from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import subprocess,json,os
target=ROOT/'artifacts/launcher-metadata-reference-2.26-v4.json';assert not target.exists()
out=Path('G:/OrbisCraft-Builds/launcher-metadata-reference-2.26')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
jdk=ROOT/'.deps/jdk-17.0.16+8/bin';commands=[];env=dict(os.environ)
for k in ['JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
def run(c,label):
 c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=150);p=out/(label+'.log');p.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(p)));assert not r.returncode,str(p);print(label+' passed',flush=True)
export=['--add-exports','java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED']
run([jdk/'javac.exe',*export,'-XDstringConcat=inline','-d',out/'classes',HERE/'fabric/ClassSpaceReference.java'],'compile-real-class-metadata-stress')
for name,space,meta in [('small','16m','128m'),('larger','64m','192m')]:
 run([jdk/'java.exe',*export,'-Xms64m','-Xmx256m','-XX:CompressedClassSpaceSize='+space,'-XX:MaxMetaspaceSize='+meta,'-cp',out/'classes','org.ps4java.fabric.ClassSpaceReference',name],'real-HotSpot-'+name+'-class-space')
bp=ROOT/'artifacts/native-launcher-build-2.26-v4.json';b=json.loads(bp.read_text());native=Path(b['outputDirectory'])
boot=(native/'zero_bootstrap_gpu.cpp').read_text();budget=(native/'budget.cpp').read_text();status=(native/'game_status.cpp').read_text()
assert '(orbiscraft_selected_fabric()||orbiscraft_selected_forge189())?"-XX:CompressedClassSpaceSize=64m":"-XX:CompressedClassSpaceSize=16m"' in boot
assert '(orbiscraft_selected_fabric()||orbiscraft_selected_forge189())?"-XX:MaxMetaspaceSize=192m":"-XX:MaxMetaspaceSize=128m"' in boot
assert 'lc_metadata_allowance_mib((orbiscraft_selected_fabric()||orbiscraft_selected_forge189()))' in budget
for key in ['compressedClassUsedBytes','compressedClassCommittedBytes','compressedClassReservedBytes','compressedClassLimitBytes','metaspaceLimitBytes']:assert key in status
assert 'MetaspaceUtils::used_bytes(Metaspace::ClassType)'in status
vm=json.loads((ROOT/'artifacts/launcher-vm-policy-1.97-v1.json').read_text());assert b['activeJvmArchive']==vm['activeJvmArchive'] and vm['oldGuardRejectsNewMetadata'] and vm['unsafeConfigurationsRejected']
assert 'ps4java_vm_metadata_supported(CompressedClassSpaceSize,MaxMetaspaceSize)'in Path(b['primitivesSource']['path']).read_text()
target.write_text(json.dumps(dict(schema=1,status='PC_real_class_metadata_limit_failure_reproduced_larger_limit_pass_native_policy_bound',build=bind(bp),source=bind(HERE/'fabric/ClassSpaceReference.java'),commands=commands,heapMiBUnchanged=2048,fabricClassSpaceMiB=64,fabricMaxMetaspaceMiB=192,extraConservativeNativeAdmissionMiB=112,vanillaAndFrontendMetadataLimitsUnchanged=True,physicalPs4Verified=False),indent=2)+'\n');print(target)
