"""Isolate1.42 packaging/receivers and preserve every completed recipe."""
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[2]
FIELDS="'zipfsImageBuild','zipfsVmBuild','zipfsSessionReference','zipfsSessionSource','zipfsSessionObject','zipfsPayloads','zipfsExpectedChecks','zipfsPreviousSession','zipfsPatch'"
def edit(path,a,b,n=1):
 t=path.read_text();assert t.count(a)==n,(path,a,t.count(a));path.write_text(t.replace(a,b))
def main():
 for name in ('window-delivery','audio','elf-fast','stb-runtime'):
  before=ROOT/('native/gpu/'+name+'-v141');after=ROOT/('native/gpu/'+name+'-v142');assert not after.exists();after.mkdir()
  for source in before.iterdir():
   if not source.is_file() or source.suffix not in ('.py','.md'):continue
   # Historical/recovery helpers are not selected in this candidate.
   if source.name.startswith(('stage-','stb_gates_','recover-')) and source.name not in ('stage-audio-format-v8.py','stb_gates_audio_format_v7.py'):continue
   (after/source.name).write_text(source.read_text().replace('1.41','1.42').replace('v141','v142'))
 folder=ROOT/'native/gpu/window-delivery-v142'
 (folder/'stage-audio-format-v8.py').rename(folder/'stage-zipfs-v1.py')
 (folder/'stb_gates_audio_format_v7.py').rename(folder/'stb_gates_zipfs_v1.py')
 for p in (folder/'package.py',folder/'record.py'):edit(p,"'audioFormatPreviousSession','audioFormatPatch'","'audioFormatPreviousSession','audioFormatPatch',"+FIELDS)
 edit(folder/'package.py',"('native/audio-format-subset-v1'","('native/zipfs-source-v1','native/zipfs-image-v1','native/zipfs-diagnostics-v142','native/audio-format-subset-v1'")
 edit(folder/'package.py',"        files.update(self.session['audioFormatPayloads'])","        files.update(self.session['audioFormatPayloads'])\n        require(set(self.session['zipfsPayloads'])=={'runtime/ps4-zipfs-runtime-probe.jar'} and not set(files)&set(self.session['zipfsPayloads']),'ZIPFS payload overlap/count')\n        files.update(self.session['zipfsPayloads'])")
 edit(ROOT/'native/gpu/audio-v142/build.py','native/audio-format-diagnostics-v142/build-session-v2.py','native/zipfs-diagnostics-v142/build-session.py')
 stage=folder/'stage-zipfs-v1.py'
 edit(stage,"    runtime_targets.update(report['audioFormatPayloads'])","    runtime_targets.update(report['audioFormatPayloads'])\n    require(set(report['zipfsPayloads'])=={'runtime/ps4-zipfs-runtime-probe.jar'} and not runtime_targets&set(report['zipfsPayloads']),'ZIPFS payload set/overlap')\n    runtime_targets.update(report['zipfsPayloads'])")
 edit(stage,'len(runtime_targets)==56','len(runtime_targets)==57');edit(stage,'Exact fifty-six Java runtime payloads required','Exact fifty-seven Java runtime payloads required')
 edit(stage,'stb_gates_audio_format_v7.py','stb_gates_zipfs_v1.py')
 edit(stage,'with FTP(timeout=20)','with FTP(timeout=60)')
 gate=folder/'stb_gates_zipfs_v1.py'
 for a,b in [('java-audio-format-image-v2.json','java-zipfs-image-v2.json'),('hotspot-audio-format-vm-v1.json','hotspot-zipfs-vm-v1.json'),('strict_linked_audio_format_image_gate_with_preserved_vm','strict_linked_zipfs_image_gate_with_preserved_vm'),('native/audio-format-diagnostics-v142/delivery-gate-v2.py','native/zipfs-diagnostics-v142/delivery-gate.py')]:edit(gate,a,b,gate.read_text().count(a))
 edit(gate,"'ps4java_gpu_java_audio_format','DestroyJavaVM'","'ps4java_gpu_java_audio_format','ps4java_gpu_java_zipfs','DestroyJavaVM'")
 edit(gate,'--add-modules=jdk.unsupported,java.management,java.logging,java.xml,java.desktop','--add-modules=jdk.unsupported,java.management,java.logging,java.xml,java.desktop,jdk.zipfs')
 linked=ROOT/'native/gpu/stb-runtime-v142/test-session-link-v3.py'
 edit(linked,"'ps4java_gpu_java_audio_format']","'ps4java_gpu_java_audio_format','ps4java_gpu_java_zipfs']")
 record=folder/'record.py'
 edit(record,"    audio_format = value.pop('javaAudioFormat', None)","    zipfs = value.pop('javaZipfs', None)\n    audio_format = value.pop('javaAudioFormat', None)")
 edit(record,"    result['javaAudioFormat'] = management_summary(audio_format)","    result['javaAudioFormat'] = management_summary(audio_format)\n    result['javaZipfs'] = management_summary(zipfs)")
 edit(record,'    validate_audio_format_success(row,operations)','    validate_audio_format_success(row,operations)\n    validate_zipfs_success(row,operations)')
 edit(record,"    old.pop('javaOptions',None)","    old.pop('javaZipfs',None)\n    old.pop('javaAudioFormat',None)\n    old.pop('javaOptions',None)")
 function='''def validate_zipfs_success(row,operations):
    value=management_summary(row['javaZipfs'])
    require(value['code']==0 and value['result']==32 and all(value[k] is True for k in ('invoked','returned','localFramePushed','localFramePopped')) and value['exceptionType']=='','ZIPFS did not complete')
    names=['Java AUDIO FORMAT local frame end','Java ZIPFS local frame begin','Java ZIPFS invoke','Java ZIPFS returned','Java ZIPFS local frame end','Zero DestroyJavaVM begin']
    positions=[]
    for name in names:
        found=[i for i,event in enumerate(operations) if event.get('javaStage')==name]
        require(len(found)==1,'Missing/duplicate ZIPFS stage: '+name);positions.append(found[0])
    require(positions==sorted(positions),'ZIPFS execution order')

'''
 edit(record,"if __name__ == '__main__':",function+"if __name__ == '__main__':")
 schema=folder/'schema-reference.py';t=schema.read_text();start=t.index('    audio_format_path=');end=t.index('    inputs=',start)
 block=t[start:end].replace('audio_format','zipfs').replace('javaAudioFormat','javaZipfs').replace('validate_audio_format_success','validate_zipfs_success').replace('av','zv').replace('Java OPTIONS local frame end','PREDECESSOR').replace('Java AUDIO FORMAT','Java ZIPFS').replace('PREDECESSOR','Java AUDIO FORMAT local frame end')
 t=t[:end]+block+t[end:];t=t.replace('options_path,audio_format_path]]','options_path,audio_format_path,zipfs_path]]').replace('-option_negative-audio_format_negative','-option_negative-audio_format_negative-zipfs_negative').replace('audioFormatNegativeChecks=audio_format_negative)','audioFormatNegativeChecks=audio_format_negative,zipfsNegativeChecks=zipfs_negative)');schema.write_text(t)
 for p in (folder/'freeze_inputs.py',folder/'test-freeze.py'):
  t=p.read_text().replace('1.40','1.41').replace('v140','v141');p.write_text(t)
 link=ROOT/'native/zipfs-link-checks-v142';assert not link.exists();link.mkdir()
 (link/'test-verifier-link.py').write_text((ROOT/'native/audio-format-link-checks-v141/test-verifier-link-v2.py').read_text().replace('1.41','1.42').replace('v141','v142').replace('hotspot-audio-format-vm-v1.json','hotspot-zipfs-vm-v1.json'))
 (folder/'README.md').write_text('''# GPU1.42 ZIP provider candidate

Selected session: native/zipfs-diagnostics-v142/build-session.py.
Selected tools: package.py, stage-zipfs-v1.py, stb_gates_zipfs_v1.py,
record.py, schema-reference.py, freeze_inputs.py. Exact delta validation:
native/zipfs-diagnostics-v142/delivery-gate.py.

Keeps all1.41 workloads, adds source jdk.zipfs in its platform loader and
32 Java archive/provider lifecycle checks. Seven-module image, unchanged
native registry and exact VM image-size update.57 runtime payload files.
No physical input exercise, remote control, Minecraft/game/JIT claim.
''')
 print('Created isolated1.42 tools; exact delta gate still required.')
if __name__=='__main__':main()
