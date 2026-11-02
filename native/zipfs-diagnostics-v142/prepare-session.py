"""Create an isolated ZIP-provider session builder from the preserved1.41 recipe."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
p=ROOT/'native/zipfs-diagnostics-v142/build-session.py'
assert not p.exists()
t=(ROOT/'native/audio-format-diagnostics-v141/build-session-v2.py').read_text()
def edit(a,b,n=1):
 global t
 assert t.count(a)==n,(a,t.count(a));t=t.replace(a,b)
# Preserve original predecessor identities before changing the new component.
t=t.replace('1.40','PREDECESSOR').replace('1.41','1.42').replace('v140','PREV_TAG').replace('v141','v142').replace('PREDECESSOR','1.41').replace('PREV_TAG','v141')
t=t.replace('audio-format','zipfs').replace('audio_format','zipfs').replace('audioFormat','zipfs').replace('AudioFormat','ZIP filesystem')
edit("java-zipfs-subset-v2.json","java-zipfs-source-v1.json",0) if False else None
edit("assert image['previousRuntimeImage']==old['runtimeImage'] and not image['loaderMapChanged'] and image['newNativeBindings']==0", "assert image['previousRuntimeImage']==old['runtimeImage'] and image['platformModules']==['jdk.zipfs'] and image['newNativeBindings']==0")
edit("source=ROOT/'native/zipfs-subset-v1/session.cpp'", "source=ROOT/'native/zipfs-source-v1/session.cpp'")
edit("'native/zipfs-subset-v1/session.cpp'", "'native/zipfs-source-v1/session.cpp'",0) if False else None
edit("':/app0/runtime/ps4-options-runtime-probe.jar\"',':/app0/runtime/ps4-options-runtime-probe.jar:/app0/runtime/ps4-zipfs-runtime-probe.jar\"'", "':/app0/runtime/ps4-audio-format-runtime-probe.jar\"',':/app0/runtime/ps4-audio-format-runtime-probe.jar:/app0/runtime/ps4-zipfs-runtime-probe.jar\"'")
edit("text=replace(text,anchor,'    if(!r->code)r->code=ps4java_gpu_java_zipfs(env,stage);\\n'+anchor)", "text=replace(text,anchor,'    if(!r->code)r->code=ps4java_gpu_java_zipfs(env,stage);\\n'+anchor)\n            text=replace(text,'--add-modules=jdk.unsupported,java.management,java.logging,java.xml,java.desktop','--add-modules=jdk.unsupported,java.management,java.logging,java.xml,java.desktop,jdk.zipfs')")
edit("Adds2 unchanged source ZIP filesystem types, exact VM image-size gate and32-check JNI fixture after options before VM destruction.", "Adds unchanged source jdk.zipfs in the platform loader, exact VM image-size gate and32-check JNI fixture after audio format before VM destruction.")
t=t.replace('Preserve the accepted1.41 workload; add source ZIP filesystem image and32 checks.','Preserve the accepted1.41 workload; add source ZIP filesystem image and32 checks.')
p.write_text(t)
print(p)
