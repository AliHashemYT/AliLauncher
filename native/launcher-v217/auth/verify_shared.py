from pathlib import Path
from datetime import datetime,timezone
import subprocess,json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import ROOT,HERE,LLVM,bind
out=Path('G:/OrbisCraft-Builds/launcher-shared-capability-2.17')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
commands=[]
def run(command,label):
 command=list(map(str,command));r=subprocess.run(command,capture_output=True,text=True,timeout=120);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=command,exitCode=r.returncode,log=bind(log)));assert r.returncode==0,log.read_text();print(label+' passed',flush=True)
run([LLVM/'clang++.exe','-std=c++17','-O2','-static',HERE/'auth/shared_capability.cpp',HERE/'auth/SharedCapabilityReference.cpp','-o',out/'reference.exe'],'compile-real-shared-protocol')
run([out/'reference.exe'],'expiry-replay-permissions-size-zeroing-and-descriptor-close-fixtures')
target=ROOT/'artifacts/native-account-shared-reference-2.17-v2.json';assert not target.exists()
target.write_text(json.dumps(dict(schema=1,status='PC_protocol_fixtures_pass_not_Orbis_namespace_proof',commands=commands,source=[bind(HERE/'auth/shared_capability.cpp'),bind(HERE/'auth/shared_capability.h'),bind(HERE/'auth/SharedCapabilityReference.cpp')],consoleTested=False,realOrbisNamespaceSurvivalVerified=False),indent=2)+'\n');print(target)
