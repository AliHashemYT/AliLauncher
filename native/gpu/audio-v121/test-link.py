"""Inspect real mixer-to-observer routing and immutable driver/JNI retention."""
import json,re,subprocess,importlib.util
from pathlib import Path
from build import binding
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
path=ROOT/'artifacts/gpu-java-window-build-1.21.json';r=json.loads(path.read_text());elf=Path(r['executable']['path']);assert binding(elf)==r['executable']
tool=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin/llvm-objdump.exe'
names=['_ZN12_GLOBAL__N_120OrbisAudioOutBackend9mixerProcEv','__wrap_ps4java_pcm_open','__wrap_ps4java_pcm_write','__wrap_ps4java_pcm_close','ps4java_pcm_hardware_source']
text=subprocess.check_output([str(tool),'--disassemble-symbols='+','.join(names),str(elf)],text=True)
def body(n):return text.split('<'+n+'>:',1)[1].split('\n\n',1)[0]
mixer=body(names[0]);assert all('<__wrap_ps4java_pcm_'+n+'>' in mixer for n in ['open','write','close'])
for n in ['open','write','close']:assert '<ps4java_pcm_'+n+'>' in body('__wrap_ps4java_pcm_'+n)
assert re.search(r'movl\s+\$0x1, %eax',body('ps4java_pcm_hardware_source'))
spec=importlib.util.spec_from_file_location('ar_check',ROOT/'native/libnio/build-runtime-candidate.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
old,new=m.ar_members(r['compatArchiveOriginal']['path']),m.ar_members(r['compatArchive']['path']);assert set(old)==set(new) and [k for k in old if old[k]!=new[k]]==['orbis_thread_atexit.o']
manifest=json.loads(Path(r['audioCallManifest']['path']).read_text());assert len(manifest)==19
trace_names=['traced_'+x['name'] for x in manifest]+['traced_alGetProcAddress','ps4java_audio_trace_address','Java_org_lwjgl_openal_OrbisOpenALLibrary_lookup']
traces=subprocess.check_output([str(tool),'--disassemble-symbols='+','.join(trace_names),str(elf)],text=True)
for entry in manifest:
    part=traces.split('<traced_'+entry['name']+'>:',1)[1].split('\n\n',1)[0]
    assert '<'+entry['name']+'>' in part and part.count('<ps4java_gpu_trace>')==2,entry['name']
proc=traces.split('<traced_alGetProcAddress>:',1)[1].split('\n\n',1)[0]
assert '<alGetProcAddress>' in proc and '<ps4java_audio_trace_address>' in proc
lookup=traces.split('<Java_org_lwjgl_openal_OrbisOpenALLibrary_lookup>:',1)[1].split('\n\n',1)[0]
assert '<alcGetProcAddress>' in lookup and '<ps4java_audio_trace_address>' in lookup
text+='\n'+traces
log=Path(r['outputDirectory'])/'audio-routing-disassembly.txt';log.write_text(text)
proof=dict(schema=1,status='passed_actual_audio_mixer_pcm_interception',sourceExecutable=r['executable'],mixerOpenWriteCloseIntercepted=True,realPcmCallsPreserved=True,hardwarePcmSourceSelected=True,typedAudioCallWrappers=19,actualRealAlProcRouting=True,onlyCompatMemberChanged='orbis_thread_atexit.o',otherCompatMembersPreserved=len(old)-1,inputs=[binding(p) for p in [__file__,path,tool,log,ROOT/'native/libnio/build-runtime-candidate.py']],consoleTested=False,audibleToneConfirmed=False,nativePlay=False)
out=ROOT/'artifacts/gpu-audio-link-reference-1.21.json';assert not (ROOT/'artifacts/gpu-window-delivery-1.21.json').exists();out.write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps(dict(status=proof['status'],report=str(out))))
