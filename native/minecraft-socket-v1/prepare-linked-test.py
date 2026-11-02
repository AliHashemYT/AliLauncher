"""Retain all157 final instruction checks and add exact socket/registry checks."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def main():
 p=HERE/'test-linked.py';assert not p.exists()
 t=(ROOT/'native/minecraft-memory-reuse-v1/test-linked-session-v2.py').read_text().replace('1.57','1.58').replace('v157','v158')
 anchor="    result=dict(schema=1,status='strict_target_game_session_and_launch_contract_checked'"
 if anchor not in t:anchor="    result=dict(schema=1,status='strict_target_game_session_and_launch_contract_checked'"
 # The old output status is preserved; insert before its actual report expression.
 marker='    result=dict(schema=1,status=';assert t.count(marker)==1
 additional='''    previous157=json.loads((ROOT/'artifacts/gpu-java-window-build-1.57.json').read_text())
    assert session['activeJvmArchive']==previous157['activeJvmArchive'] and session['runtimeImage']==previous157['runtimeImage']
    actual=json.loads(Path(session['actualAudioRuntimeBuild']['path']).read_text());prior=json.loads(Path(previous157['actualAudioRuntimeBuild']['path']).read_text())
    def rows(p):
        text=Path(p).read_text();start=text.index('static const Ps4jvmBuiltinSymbol table[] = {');end=text.index('\\n};',start)
        return {name:row for row,name in re.findall(r'^\\s*(\\{\"([^\\\"]+)\",[^\\n]+\\},)\\s*$',text[start:end],re.M)}
    oldrows=rows(prior['tableSource']['path']);newrows=rows(actual['tableSource']['path'])
    assert len(oldrows)==4424 and len(newrows)==4425 and set(newrows)-set(oldrows)=={'Java_sun_nio_ch_Net_available'}
    assert all(newrows[n]==v for n,v in oldrows.items())
    assert text.index('ps4java_gpu_java_tls(env,stage)')<text.index('ps4java_gpu_java_socket(env,stage)')<text.index('ps4java_mc_java(env,stage,')
    assert text.count('/app0/runtime/ps4-socket-stream-probe.jar')==2
    assert main.count('ps4java_gpu_java_socket_json(out);')==2
    for row in (session['socketNativeObject'],session['socketSessionObject'],session['socketTableObject']):assert link.count(row['path'])==1 and binding(row['path'])==row
    extra=subprocess.run([str(tool),'--disassemble-symbols=Java_sun_nio_ch_Net_available,NET_SocketAvailable,ps4jvm_io_pending',session['executable']['path']],capture_output=True,text=True,timeout=60)
    assert extra.returncode==0 and re.search(r'(?:callq|jmp)[^\\n]+<ps4jvm_io_pending>',extra.stdout) and re.search(r'(?:callq|jmp)[^\\n]+<handleSocketError>',extra.stdout)
    socketlog=out/'actual-socket-code.txt';socketlog.write_text(extra.stdout+extra.stderr)
'''
 t=t.replace(marker,additional+marker)
 t=t.replace("gameJarPackaged=False,consoleTested=False", "socketRegistryRowsPreserved=4424,addedSocketBinding='Java_sun_nio_ch_Net_available',socketBeforeActualMain=True,socketTargetDisassembly=binding(socketlog),gameJarPackaged=False,consoleTested=False")
 p.write_text(t)
if __name__=='__main__':main()
