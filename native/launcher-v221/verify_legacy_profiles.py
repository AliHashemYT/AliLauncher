"""Execute production store/UI legacy-profile actions with synthetic world markers only."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, subprocess, os
from common import ROOT, HERE, LLVM, bind

out=Path('G:/OrbisCraft-Builds/launcher-legacy-profiles-2.21')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
commands=[];core=HERE/'core';manifest=out/'legacy189-ready.ini'
fabric=out/'fabric-ready.ini';fabric.write_text('schema=1\nready=true\n')
source=(core/'store.cpp').read_text().replace('/app0/launcher/legacy189-ready.ini',manifest.as_posix()).replace('/app0/runtime/fabric/ready.ini',fabric.as_posix())
host=out/'store-host.cpp';host.write_text(source)
stub=out/'platform-stub.cpp';stub.write_text('extern "C" { bool orbiscraft_platform_session_enabled(){return true;} int orbiscraft_platform_session_preference(bool){return 0;} int orbiscraft_platform_session_forget(){return 0;} }')
files=[host,core/'ui.cpp',core/'ui_layout.cpp',core/'catalog_ui.cpp',core/'account.cpp',HERE/'reference_legacy_profiles.cpp',stub]
env=dict(os.environ)
def run(cmd,label):
    cmd=list(map(str,cmd));r=subprocess.run(cmd,cwd=out,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=120,env=env)
    log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=cmd,exitCode=r.returncode,log=bind(log)))
    if r.returncode:raise RuntimeError(str(log))
run([LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',core,'-I',HERE/'input','-I',HERE/'auth','-I',ROOT/'native/lwjgl/glfw/devices','-include','errno.h','-include',core/'host_posix.h',*files,'-o',out/'reference.exe'],'compile-production-store-ui')
def fixture(root):
    p=root/'instances/i-bench204-fo';(p/'game/saves/preserved/playerdata').mkdir(parents=True);(p/'game/config').mkdir();(p/'game/mods').mkdir()
    (p/'instance.ini').write_text('schema=2\nid=i-bench204-fo\nname=Bench 204 Fabric Smooth\nminecraft=1.20.1\nloader=fabric\nheapMiB=2048\nlastPlayed=123\nfabricLoader=0.16.14\ntemplate=modpack\ngameMode=auto\ncompatibility=experimental\n')
    (p/'game/saves/preserved/playerdata/marker.dat').write_bytes(b'NEVER COPY SYNTHETIC PLAYER DATA')
    (p/'game/config/controlify.json').write_text('{"syntheticControllerId":"preserve"}')
    (p/'game/config/graphics.ini').write_text('preserveRendering=true\n');return p
def tree(p):return {x.relative_to(p).as_posix():hashlib.sha256(x.read_bytes()).hexdigest()for x in p.rglob('*')if x.is_file()}
def check_clean(root):
    for p in (root/'instances').iterdir():
        if p.name=='i-bench204-fo':continue
        assert all(not list((p/'game'/d).iterdir())for d in ['saves','mods','logs','screenshots','resourcepacks','shaderpacks'])
        assert not(p/'game/servers.dat').exists()and not(p/'game/usercache.json').exists()
        assert (p/'game/config/orbiscraft-legacy189.ini').is_file()
        assert not(p/'game/config/controlify.json').exists()
missing=out/'missing';fixture(missing);run([out/'reference.exe','absent',missing.as_posix()],'absent-capability-refuses-play-and-auto-seed')
for n,data in enumerate(['schema=1\nversion=1.8.9\nstatus=verified\nnativeApi=true\n','schema=1\nversion=1.8.9\nstatus=experimental\nnativeApi=false\n','schema=1\nversion=1.8.9\nstatus=experimental\nnativeApi=true\nnativeApi=true\n','schema=1\nversion=1.20.1\nstatus=experimental\nnativeApi=true\n']):
    manifest.write_text(data);root=out/('invalid-'+str(n));fixture(root);run([out/'reference.exe','invalid',root.as_posix()],'invalid-capability-'+str(n))
manifest.write_text('schema=1\nversion=1.8.9\nstatus=experimental\nnativeApi=true\nforge=false\n')
state=out/'state';bench=fixture(state);before=tree(bench);run([out/'reference.exe','seed',state.as_posix()],'seed-four-clean-starters-preserves-standard-default');assert tree(bench)==before
check_clean(state);run([out/'reference.exe','restart',state.as_posix()],'separate-process-restart-idempotence');assert tree(bench)==before
manifest.write_text('schema=1\nversion=1.8.9\nstatus=experimental\nnativeApi=true\nforge=true\n');run([out/'reference.exe','forge',state.as_posix()],'forge-requires-separate-native-capability')
run([out/'reference.exe','ui',state.as_posix()],'native-ui-creates-all-four-versioned-targets');assert tree(bench)==before;check_clean(state)
run([out/'reference.exe','deleted',state.as_posix()],'deleted-starter-is-not-recreated');assert tree(bench)==before
rollback=out/'rollback';rollback_bench=fixture(rollback)
run([out/'reference.exe','rollback-resave',rollback.as_posix()],'resave-existing-non-forge-and-roundtrip-forge')
def metadata_fields(path):return dict(line.split('=',1)for line in path.read_text().splitlines())
wire_keys=['schema','id','name','minecraft','loader','heapMiB','lastPlayed','fabricLoader','template','gameMode','compatibility']
for profile in (rollback/'instances').iterdir():
    meta=profile/'instance.ini';fields=metadata_fields(meta)
    old_wire=''.join(key+'='+fields[key]+'\n'for key in wire_keys).encode('utf8')
    if fields['loader']=='forge':assert meta.read_bytes()==old_wire+b'forgeLoader=11.15.1.2318\n'
    else:assert meta.read_bytes()==old_wire and b'forgeLoader='not in meta.read_bytes()
# Compile the untouched 2.15 production parser and its ORIGINAL struct layout.
# This catches unknown-field rollback failures that testing only the new parser misses.
old_core=ROOT/'native/launcher-v215/core'
old_host=out/'original-215-store-host.cpp';old_host.write_text((old_core/'store.cpp').read_text())
rollback_reference=out/'original-215-parser-reference.cpp';rollback_reference.write_text('''#include "store.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <fcntl.h>
int main(int argc,char**argv){_set_fmode(_O_BINARY);assert(argc==2);LcStore s;assert(!lc_init(&s,argv[1]));assert(s.count==3);bool fabric=false,vanilla=false,legacy=false;
for(int k=0;k<s.count;k++){auto&i=s.items[k];assert(strcmp(i.loader,"forge"));if(!strcmp(i.id,"i-bench204-fo"))fabric=!strcmp(i.loader,"fabric")&&!strcmp(i.minecraft,"1.20.1")&&i.heap==2048;if(!strcmp(i.name,"Rollback Vanilla"))vanilla=!strcmp(i.loader,"vanilla")&&!strcmp(i.minecraft,"1.20.1");if(!strcmp(i.name,"Rollback Legacy Vanilla"))legacy=!strcmp(i.loader,"vanilla")&&!strcmp(i.minecraft,"1.8.9");}assert(fabric&&vanilla&&legacy);puts("ORIGINAL_215_PARSER_PASS nonForge=3 forgeIntentionallyUnsupported=true");}
''')
run([LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',old_core,'-include','errno.h','-include',old_core/'host_posix.h',old_host,rollback_reference,'-o',out/'original-215-reference.exe'],'compile-untouched-215-parser-original-layout')
run([out/'original-215-reference.exe',rollback.as_posix()],'original-215-parser-accepts-all-resaved-non-forge-profiles')
platform=(core/'platform.cpp').read_text();assert 'orbiscraft_selected_legacy189' in platform and 'orbiscraft_selected_forge189' in platform and '!lc_launch_supported(&store.items[i])' in platform
result=dict(schema=1,status='PC_actual_native_store_ui_legacy_profiles_pass',commands=commands,sources=[bind(p)for p in [core/'store.cpp',core/'store.h',core/'ui.cpp',core/'ui_layout.cpp',core/'catalog_ui.cpp',core/'platform.cpp',core/'platform.h',HERE/'reference_legacy_profiles.cpp',HERE/'verify_legacy_profiles.py']],rollbackOriginalParserSources=[bind(old_core/'store.cpp'),bind(old_core/'store.h')],nonForgeMetadataByteIdenticalTo215WireFormat=True,nonForgeResavesAcceptedByOriginal215Parser=True,forgeLoaderRoundtripPass=True,fourCleanTargetsCreated=True,existingStandardDefaultPreserved=True,syntheticWorldPlayerControllerAndGraphicsDataUnchanged=True,legacyLaunchRequiresPackagedNativeCapability=True,forgeRequiresSeparateCapability=True,unsupportedCatalogVersionsBlocked=True,deletedStarterNotRecreated=True,physicalPs4Verified=False,consoleDataTouched=False,outputDirectory=str(out))
target=out/'receipt.json';target.write_text(json.dumps(result,indent=2)+'\n');print(target)
