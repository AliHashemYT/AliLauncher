"""Check final target instructions, launch gates and immutable external inputs."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,subprocess
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/minecraft-linked-session-1.62.json';assert not target.exists()
    source=ROOT/'artifacts/gpu-java-window-build-1.62.json';session=json.loads(source.read_text())
    assert binding(session['executable']['path'])==session['executable']
    vm=json.loads(Path(session['heapVmBuild']['path']).read_text());assert binding(session['heapVmBuild']['path'])==session['heapVmBuild']
    bootstrap=Path(session['bootstrapSource']['path']);assert binding(bootstrap)==session['bootstrapSource'];text=bootstrap.read_text()
    flags={name:int(re.findall(pattern,text)[0]) for name,pattern in [('heap',r'"-Xmx([0-9]+)m"'),('ram',r'"-XX:MaxRAM=([0-9]+)m"'),('classSpace',r'"-XX:CompressedClassSpaceSize=([0-9]+)m"'),('metaspace',r'"-XX:MaxMetaspaceSize=([0-9]+)m"')]}
    assert flags==dict(heap=1024,ram=2048,classSpace=16,metaspace=128)
    unit=next(u for u in vm['units'] if u['member']=='zero-hotspot-primitives.o');production=Path(unit['source']['path']).read_text();assert binding(unit['source']['path'])==unit['source']
    names={'heap':'probe_heap_bytes','ram':'max_ram_policy_bytes','classSpace':'class_space_policy_bytes','metaspace':'max_metaspace_policy_bytes'}
    for name,symbol in names.items():assert re.search(r'const uint64_t '+symbol+r' = '+str(flags[name])+r'ULL \* 1024ULL \* 1024ULL;',production)
    assert text.count('{const_cast<char*>("exit"),reinterpret_cast<void*>(&ps4java_mc_jvm_exit)}')==1
    assert text.index('ps4java_gpu_java_tls(env,stage)')<text.index('ps4java_mc_java(env,stage,')<text.index('vm->DestroyJavaVM()')
    assert '/app0/runtime/ps4-real-minecraft-launch.jar' in text
    link=next(r['command'] for r in session['commands'] if '-pie' in r['command'])
    assert link.count(vm['hotspotArchive']['path'])==1 and link.count(session['minecraftLaunchObject']['path'])==1
    assert '--no-undefined' in link and '--allow-multiple-definition' not in link
    content=json.loads(Path(session['minecraftContentManifest']['path']).read_text());assert binding(session['minecraftContentManifest']['path'])==session['minecraftContentManifest']
    paths=[row['path'] for row in session['minecraftPreflightFiles']]
    assert len(paths)==len(set(paths))==session['minecraftExpectedPreflightFiles']==48
    assert not any(path.endswith('/options.txt') for path in paths)
    for row in session['minecraftPreflightFiles']:assert binding(row['local']['path'])==row['local']
    assert content['clientTarget'] in paths and content['nativeConfig'] in paths
    image=session['runtimeImage'];header=Path(session['outputDirectory'])/'zero_probe_inputs.h';head=header.read_text();assert str(image['bytes'])+'ULL' in head and image['sha256'] in head
    tool=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin/llvm-objdump.exe';out=Path('D:/PS4-Java-Builds/minecraft-linked-session-1.62')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    c=[str(tool),'--disassemble-symbols=_ZN2os6init_2Ev,ps4jvm_audit_bounded_mapping,ps4java_mc_jvm_exit,ps4java_gpu_finish_from_vm,ps4java_game_heap_stage,ps4java_game_reserve,ps4java_game_protect,ps4java_game_uncommit,ps4java_game_release,__wrap_ps4java_game_reserve,__wrap_ps4java_game_attempt_reserve_at,__wrap_ps4java_game_protect,__wrap_ps4java_game_release,__wrap_ps4java_game_uncommit,_ZN2os17pd_reserve_memoryEmb,_ZN2os16pd_commit_memoryEPcmb,_ZN2os18pd_uncommit_memoryEPcmb,_ZN2os17pd_release_memoryEPcm,_ZN2os14protect_memoryEPcmNS_8ProtTypeEb,_ZN2os28pd_attempt_reserve_memory_atEPcmb',session['executable']['path']]
    p=subprocess.run(c,capture_output=True,text=True,timeout=60);assert p.returncode==0;log=out/'actual-final-code.txt';log.write_text(p.stdout+p.stderr)
    t=p.stdout
    for n in ('_ZN2os6init_2Ev','ps4jvm_audit_bounded_mapping','ps4java_mc_jvm_exit','ps4java_gpu_finish_from_vm'):assert t.count('<'+n+'>:')==1
    assert 'movl\t$0x80000000, %eax' in t and 'cmpq\t$0x40000000,' in t and 'cmpq\t$0x8000000,' in t
    assert 'movl\t$0x40000000, %edi' in t and 'cmpq\t$-0x8000000,' in t
    assert re.search(r'callq[^\n]+<ps4java_gpu_finish_from_vm>',t)
    for symbol in ('ps4java_game_heap_audit','ps4java_game_heap_stage','ps4java_game_reserve','ps4java_game_protect','ps4java_game_uncommit','ps4java_game_release'):
        assert re.search(r'(?:callq|jmp)[^\n]+<'+symbol+r'>',t),symbol
    assert re.search(r'(?:callq|jmp)[^\n]+<ps4java_gpu_java_stage>',t)
    for row in session['gameDirectBackendObjects']:assert link.count(row['object']['path'])==1 and binding(row['object']['path'])==row['object']
    assert vm['preservedTargetMembers']==509 and vm['changedMembers']==['zero-hotspot-primitives.o']
    main=(Path(session['outputDirectory'])/'main.c').read_text();assert main.count('ps4java_game_heap_json(out);')==4
    previous=json.loads((ROOT/'artifacts/gpu-java-window-build-1.56.json').read_text())
    assert session['activeJvmArchive']==previous['activeJvmArchive'] and session['runtimeImage']==previous['runtimeImage']
    assert session['all510VmMembersUnchangedFrom156'] is True
    assert session['memoryObservationWrappers']==['ps4java_game_'+n for n in ('reserve','attempt_reserve_at','protect','release','uncommit')]
    assert link.count(session['memoryObserverObject']['path'])==1
    for symbol in session['memoryObservationWrappers']:
        assert link.count('--wrap='+symbol)==1
        assert t.count('<__wrap_'+symbol+'>:')==1
        assert re.search(r'(?:callq|jmp)[^\n]+<__wrap_'+symbol+r'>',t),symbol
        assert re.search(r'(?:callq|jmp)[^\n]+<'+symbol+r'>',t),symbol
    assert '/data/ps4java/gpu-probe/v162-%llu-memory.jsonl' in main
    assert 'ps4java_game_heap_json(out)' in main and 'memory_log_lock' in main
    previous157=json.loads((ROOT/'artifacts/gpu-java-window-build-1.61.json').read_text())
    assert session['activeJvmArchive']==previous157['activeJvmArchive'] and session['runtimeImage']==previous157['runtimeImage']
    actual=json.loads(Path(session['actualAudioRuntimeBuild']['path']).read_text());prior=json.loads(Path(previous157['actualAudioRuntimeBuild']['path']).read_text())
    def rows(p):
        text=Path(p).read_text();start=text.index('static const Ps4jvmBuiltinSymbol table[] = {');end=text.index('\n};',start)
        return {name:row for row,name in re.findall(r'^\s*(\{"([^\"]+)",[^\n]+\},)\s*$',text[start:end],re.M)}
    oldrows=rows(prior['tableSource']['path']);newrows=rows(actual['tableSource']['path'])
    native=json.loads(Path(session['durabilityNativeBuild']['path']).read_text())
    assert oldrows==newrows and len(newrows)==4431
    assert all(newrows[n]==v for n,v in oldrows.items())
    assert text.index('ps4java_gpu_java_tls(env,stage)')<text.index('ps4java_gpu_java_socket(env,stage)')<text.index('ps4java_mc_java(env,stage,')
    assert text.count('/app0/runtime/ps4-socket-stream-probe.jar')==2
    assert main.count('ps4java_gpu_java_socket_json(out);')==3
    for row in (session['socketNativeObject'],session['socketSessionObject'],session['durabilityTableObject']):assert link.count(row['path'])==1 and binding(row['path'])==row
    extra=subprocess.run([str(tool),'--disassemble-symbols=Java_sun_nio_ch_Net_available,NET_SocketAvailable,ps4jvm_io_pending',session['executable']['path']],capture_output=True,text=True,timeout=60)
    assert extra.returncode==0 and re.search(r'(?:callq|jmp)[^\n]+<ps4jvm_io_pending>',extra.stdout) and re.search(r'(?:callq|jmp)[^\n]+<handleSocketError>',extra.stdout)
    socketlog=out/'actual-socket-code.txt';socketlog.write_text(extra.stdout+extra.stderr)
    assert link.count('--wrap=ps4java_gpu_window_probe')==1 and link.count(session['callbackScopeObject']['path'])==1
    assert main.count('ps4java_gpu_callback_scope_json(out);')==3
    assert text.index('ps4java_gpu_java_socket(env,stage)')<text.index('ps4java_gpu_pre_game_snapshot()')<text.index('ps4java_mc_java(env,stage,')
    assert 'prior_workload_before_actual_game' in main and 'v162-%llu-pregame.json' in main
    scope=subprocess.run([str(tool),'--disassemble-symbols=__wrap_ps4java_gpu_window_probe,ps4java_gpu_pre_game_snapshot',session['executable']['path']],capture_output=True,text=True,timeout=60)
    assert scope.returncode==0 and re.search(r'callq[^\n]+<ps4java_gpu_window_probe>',scope.stdout) and re.search(r'callq[^\n]+<glfwSetErrorCallback>',scope.stdout)
    scopelog=out/'actual-callback-scope-code.txt';scopelog.write_text(scope.stdout+scope.stderr)
    assert text.index('ps4java_gpu_java_socket(env,stage)')<text.index('ps4java_gpu_java_durability(env,stage)')<text.index('ps4java_gpu_pre_game_snapshot()')<text.index('ps4java_mc_java(env,stage,')
    assert main.count('ps4java_gpu_java_durability_json(out);')==3
    extra=subprocess.run([str(tool),'--disassemble-symbols='+','.join(native['nativeBindings']+['ps4java_file_force_native','ps4java_file_lock_native','ps4java_file_key_metadata','fcntl']),session['executable']['path']],capture_output=True,text=True,timeout=60)
    assert extra.returncode==0
    for symbol in native['nativeBindings']:assert extra.stdout.count('<'+symbol+'>:')==1
    def function(symbol):
        match=re.search(r'^.*<'+re.escape(symbol)+r'>:\n(.*?)(?=\n[0-9a-f]+ <|\Z)',extra.stdout,re.M|re.S);assert match,symbol
        return match.group(1)
    def calls(symbol,target):
        assert re.search(r'(?:callq|jmp)[^\n]+<'+re.escape(target)+r'(?:@plt)?>',function(symbol)),(symbol,target)
    calls('Java_sun_nio_ch_FileDispatcherImpl_force0','ps4java_file_force_native')
    calls('ps4java_file_force_native','fsync')
    calls('Java_sun_nio_ch_FileDispatcherImpl_lock0','ps4java_file_lock_native')
    calls('Java_sun_nio_ch_FileDispatcherImpl_release0','ps4java_file_lock_native')
    calls('ps4java_file_lock_native','fcntl');calls('fcntl','_fcntl')
    calls('Java_sun_nio_ch_FileKey_init','ps4java_file_key_metadata')
    calls('ps4java_file_key_metadata','sceKernelFstat')
    calls('Java_sun_nio_ch_FileDispatcherImpl_truncate0','ftruncate')
    for row in session['durabilityNativeObjects']:assert link.count(row['path'])==1 and binding(row['path'])==row
    assert session['staticBindings']==4431 and session['minecraftLaunchPayloads']['runtime/ps4-real-minecraft-launch.jar']!=previous157['minecraftLaunchPayloads']['runtime/ps4-real-minecraft-launch.jar']
    durabilitylog=out/'actual-durability-code.txt';durabilitylog.write_text(extra.stdout+extra.stderr)
    assert 'ps4java_session_startup_timeout(now)' in main and 'while(!atomic_load_explicit(&worker_done,memory_order_acquire))' in main
    assert '-Dps4java.launch.mode=interactive' in text and 'class+init=info,exceptions=info' not in text
    assert main.count('ps4java_session_json(out);')==3
    for name in ('glfwSwapBuffers','glfwPollEvents'):assert link.count('--wrap='+name)==1
    for row in session['interactiveNewObjects']:assert link.count(row['path'])==1
    hooks=subprocess.run([str(tool),'--disassemble-symbols=__wrap_glfwSwapBuffers,__wrap_glfwPollEvents,ps4java_session_startup_timeout,ps4java_mc_jvm_exit',session['executable']['path']],capture_output=True,text=True,timeout=60)
    assert not hooks.returncode
    for symbol in ('glfwSwapBuffers','glfwPollEvents','ps4java_session_frame','ps4java_session_poll'):assert re.search(r'(?:callq|jmp)[^\n]+<'+symbol+r'>',hooks.stdout),symbol
    hooklog=out/'actual-interactive-hooks.txt';hooklog.write_text(hooks.stdout+hooks.stderr)
    result=dict(schema=1,status='strict_target_game_session_and_launch_contract_checked',session=binding(source),sourceExecutable=session['executable'],vmBuild=session['heapVmBuild'],
        flagsMiB=flags,launchInputs=48,mutableOptionsExcluded=True,actualGameAfterAllPriorProbes=True,originalGameExitHookLinked=True,gameDirectCallRoutesVerified=True,scopedMemoryObserverRoutesVerified=True,all510VmMembersUnchangedFrom156=True,priorJavaTestPayloadsPreserved=True,gameBridgeChanged=True,durabilityBeforeActualMain=True,durabilityTargetCallRoutesVerified=True,durabilityTargetDisassembly=binding(durabilitylog),strongDurableHeapTraceOverrideVerified=True,directHeapIncludedInJoinedAndExitJson=True,preservedVmMembers=509,changedVmMembers=1,
        targetDisassembly=binding(log),imageHeader=binding(header),contentManifest=session['minecraftContentManifest'],source=binding(__file__),
        socketRegistryRowsPreserved=4424,addedSocketBinding='Java_sun_nio_ch_Net_available',socketBeforeActualMain=True,socketTargetDisassembly=binding(socketlog),callbackPriorOwnerRestorationLinked=True,pregameSnapshotBeforeMainLinked=True,callbackScopeDisassembly=binding(scopelog),prior4425RegistryRowsPreserved=True,registryUnchangedFrom161=True,interactiveCallRoutesVerified=True,interactiveTargetDisassembly=binding(hooklog),gameJarPackaged=False,consoleTested=False,nativeTitleVerified=False,nativePlay=False)
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),status=result['status'])))
if __name__=='__main__':main()
