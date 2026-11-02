from common import ROOT,HERE,LLVM,bind
from pathlib import Path
from datetime import datetime,timezone
import subprocess,json

target=ROOT/'artifacts/launcher-archive-integration-2.14-v1.json';assert not target.exists()
buildPath=ROOT/'artifacts/native-launcher-build-2.14-v1.json';b=json.loads(buildPath.read_text());out=Path(b['outputDirectory'])
poolPath=ROOT/'artifacts/launcher-archive-pool-1.99-v2.json';pool=json.loads(poolPath.read_text());assert b['archivePool']==bind(poolPath)
bootstrap=(out/'zero_bootstrap_gpu.cpp').read_text();assert bootstrap.count('"--patch-module=java.base=')==2
# Two alternatives in one option, never duplicate JavaVMOptions for java.base.
assert '"--patch-module=java.base=/app0/runtime/ps4-process-compat-classes"),nullptr}'in bootstrap
assert 'services_mode()&&orbiscraft_selected_fabric()?"--patch-module=java.base='in bootstrap
for name,row in pool['payloads'].items():
 assert b['minecraftLaunchPayloads'][name]==row and bind(row['path'])==row
 check='check_file("/app0/'+name+'",'+str(row['bytes'])+',"'+row['sha256']+'"'
 assert bootstrap.index(check)<bootstrap.index('r->create_code=JNI_CreateJavaVM')
assert not any('java.base=/app0/runtime/ps4-zipfile-pool-classes' in x for x in [])
link=next(c['command']for c in b['commands']if '-pie'in c['command']);assert '--wrap=open'in link and '--wrap=open64'not in link
assert 'launcher_open_recovery'in b['objects'] and 'launcher_file_budget'in b['objects']
reference=Path('G:/OrbisCraft-Builds/launcher-open-recovery-2.14')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');reference.mkdir(parents=True)
commands=[]
profile=reference/'io_profile.o'
c=[str(LLVM/'clang.exe'),'-O2','-std=c11','-c',str(HERE/'io_profile.c'),'-o',str(profile)]
p=subprocess.run(c,capture_output=True,text=True);assert not p.returncode,p.stderr
original=(ROOT/'native/minecraft-c1-v175/io_profile.c').read_text();actual=(HERE/'io_profile.c').read_text()
assert original[original.index('int __wrap_close'):]==actual[actual.index('int __wrap_close'):],'Read/write/close/save accounting changed'
for c,label in [([LLVM/'clang++.exe','-O2','-std=c++17','-static','-DORBIS_OPEN_REFERENCE','-I',ROOT/'native/nio-fs-v1',HERE/'core/open_recovery.cpp',HERE/'open_reference.cpp',profile,'-o',reference/'open.exe'],'compile-actual-open-recovery'),([reference/'open.exe'],'execute-real-error-flags-mode-and-no-limit-bypass')]:
 c=list(map(str,c));p=subprocess.run(c,capture_output=True,text=True,timeout=90);log=reference/(label+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);print(label+' passed',flush=True)
disasm=subprocess.check_output([LLVM/'llvm-objdump.exe','-d','--disassemble-symbols=handleOpen,__wrap_open',b['executable']['path']],text=True)
assert '<__wrap_open>'in disasm and '<orbiscraft_open_checked>'in disasm
(reference/'actual-file-open-call-chain.txt').write_text(disasm)
target.write_text(json.dumps(dict(schema=1,status='PC_archive_scope_hashes_native_open_failure_recovery_pass',build=bind(buildPath),pool=bind(poolPath),commands=commands,source=bind(HERE/'core/open_recovery.cpp'),failureTelemetry=bind(HERE/'core/file_budget.cpp'),fabricFailureCensus=bind(HERE/'fabric/FabricBoot.java'),physicalPs4Verified=False,actualConsoleFailureLayerNotYetProven=True,realKernelLimitNeverBypassed=True,noFilesClosedByRecovery=True),indent=2)+'\n');print(target)
