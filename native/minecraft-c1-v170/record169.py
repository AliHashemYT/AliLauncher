"""Preserve crash evidence and reproduce the exact wrong-member link choice."""
from pathlib import Path
from datetime import datetime,timezone
import json,re,shlex,subprocess
from build import ROOT,LLVM,bind
def main():
 target=ROOT/'artifacts/minecraft-c1-1.69-crash-v1.json';assert not target.exists()
 receipt=Path('D:/PS4-Java-Builds/minecraft-c1-console-1.69/run-20261022T043344521132Z/receipt.json');r=json.loads(receipt.read_text());assert r['associatedFatalError']is True and r['collectionErrors']==[]and r['errors']==[]
 for row in r['files']:assert bind(row['path'])==row
 fatal=receipt.parent/'hs_err_gpu1.69.log';text=fatal.read_text();assert 'SIGBUS (0xa)'in text and 'BufferBlob::vtable chunks'in text and 'System.initPhase2'in text and 'nmethods=67'in text
 bp=ROOT/'artifacts/minecraft-c1-build-1.69-v3.json';b=json.loads(bp.read_text());assert b['buildId']==r['buildId']and bind(b['executable']['path'])==b['executable']
 out=Path('D:/PS4-Java-Builds/minecraft-c1-1.69-crash-audit')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 link=list(next(c['command']for c in b['revisionCommands']if '-pie'in c['command']));elf=out/'unchanged-169.elf';link[link.index('-o')+1]=str(elf);mapfile=out/'original-169-link.map';link.append('--Map='+str(mapfile))
 parts=[p.replace('\\','/')for p in link[1:]];rsp=out/'link.rsp';rsp.write_text('\n'.join(subprocess.list2cmdline([s])for s in parts)+'\n');assert shlex.split(rsp.read_text())==parts
 p=subprocess.run([link[0],'@'+str(rsp)],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180);log=out/'relink.log';log.write_text(p.stdout+p.stderr);assert not p.returncode,str(log)
 a=bind(elf);assert a['sha256']==b['executable']['sha256']and a['bytes']==b['executable']['bytes'],'Link reproduction not byte-identical'
 lines=mapfile.read_text().splitlines();selected=[l for l in lines if 'vtableStubs_x86_'in l];assert any('cpu-x86-vtableStubs_x86_32.o' in l for l in selected)and not any('cpu-x86-vtableStubs_x86_64.o'in l for l in selected)
 source=ROOT/'.deps/openjdk17-bsd/src/hotspot/cpu/x86';src32=source/'vtableStubs_x86_32.cpp';src64=source/'vtableStubs_x86_64.cpp';gmk=ROOT/'.deps/openjdk17-bsd/make/hotspot/lib/CompileJvm.gmk'
 assert '__ movptr(rax, Address(rcx, oopDesc::klass_offset_in_bytes()));'in src32.read_text();assert '__ load_klass(rax, j_rarg0, tmp_load_klass);'in src64.read_text();assert 'JVM_EXCLUDE_PATTERNS += x86_32'in gmk.read_text()
 result=dict(schema=1,status='confirmed_wrong_architecture_dispatch_generator_selected_in_1.69',runId=r['runId'],buildId=r['buildId'],packageSha256=r['packageSha256'],receiverReceipt=bind(receipt),fatal=bind(fatal),fatalSignal='SIGBUS',nativeSignalCode=3,reportedVmElapsedSeconds=13.415682,problematicBlob='vtable chunks',pc='0x24a51815b',crashInstructionBytes='ff 63 40',stubReceiverLoadBytes='48 8b 41 08',stubReceiverRegister='RCX (32-bit HotSpot Java convention)',actualAmd64ReceiverRegister='RSI (SysV j_rarg0)',currentCompiledCaller='java.util.HashMap.hash(Object)',javaStartupPath='HashSet.add -> Set.copyOf -> module Configuration.reads -> ModuleLayer -> ModuleBootstrap -> System.initPhase2',compiledMethodsAtFault=67,codeCacheUsedKiB=1026,codeCacheMaximumKiB=65536,gcEvents=0,minecraftStarted=False,expandedGameVmSuiteStarted=False,worldLoadingAttempted=False,watchdogExpired=False,controlledExit=False,emptyNativeFaultFileIsNotNoCrash=True,byteIdenticalRelink=a,originalElf=b['executable'],linkMap=bind(mapfile),selectedGeneratorMapLines=selected,source32=bind(src32),source64=bind(src64),upstreamArchitectureExclusion=bind(gmk),command=link,commandExitCode=p.returncode,commandLog=bind(log),fix='Remove all three unintended x86_32 generator units from new C1 game archive; retain every other archive member byte-for-byte, reject remaining duplicate strong definitions and prove x86_64 vtable selection in final link map. Add real compiled virtual/interface/HashSet regression to same Minecraft VM.',scope='1.68 remains verified for its filtered tested methods. It did not prove unrestricted virtual dispatch. 1.69 crashes before JNI_CreateJavaVM returns; no Minecraft JIT performance result exists.')
 target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(report=str(target),byteIdenticalRelink=True,selected32BitGenerator=True)))
if __name__=='__main__':main()
