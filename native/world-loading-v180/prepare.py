"""Additive candidate: never modify delivered 1.77/1.79 artifacts."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'native/minecraft-c1-v179'
DST=ROOT/'native/minecraft-c1-v180'
assert not DST.exists()
DST.mkdir()
names=['common.py','runtime_v2.c','runtime.h','session.cpp','session_reference.cpp','output_status.c','frame_hooks.c','alloc_status.c','fps.c','fps.h','render_sample.c','render_reference.c','reentrant_allocator_reference.c','evidence.py','test_evidence.py','build.py','verify.py','package.py','package-with-runtime.py','stage.py','collect_v3.py','collect-all-v3.py','collect-klog.py','finalize.py','C1Dispatch.java','C1GameTelemetry.java','CpuScaling.java','WorldDiagnosticPolicy.java','WorldPerformanceObserver.java','RealMinecraftStart.java']
for name in names:
    text=(SRC/name).read_text(encoding='utf-8').replace('1.79','1.80').replace('v179','v180')
    # These are retained, immutable component evidence, not newly rebuilt classes.
    text=text.replace('process-compat-1.80','process-compat-1.79').replace('bootstrap-directory-reference-1.80','bootstrap-directory-reference-1.79')
    if name=='runtime_v2.c':text=text.replace('initial_heap=768','initial_heap=1024')
    if name=='RealMinecraftStart.java':
        text=text.replace('!stopRequested&&terminationSignal()==15','!stopRequested&&nativeEvents&&terminationSignal()==15')
        text=text.replace('new URLClassLoader(urls, RealMinecraftStart.class.getClassLoader())','ChunkProfileLoader.create(urls, RealMinecraftStart.class.getClassLoader())')
        text=text.replace('Thread observer = new Thread', 'WorldPerformanceObserver.nativeEvents=events;\n            ChunkTimings.configure(events);\n            Thread observer = new Thread')
    if name=='WorldPerformanceObserver.java':
        text=text.replace('private static volatile Thread cachedRender;', 'static volatile boolean nativeEvents;\n    private static volatile Thread cachedRender;')
        text=text.replace('previousPhase=phase;C1GameTelemetry.phase(', 'previousPhase=phase;ChunkTimings.phase(phase,now);if(nativeEvents)C1GameTelemetry.phase(')
        text=text.replace('++samples;Runtime memory=', '++samples;ChunkTimings.dump(out,now);Runtime memory=')
    if name=='build.py':
        text=text.replace('Focused 1.80 from', 'Loading/GC candidate 1.80 from')
        text=text.replace("java.append(dest)","java.append(dest)\n for name in ['ChunkTimings.java','ChunkProfileLoader.java']:\n  dest=out/name;dest.write_text((HERE/name).read_text(encoding='utf-8'),encoding='utf-8');java.append(dest)")
        text=text.replace("'--add-modules','java.management'", "'--add-modules','java.management','--add-exports','java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED','--add-exports','java.base/jdk.internal.org.objectweb.asm.tree=ALL-UNNAMED'")
        text=text.replace("{gc_option,nullptr},", "{gc_option,nullptr},\n        {const_cast<char*>(\"--add-exports=java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED\"),nullptr},\n        {const_cast<char*>(\"--add-exports=java.base/jdk.internal.org.objectweb.asm.tree=ALL-UNNAMED\"),nullptr},\n        {const_cast<char*>(\"-Dps4java.chunk.profile=true\"),nullptr},")
        text=text.replace("for name in ['fps','render_sample']", "for name in ['fps','render_sample']")
        at=" link=list(next(x['command']for x in base['commands']if '-pie'in x['command']))"
        insert="""
 # Add genuine pinned OpenJDK DatagramPacket.init and a guarded read-only CPU clock.
 packet=ROOT/'.deps/openjdk17-bsd/src/java.base/share/native/libnet/DatagramPacket.c'
 packet_source=out/'DatagramPacket.c';packet_source.write_text(packet.read_text(encoding='utf-8'),encoding='utf-8')
 (out/'java_net_DatagramPacket.h').write_text('#include <jni.h>\\n',encoding='utf-8')
 nio=json.loads((ROOT/'artifacts/nio-tcp-build-v1.json').read_text(encoding='utf-8'))
 cc=list(next(r['command']for r in nio['commands']if '-c'in r['command']))
 compile(packet_source,'datagram_packet',cc)
 compile(HERE/'thread_clock.c','chunk_thread_clock',cc)
 registry=checked(base['objects']['registry']);table=registry.with_suffix('.cpp')
 if not table.exists():table=before/'zero-builtin-table.cpp'
 original=table.read_text(encoding='utf-8')
 import re
 names=re.findall(r'\\{\"([^\"]+)\",',original)
 additions=['Java_java_net_DatagramPacket_init','Java_org_ps4java_launch_ChunkTimings_threadCpuNanos']
 assert not set(names)&set(additions)
 # Retain table format and every existing entry, sort again for its binary search.
 original=original.replace('extern \\\"C\\\" {','extern \\\"C\\\" {\\n'+''.join('void '+n+'();\\n'for n in additions),1)
 rows=re.findall(r'^.*\\{\"([^\"]+)\",.*$',original,re.M)
 lines={n:next(line for line in original.splitlines()if '{\"'+n+'\",'in line)for n in rows}
 assert len(lines)==len(rows)
 sample=lines[rows[0]]
 for n in additions:lines[n]=sample.replace(rows[0],n)
 old='\\n'.join(lines[n]for n in rows)
 assert old in original
 original=original.replace(old,'\\n'.join(lines[n]for n in sorted(lines)))
 registry_source=out/'zero-builtin-table.cpp';registry_source.write_text(original,encoding='utf-8')
 compile(registry_source,'registry',template('zero-builtin-table.cpp'))
"""
        assert at in text
        text=text.replace(at,insert+at)
        text=text.replace("link.insert(link.index(base['activeJvmArchive']['path']),objects['render_sample']['path'])", "link.insert(link.index(base['activeJvmArchive']['path']),objects['render_sample']['path'])\n for key in ['datagram_packet','chunk_thread_clock']:link.insert(link.index(base['activeJvmArchive']['path']),objects[key]['path'])")
        text=text.replace('initialHeapMiB=768,defaultInitialHeapMiB=768','initialHeapMiB=1024,defaultInitialHeapMiB=1024')
        text=text.replace("status='bootstrap_patch_directory_regression_repair_preserving_178_improvements_console_pending'", "status='loading_stage_profile_GC_initial_heap_and_missing_datagram_binding_console_pending'")
        text=text.replace('screenshotFixConsoleTested=False','screenshotFixConsoleTested=True,chunkProfileEnabledDuringLoading=True,chunkAlgorithmsChanged=False,datagramPacketBindingAdded=True,consoleBaseline179Verified=True')
    if name=='verify.py':
        text=text.replace("b['initialHeapMiB']==768", "b['initialHeapMiB']==1024").replace('initialHeapMiB=768','initialHeapMiB=1024')
    if name=='stage.py':
        text=text.replace('initialHeapMiB=768','initialHeapMiB=1024')
        text=text.replace('heapDefaultChanged=False','heapDefaultChanged=False,initialHeapDefaultChanged=True')
    (DST/name).write_text(text,encoding='utf-8')
print(DST)
