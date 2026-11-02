from common import ROOT,HERE,LLVM,bind
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess
target=ROOT/'artifacts/launcher-loading-reference-2.22-v2.json';assert not target.exists()
bp=ROOT/'artifacts/native-launcher-build-2.22-v2.json';build=json.loads(bp.read_text());native=Path(build['outputDirectory'])
out=Path('G:/OrbisCraft-Builds/launcher-loading-reference-2.22')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[]
source=HERE/'core/loading_screen.cpp';text=source.read_text();font=(ROOT/'native/launcher-v185/assets/font.bin').as_posix();assert text.count('/app0/launcher/font.bin')==1
fixture=out/'loading_screen.cpp';fixture.write_text(text.replace('/app0/launcher/font.bin',font))
def run(c,label):
 c=list(map(str,c));r=subprocess.run(c,capture_output=True,text=True,errors='replace',timeout=90);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(label+' passed',flush=True)
run([LLVM/'clang++.exe','-std=c++17','-O2','-static','-lwinpthread','-DORBIS_LOADING_REFERENCE','-I',HERE,'-I',HERE/'core',fixture,HERE/'loading_reference.cpp','-o',out/'reference.exe'],'compile-actual-loading-owner-with-firmware-doubles')
run([out/'reference.exe'],'execute-lifecycle-error-cleanup-and-concurrent-handoff')
wrapperCommand=next(c['command']for c in build['commands']if '-c'in c['command']and c['command'][c['command'].index('-o')+1]==build['objects']['video_trace']['path']);wrapper=Path(wrapperCommand[wrapperCommand.index('-c')+1]).read_text();a=wrapper.index('int32_t __wrap_sceVideoOutOpen');b=wrapper.index('int32_t __wrap_sceVideoOutRegisterBuffers',a);body=wrapper[a:b];assert body.index('orbiscraft_loading_before_game_video()')<body.index('__real_sceVideoOutOpen(user') and 'return release<0?release:-release' in body
main=(native/'main.c').read_text();assert main.index('orbiscraft_loading_start(')<main.index('pthread_create(&thread');assert 'orbiscraft_loading_tick();ps4java_session_telemetry' in main;assert 'if(joined&&code&&wasLoading)'in main
bootstrap=(native/'zero_bootstrap_gpu.cpp').read_text();assert 'orbiscraft_copy_register(env)'in bootstrap and bootstrap.index('orbiscraft_copy_register(env)')<bootstrap.index('orbiscraft_services_loop(env)')
target.write_text(json.dumps(dict(schema=1,status='PC_actual_loading_owner_order_cleanup_concurrency_and_final_native_hooks_pass',build=bind(bp),source=bind(source),fixtureOnlyFontPathMapping=font,outputDirectory=str(out),commands=commands,loadingUsesRawVideoOutCalls=True,gameOpenRequiresSuccessfulLoadingRelease=True,loadingTicksRateLimitedTo4Hz=True,arbitraryJavaTextNotDisplayed=True,noPercentageInvented=True,preVideoFailureGetsVisibleNativeError=True,physicalPs4Verified=False),indent=2)+'\n');print(target)
