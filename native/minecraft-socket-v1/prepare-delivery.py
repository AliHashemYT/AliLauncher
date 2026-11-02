"""Derive158 packaging/checks without mutating any completed157 file."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def edit(t,a,b):assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
def main():
 old=ROOT/'native/gpu/window-delivery-v157';new=ROOT/'native/gpu/window-delivery-v158';new.mkdir()
 fast=ROOT/'native/gpu/elf-fast-v158';fast.mkdir();(fast/'elf_fast.py').write_text((ROOT/'native/gpu/elf-fast-v157/elf_fast.py').read_text().replace('1.57','1.58'))
 def adapt(name):return (old/name).read_text().replace('1.57','1.58').replace('v157','v158')
 fields="('socketNativeBuild','socketNativeReference','socketJavaReference','socketSessionSource','socketSessionObject','socketNativeObject','socketPayloads','socketExpectedChecks','socketExpectedMask','socketPreviousSession','socketPreviousBlocked','socketSourcePatches','socketTableSource','socketTableObject','previousRegistry')"
 t=adapt('package.py').replace('4424','4425').replace("actual['baselineBindingsPreserved']==4423","actual['baselineBindingsPreserved']==4424")
 t=edit(t,"require, binding = base.require, base.binding","MINECRAFT_FIELDS += "+fields+"\nrequire, binding = base.require, base.binding")
 a="        require(not set(files)&set(self.session['minecraftLaunchPayloads']),'Minecraft launch payload overlap')"
 t=edit(t,a,"        require(set(self.session['socketPayloads'])=={'runtime/ps4-socket-stream-probe.jar'} and not set(files)&set(self.session['socketPayloads']),'Socket stream payload set/overlap')\n        files.update(self.session['socketPayloads'])\n"+a)
 (new/'package.py').write_text(t)
 t=adapt('record.py')
 t=edit(t,"def previous_groups_verified(value):",'''def socket_verified(value):
    try:
        row=previous.management_summary(value)
        return row['code']==0 and row['result']==35 and row['exceptionType']=='' and all(row[k] for k in ('invoked','returned','localFramePushed','localFramePopped'))
    except (KeyError,ValueError,TypeError,AttributeError):return False

def previous_groups_verified(value):''')
 t=edit(t,"size=ftp.size(name);assert type(size) is int and 0<=size<=CAP","size=ftp.size(name);limit=64*1024*1024 if class_pattern.fullmatch(name) else CAP;assert type(size) is int and 0<=size<=limit,(name,size,limit)")
 t=edit(t,"native_title=direct_verified(value.get('gameDirectHeap'))", "native_title=socket_verified(value.get('javaSocket')) and direct_verified(value.get('gameDirectHeap'))")
 (new/'record.py').write_text(t)
 t=adapt('test-reader.py');mark="    result=dict(schema=1,status="
 extra='''    # Actual host JNI wrapper results verify typed socket outcomes, not hardware.
    socketpath=ROOT/'artifacts/minecraft-socket-session-reference-v1.json';socket=json.loads(socketpath.read_text())
    for case in socket['cases']:
        assert m.socket_verified(case['result']['javaSocket'])==(case['name']=='success');checks+=1
    good=socket['cases'][0]['result']['javaSocket']
    for field in list(good):
        bad=dict(good);bad.pop(field);assert not m.socket_verified(bad);checks+=1
    for field in ('code','result','invoked','returned','localFramePushed','localFramePopped'):
        bad=dict(good);bad[field]=False;assert not m.socket_verified(bad);checks+=1
'''
 t=edit(t,mark,extra+mark);(new/'test-reader.py').write_text(t);(new/'test-filenames.py').write_text(adapt('test-filenames.py'))
 t=(old/'freeze_156.py').read_text().replace('Reuse hash-verified immutable1.56 copies; freeze every new1.57 input.','Reuse hash-verified immutable1.57 copies; freeze every new1.58 input.').replace('gpu-window-delivery-1.56.json','gpu-window-delivery-1.57.json').replace("prior['appVersion']=='1.56'","prior['appVersion']=='1.57'")
 (new/'freeze_157.py').write_text(t)
 t=adapt('stage.py').replace('4424','4425')
 a="    require(len(runtime_targets)==63 and set(report['runtimePayloads'])==runtime_targets"
 t=edit(t,a,"    require(set(report['socketPayloads'])=={'runtime/ps4-socket-stream-probe.jar'} and not runtime_targets&set(report['socketPayloads']),'Socket stream payload set/overlap')\n    runtime_targets.update(report['socketPayloads'])\n    require(len(runtime_targets)==64 and set(report['runtimePayloads'])==runtime_targets")
 t=t.replace('Exact sixty-three Java runtime payloads required','Exact sixty-four Java runtime payloads required')
 t=edit(t,"previous=evidence('gpu-java-window-build-1.56.json')","previous=evidence('gpu-java-window-build-1.57.json')")
 t=edit(t,"oldpackage=evidence('gpu-java-package-1.56.json')","oldpackage=evidence('gpu-java-package-1.57.json')")
 t=edit(t,"require(set(newruntime)==set(oldruntime),'Unexpected runtime payload addition/removal')","require(set(newruntime)-set(oldruntime)=={'runtime/ps4-socket-stream-probe.jar'} and set(oldruntime)<=set(newruntime),'Unexpected runtime payload addition/removal')")
 start=t.index("    oldlink=next(row['command'] for row in previous['commands'] if '-pie' in row['command'])")
 end=t.index("    require(session['workerDeadlineSeconds']==900",start)
 graph='''    native=evidence('minecraft-socket-native-v1.json');nr=evidence('minecraft-socket-native-reference-v3.json');java=evidence('minecraft-socket-java-reference-v2.json');jni=evidence('minecraft-socket-session-reference-v1.json');blocked=evidence('minecraft-console-1.57-blocked.json')
    require(nr['checks']==73 and nr['build']==session['socketNativeBuild'] and java['expectedChecks']==35 and java['expectedMask']==31 and jni['caseCount']==8 and jni['source']==session['socketSessionSource'],'Socket source/reference contract differs')
    require(blocked['actualMainInvoked'] and blocked['directHeapAuditPassed'] and not blocked['consoleTitleVerified'],'Actual157 blocker proof missing')
    require(report['socketPayloads']=={'runtime/ps4-socket-stream-probe.jar':java['probeJar']} and session['socketNativeObject']==native['object'],'Socket payload/native source mismatch')
    require(linked['socketRegistryRowsPreserved']==4424 and linked['addedSocketBinding']=='Java_sun_nio_ch_Net_available' and linked['socketBeforeActualMain'],'Exact socket registry/call routes missing')
    oldlink=next(row['command'] for row in previous['commands'] if '-pie' in row['command']);newlink=next(row['command'] for row in session['commands'] if '-pie' in row['command'])
    replaced={previous['executable']['path']:session['executable']['path']}
    for filename in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
        def obj(data):
            c=next(row['command'] for row in data['commands'] if '-c' in row['command'] and Path(row['command'][row['command'].index('-c')+1]).name==filename)
            return c[c.index('-o')+1]
        replaced[obj(previous)]=obj(session)
    oldactual=read(previous['actualAudioRuntimeBuild']['path']);newactual=read(session['actualAudioRuntimeBuild']['path'])
    replaced[oldactual['tableObject']['path']]=newactual['tableObject']['path']
    expected=[replaced.get(part,part) for part in oldlink]
    addition=[session['socketNativeObject']['path'],session['socketSessionObject']['path']]
    expected[expected.index(session['activeJvmArchive']['path']):expected.index(session['activeJvmArchive']['path'])]=addition
    require(expected==newlink,'Unrecorded linked-object/archive/wrapper change')
    require(previous['activeJvmArchive']==session['activeJvmArchive'] and previous['gameDirectBackendObjects']==session['gameDirectBackendObjects'] and previous['memoryObserverObject']==session['memoryObserverObject'],'157 VM/memory repair changed')
    require(previous['staticBindings']==4424 and session['staticBindings']==4425,'Wrong registry delta')
    for name in ('driverArchive','eglArchives','glfwArchive','audioOutArchive','compatArchive','nativeStbArchive','nativeEntrypointRetention','javaThreadStackBytes'):
        require(previous[name]==session[name],'Preserved native component changed: '+name)
    for data in (native,nr,java,jni,blocked):
        for row in data.get('inputs',[]):bind(row)
        for key in ('source','test','fixture','productionIoAdapter','preservedIoAdapter','preservedIoHeader','receipt'):
            if isinstance(data.get(key),dict) and 'path' in data[key]:bind(data[key])
'''
 t=t[:start]+graph+t[end:]
 start=t.index("    oldfreezer=ROOT/'native/gpu/window-delivery-v156/freeze_154.py'");end=t.index("    reuse=evidence('gpu-freeze-reference-1.54-ancestor153.json')",start)
 freezer='''    oldfreezer=ROOT/'native/gpu/window-delivery-v157/freeze_156.py';newfreezer=HERE/'freeze_157.py'
    expected=oldfreezer.read_text().replace('Reuse hash-verified immutable1.56 copies; freeze every new1.57 input.','Reuse hash-verified immutable1.57 copies; freeze every new1.58 input.').replace('gpu-window-delivery-1.56.json','gpu-window-delivery-1.57.json').replace("prior['appVersion']=='1.56'","prior['appVersion']=='1.57'")
    require(newfreezer.read_text()==expected,'Preservation implementation changed beyond selected ancestor')
'''
 t=t[:start]+freezer+t[end:];t=t.replace("HERE/'freeze_156.py'","HERE/'freeze_157.py'")
 t=t.replace('Validating156','Validating158').replace('Freezing156','Freezing158').replace('game156_immutable_copies','game158_immutable_copies').replace("ROOT/'docs/native-minecraft-reuse-1.58-build.md'","ROOT/'docs/native-minecraft-socket-1.58-build.md'")
 t=t.replace('previousRuntimePayloadsPreserved=63,','previousRuntimePayloadsPreserved=63,addedSocketPayloads=1,socketNativeChecks=73,socketJavaChecks=35,socketJniCases=8,')
 (new/'stage.py').write_text(t)
 print(str(new))
if __name__=='__main__':main()
