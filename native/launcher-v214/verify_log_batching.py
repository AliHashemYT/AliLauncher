from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess
target=ROOT/'artifacts/launcher-log-batch-reference-2.14-v1.json';assert not target.exists()
out=Path('G:/OrbisCraft-Builds/log-batch-reference-2.14')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
old=ROOT/'native/launcher-v203/auth/AuthLogGuard.java';legacy=out/'LegacyAuthLogGuard.java';legacy.write_text(old.read_text().replace('AuthLogGuard','LegacyAuthLogGuard'),encoding='utf-8')
env=dict(os.environ)
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
commands=[]
for c,label in [([ROOT/'.deps/jdk-17.0.16+8/bin/javac.exe','-encoding','UTF-8','-d',out,legacy,HERE/'auth/AuthLogGuard.java',HERE/'auth/AuthLogGuardPerformanceReference.java'],'compile-legacy-and-batched-guards'),([ROOT/'.deps/jdk-17.0.16+8/bin/java.exe','-cp',out,'org.ps4java.auth.AuthLogGuardPerformanceReference'],'compare-stream-redaction-and-count-writes')]:
 c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',timeout=90);log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(r.stdout.strip())
target.write_text(json.dumps(dict(schema=1,status='PC_split_token_streaming_redaction_equivalent_output_batched_not_PS4_speedup',sources=[bind(old),bind(HERE/'auth/AuthLogGuard.java'),bind(HERE/'auth/AuthLogGuardPerformanceReference.java')],commands=commands,worldSaveWritesChanged=False,physicalPs4Verified=False),indent=2)+'\n',encoding='utf-8');print(target)
