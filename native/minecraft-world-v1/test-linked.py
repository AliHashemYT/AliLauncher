"""Independently audit the exact 162-to-163 link/image/native delta."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,re,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-linked-session-1.63.json';assert not target.exists();inputs={}
 def bind(row):
  p=str(Path(row['path']).resolve());assert binding(p)==row,p;assert p not in inputs or inputs[p]==row;inputs[p]=row;return row
 def read(name):p=ROOT/'artifacts'/name;bind(binding(p));return json.loads(p.read_text())
 bind(binding(__file__));old=read('gpu-java-window-build-1.62.json');s=read('gpu-java-window-build-1.63-safe.json');vm=read('hotspot-world-o3-safe-v3.json');image=read('java-minecraft-world-image-v3.json');host=read('minecraft-world-final-host-v1.json');basecheck=read('minecraft-linked-session-1.62.json')
 for field in ('sourceExecutable','targetDisassembly'):
  if field in basecheck:bind(basecheck[field])
 bind(s['executable']);bind(s['worldVmBuild']);assert s['worldVmBuild']==s['heapVmBuild']==binding(ROOT/'artifacts/hotspot-world-o3-safe-v3.json')
 assert s['activeJvmArchive']==vm['hotspotArchive'] and s['runtimeImage']==vm['runtimeImage']==image['runtimeImage']
 assert vm['compilerSafetyFlags']==['-fno-strict-aliasing','-fno-delete-null-pointer-checks','-fno-omit-frame-pointer']
 interpreter=next(u for u in vm['units'] if u['member']=='share-interpreter-zero-bytecodeInterpreter.o');assert '-O3' in interpreter['command'] and '-O1' not in interpreter['command'];assert all(f in interpreter['command'] for f in vm['compilerSafetyFlags']);bind(interpreter['source']);bind(interpreter['object'])
 path=ROOT/'native/openjdk/build-zero-runtime.py';bind(binding(path));spec=importlib.util.spec_from_file_location('world_link_member_audit',path);parser=importlib.util.module_from_spec(spec);spec.loader.exec_module(parser)
 bind(old['activeJvmArchive']);bind(vm['hotspotArchive']);before=parser.archive_member_hashes(old['activeJvmArchive']['path']);after=parser.archive_member_hashes(vm['hotspotArchive']['path'])
 changed=sorted(k for k in before if before[k]!=after.get(k));assert len(after)==len(before)==510 and set(before)==set(after) and after==vm['archiveMemberHashes'] and changed==['share-interpreter-zero-bytecodeInterpreter.o','zero-hotspot-primitives.o']
 unit=next(u for u in vm['units'] if u['member']=='zero-hotspot-primitives.o');production=Path(bind(unit['source'])['path']).read_text();assert str(image['runtimeImage']['bytes'])+'ULL' in production
 flags={'heap':1024,'ram':2048,'classSpace':16,'metaspace':128}
 names={'heap':'probe_heap_bytes','ram':'max_ram_policy_bytes','classSpace':'class_space_policy_bytes','metaspace':'max_metaspace_policy_bytes'}
 for n,symbol in names.items():assert re.search(r'const uint64_t '+symbol+r' = '+str(flags[n])+r'ULL \* 1024ULL \* 1024ULL;',production)
 boot=Path(bind(s['bootstrapSource'])['path']).read_text();priorboot=Path(bind(old['bootstrapSource'])['path']).read_text()
 for token in ('"-Xmx1024m"','"-XX:MaxRAM=2048m"','"-XX:CompressedClassSpaceSize=16m"','"-XX:MaxMetaspaceSize=128m"','"-XX:ActiveProcessorCount=1"','{const_cast<char*>("exit"),reinterpret_cast<void*>(&ps4java_mc_jvm_exit)}'):assert boot.count(token)==priorboot.count(token)==1,token
 assert boot.index('ps4java_gpu_java_tls(env,stage)')<boot.index('ps4java_gpu_java_socket(env,stage)')<boot.index('ps4java_gpu_java_durability(env,stage)')<boot.index('ps4java_gpu_java_world_io(env,stage)')<boot.index('ps4java_mc_java(env,stage,')<boot.index('vm->DestroyJavaVM()')
 assert '"-Dps4java.imageio.unavailable=true"' in boot
 link=next(r['command'] for r in s['commands'] if '-pie' in r['command']);priorlink=next(r['command'] for r in old['commands'] if '-pie' in r['command']);removed=[x for x in priorlink if x not in link];added=[x for x in link if x not in priorlink]
 assert len(removed)==9 and len(added)==17
 replacements=['fault.o','main.o','zero_bootstrap_gpu.o','zero-builtin-table.o','minecraft_session.o','frame_hooks.o','telemetry.o']
 assert sorted(Path(x).name for x in removed)==sorted(replacements+[Path(old['activeJvmArchive']['path']).name,Path(old['executable']['path']).name])
 assert sorted(Path(x).name for x in added)==sorted(replacements+['cursor.o','profiler.o','logging_policy.o','permission_probe.o','world_file_dispatcher.o','world_io_session.o',Path(vm['hotspotArchive']['path']).name,Path(s['executable']['path']).name,'--wrap=glfwGetProcAddress','--wrap=fsync'])
 assert '--no-undefined' in link and '--allow-multiple-definition' not in link and '--no-inhibit-exec' not in link
 for token in priorlink:
  if token not in removed:assert link.count(token)==priorlink.count(token),token
 for token in link:
  if Path(token).is_file():bind(binding(token))
 for field in ('driverArchive','eglArchives','eglArchiveSetSha256','memoryObserverObject','gameDirectBackendObjects','gameDirectAnonymousMember','minecraftContentManifest','glProviderSource','minecraftLaunchSource'):
  if field in old:assert s[field]==old[field],field
 def rows(p):
  t=Path(bind(binding(p))['path']).read_text();a=t.index('static const Ps4jvmBuiltinSymbol table[] = {');b=t.index('\n};',a);return {name:row for row,name in re.findall(r'^\s*(\{"([^\"]+)",[^\n]+\},)\s*$',t[a:b],re.M)}
 oldactual=json.loads(Path(bind(old['actualAudioRuntimeBuild'])['path']).read_text());actual=json.loads(Path(bind(s['actualAudioRuntimeBuild'])['path']).read_text());a=rows(oldactual['tableSource']['path']);b=rows(actual['tableSource']['path']);assert len(a)==4431 and len(b)==4433 and all(b[n]==v for n,v in a.items())
 native=read('minecraft-world-io-native-v1.json');assert sorted(set(b)-set(a))==sorted(native['nativeBindings']) and actual['hotspotArchive']==vm['hotspotArchive']
 assert len(image['addedClassNames'])==437 and image['hostClassesCopied'] is False and image['existingDesktopClassBytesPreserved'] is True and image['independentlyLinkedImagesIdentical'] is True and image['optionalIconCodecFailsWithCheckedIOException'] is True
 assert host['worldAndSaveVerifiedOnHost'] and host['targetDesktopAvailabilityEnforced'] and host['allDesktopNativesBlockedToPreventHostAwtLeak'] and not host['nativeGameplayVerified']
 refs=[('minecraft-cursor-gl-reference-v2.json','checks',32),('minecraft-game-profiler-reference-v1.json','wrappedGlFunctions',12),('minecraft-execution-permission-reference-v2.json','caseCount',4),('minecraft-world-io-native-reference-v2.json','checks',45),('minecraft-world-storage-java-v2.json','expectedChecks',57),('minecraft-console-reader-reference-1.63.json','checks',440),('minecraft-console-filename-reference-1.63.json','checks',7)]
 for name,key,value in refs:
  r=read(name);assert r[key]==value,(name,key)
  for field in ('source','builder','test','fixture','header','loggingPolicy','reader','validator'):
   row=r.get(field)
   if isinstance(row,dict) and 'path' in row:bind(row)
 paths=[r['path'] for r in s['minecraftPreflightFiles']];assert len(paths)==len(set(paths))==48 and not any(x.endswith('/options.txt') for x in paths)
 for r in s['minecraftPreflightFiles']:bind(r['local'])
 assert len(s['worldIoPayloads'])==1 and s['worldIoExpectedChecks']==57
 assert s['interactiveMode']=='interactive' and not s['automaticMenuExit'] and not s['gameplayDeadlineEnabled'] and s['startupRecoverySeconds']==900 and s['startupStaleSeconds']==120
 java=read('minecraft-world-java-reference-v1.json');oldjava=Path(bind(old['glProviderSource'])['path']).read_text();newjava=Path(bind(java['source'])['path']).read_text()
 def provider(t):return t[t.index('    private static AutoCloseable openGlProvider'):t.index('    public static int run(')]
 assert provider(oldjava)==provider(newjava) and java['signatureValidationEnabled'] and not java['clientJarModified'] and not java['certificateValidationBypassed']
 out=Path('D:/PS4-Java-Builds/minecraft-linked-session-1.63')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 symbols=['Java_sun_nio_ch_FileDispatcherImpl_pwrite0','Java_sun_nio_ch_FileDispatcherImpl_readv0','Java_sun_nio_ch_FileDispatcherImpl_force0','__wrap_fsync','__wrap_glfwSwapBuffers','__wrap_glfwPollEvents','__wrap_glfwGetProcAddress','ps4java_permission_probe','ps4java_mc_jvm_exit','ps4java_gpu_finish_from_vm','ps4java_gpu_java_world_io','ps4java_game_reserve','ps4java_game_protect','ps4java_game_uncommit','ps4java_game_release']
 tool=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin/llvm-objdump.exe';bind(binding(tool));c=[str(tool),'--disassemble-symbols='+','.join(symbols),s['executable']['path']];p=subprocess.run(c,capture_output=True,text=True,timeout=90);assert p.returncode==0;log=out/'actual-final-routes.txt';log.write_text(p.stdout+p.stderr);t=p.stdout
 for n in symbols:assert t.count('<'+n+'>:')==1,n
 def body(n):return t.split('<'+n+'>:',1)[1].split('\n\n',1)[0]
 for n,callee in [('Java_sun_nio_ch_FileDispatcherImpl_pwrite0','pwrite'),('Java_sun_nio_ch_FileDispatcherImpl_readv0','readv'),('__wrap_fsync','fsync'),('__wrap_glfwSwapBuffers','glfwSwapBuffers'),('__wrap_glfwPollEvents','glfwPollEvents'),('__wrap_glfwGetProcAddress','glfwGetProcAddress'),('ps4java_mc_jvm_exit','ps4java_gpu_finish_from_vm')]:assert re.search(r'(?:callq|jmp)[^\n]+<'+re.escape(callee)+r'(?:@plt)?>',body(n)),(n,callee)
 assert re.search(r'(?:callq|jmp)[^\n]+<ps4java_cursor_draw>',t)
 assert 'mprotect' in body('ps4java_permission_probe') and 'munmap' in body('ps4java_permission_probe')
 main=(Path(s['outputDirectory'])/'main.c').read_text();assert main.count('ps4java_gpu_java_world_io_json(out);')==3 and 'ps4java_game_trace_classification' in main and 'ps4java_game_trace_sync' in main
 for row in s['gameDirectBackendObjects']:assert link.count(row['object']['path'])==1;bind(row['object'])
 result=dict(schema=1,status='actual_final_world_cursor_profile_storage_and_guarded_vm_delta_verified',session=binding(ROOT/'artifacts/gpu-java-window-build-1.63-safe.json'),sourceExecutable=s['executable'],baselineCheck=binding(ROOT/'artifacts/minecraft-linked-session-1.62.json'),flagsMiB=flags,vmPreservedMembers=508,vmChangedMembers=changed,priorRegistryRowsPreserved=4431,staticBindings=4433,addedNativeBindings=native['nativeBindings'],linkRemovedTokens=removed,linkAddedTokens=added,typedNativeRoutesVerified=True,cursorWrapperLinked=True,realFsyncPreserved=True,gameDirectCallRoutesVerified=True,unchangedExternalPreflightFiles=47,updatedBridgePreflightFiles=1,preflightFiles=48,originalGameContentUnchanged=True,interactiveNoDeadlinePreserved=True,hostWorldReloadAndSaveVerified=True,nativeGameplayVerified=False,consoleTested=False,jitEnabled=False,performanceImprovementMeasured=False,compilerSafetyFlags=vm['compilerSafetyFlags'],targetDisassembly=bind(binding(log)),command=c,inputs=list(inputs.values()))
 target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),status=result['status'])),flush=True)
if __name__=='__main__':main()
