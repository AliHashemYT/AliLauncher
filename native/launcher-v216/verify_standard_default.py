"""Execute the production store across fresh host processes, with synthetic saves."""
from common import ROOT,HERE,LLVM,bind
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,shutil,hashlib
target=ROOT/'artifacts/launcher-standard-default-reference-2.16-v1.json';assert not target.exists()
bp=ROOT/'artifacts/native-launcher-build-2.16-v3.json'
out=Path('G:/OrbisCraft-Builds/launcher-standard-default-reference-2.16')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
tp=ROOT/'artifacts/launcher-standard-template-2.15-v1.json';template=json.loads(tp.read_text());row=template['files'][0];overlay=Path(row['path'])
for part in Path(row['relative']).parts:overlay=overlay.parent
for row in template['files']:assert bind(overlay/row['relative'])=={k:row[k]for k in ['path','bytes','sha256']}
pack=json.loads((ROOT/'artifacts/fabulously-optimized-seed-1.96-v1.json').read_text());fo=Path(pack['packageRoot'])/'runtime/fabric/fabulously-optimized-5.2.8'
ready=Path(json.loads((ROOT/'artifacts/fabric-resource-pool-1.94-v1.json').read_text())['packageRoot'])/'runtime/fabric/ready.ini'
original=(HERE/'core/store.cpp').read_text();commands=[]
def run(c,label):
 c=list(map(str,c));p=subprocess.run(c,cwd=out,capture_output=True,text=True,errors='replace',timeout=180);log=out/(label+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);print(label+' passed',flush=True)
def compile_store(path,exe):
 mapped=original.replace('/app0/runtime/fabric/fabulously-optimized-5.2.8',fo.as_posix()).replace('/app0/runtime/fabric/ready.ini',ready.as_posix()).replace('/app0/launcher/templates/fabric-1.20.1-standard',path.as_posix())
 host=out/(exe+'.cpp');host.write_text(mapped)
 run([LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',HERE/'core','-include','errno.h','-include',HERE/'core/host_posix.h',host,HERE/'reference_default.cpp','-o',out/(exe+'.exe')],'compile-'+exe)
 return out/(exe+'.exe')
exe=compile_store(overlay,'reference')
def fixture(root,id,name,loader='fabric',version='1.20.1'):
 p=root/'instances'/id;(p/'game/saves/keep/playerdata').mkdir(parents=True);(p/'game/config').mkdir();(p/'game/mods').mkdir()
 (p/'instance.ini').write_text(f'schema=2\nid={id}\nname={name}\nminecraft={version}\nloader={loader}\nheapMiB=2048\nlastPlayed=123\nfabricLoader=0.16.14\ntemplate=modpack\ngameMode=auto\ncompatibility=experimental\n')
 (p/'game/saves/keep/playerdata/synthetic-player.dat').write_bytes(b'SYNTHETIC NEVER COPY PLAYER DATA')
 (p/'game/servers.dat').write_bytes(b'SYNTHETIC NEVER COPY SERVER HISTORY')
 (p/'game/config/controlify.json').write_text('{"controllerUID":"synthetic-private-calibration"}')
 return p
def digest_tree(p):return {q.relative_to(p).as_posix():hashlib.sha256(q.read_bytes()).hexdigest()for q in p.rglob('*')if q.is_file()}
existing=out/'existing';bench=fixture(existing,'i-bench204-fo','Bench 204 Fabric Smooth');fixture(existing,'i-old-fo','Old pack');fixture(existing,'i-same-name','Bench 204 Fabric Smooth');fixture(existing,'i-other-vanilla','Other Vanilla','vanilla')
before=digest_tree(existing/'instances');run([exe,'existing',existing.as_posix()],'existing-exact-id-preferred-without-mutating-instances');assert digest_tree(existing/'instances')==before
pref=existing/'default-profile.ini';prefStat=pref.stat().st_mtime_ns;run([exe,'restart',existing.as_posix()],'separate-process-default-persistence');assert pref.stat().st_mtime_ns==prefStat and digest_tree(existing/'instances')==before
assert not (existing/'selected.ini').exists()and not(existing/'active.lock').exists()
run([exe,'active',existing.as_posix()],'default-cannot-redirect-active-play-ticket');assert digest_tree(bench)=={k[len('i-bench204-fo/'):]:v for k,v in before.items()if k.startswith('i-bench204-fo/')}
fresh=out/'fresh';run([exe,'fresh',fresh.as_posix()],'fresh-real-fo49-without-world-or-player-data');first=next((fresh/'instances').iterdir());firstId=first.name;freshBefore=digest_tree(first)
def check_clean(p):
 game=p/'game';assert all(not list((game/n).iterdir())for n in ['saves','logs','screenshots'])
 assert not(game/'servers.dat').exists()and not(game/'usercache.json').exists()
 assert len(list((game/'mods').glob('*.jar')))==49
 assert {q.name:hashlib.sha256(q.read_bytes()).hexdigest()for q in(game/'mods').glob('*.jar')}=={q.name:hashlib.sha256(q.read_bytes()).hexdigest()for q in(fo/'mods').glob('*.jar')}
 for row in template['files']:assert hashlib.sha256((game/row['relative']).read_bytes()).hexdigest()==row['sha256']
 for q in game.rglob('*'):
  if q.is_file()and q.suffix in ['.json','.txt','.properties','.ini','.toml']:assert b'synthetic-private-calibration'not in q.read_bytes()
 assert (p/'preset-orbiscraft-1.20.1.ini').is_file()
check_clean(first);run([exe,'fresh-restart',fresh.as_posix()],'fresh-separate-process-persistence');assert digest_tree(first)==freshBefore
run([exe,'create',fresh.as_posix()],'additional-clean-fabric-instance-preserves-default');assert digest_tree(first)==freshBefore
for p in(fresh/'instances').iterdir():check_clean(p)
assert len(list((fresh/'instances').iterdir()))==2
invalid=out/'invalid';fixture(invalid,'i-unsupported','Future','fabric','1.21');fixture(invalid,'i-vanilla','Vanilla','vanilla')
invalidBefore=digest_tree(invalid/'instances')
for n,value in enumerate(['../../outside','i-unsupported','i-vanilla','i-missing','i-vanilla\nextra=malformed']):
 (invalid/'default-profile.ini').write_text('schema=1\nminecraft=1.20.1\nloader=fabric\nid='+value+'\n');run([exe,'invalid',invalid.as_posix()],'invalid-preference-'+str(n))
assert digest_tree(invalid/'instances')==invalidBefore
broken=out/'missing-template';brokenExe=compile_store(broken,'missing-template-reference');run([brokenExe,'failure',(out/'failed-stage').as_posix()],'failed-template-never-publishes-incomplete-instance')
platform=(HERE/'core/platform.cpp').read_text();assert 'int preferred=lc_default_index(&store)'in platform and 'ui.selected=preferred'in platform and 'startup_default_profile'in platform
result=dict(schema=1,status='PC_production_native_store_executed_with_separate_processes_and_synthetic_save_sentinels',build=bind(bp),template=bind(tp),preferredExistingInstance='i-bench204-fo',existingInstanceTreesUnchanged=True,preferenceSeparateFromActiveGameSelection=True,noPlayOrWorldCopyOnStartup=True,separateProcessPersistencePass=True,freshInstancesContainNoBenchmarkPlayerData=True,freshModCount=49,freshModsByteIdenticalToVerifiedSeed=True,invalidPreferencesIgnored=True,failedTemplateNotPublished=True,physicalPs4Verified=False,physicalRebootVerified=False,commands=commands,sources=[bind(HERE/'core/store.cpp'),bind(HERE/'core/store.h'),bind(HERE/'core/standard_template_files.h'),bind(HERE/'core/platform.cpp'),bind(HERE/'reference_default.cpp')],outputDirectory=str(out))
target.write_text(json.dumps(result,indent=2)+'\n');print(target)
