"""Isolate1.41 tools; preserve every completed1.40 recipe and receipt."""
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[2]
FIELDS="'audioFormatImageBuild','audioFormatVmBuild','audioFormatSessionReference','audioFormatSessionSource','audioFormatSessionObject','audioFormatPayloads','audioFormatExpectedChecks','audioFormatPreviousSession','audioFormatPatch'"

def edit(path,a,b,count=1):
    text=path.read_text();assert text.count(a)==count,(str(path),a,text.count(a));path.write_text(text.replace(a,b))

def main():
    for name in ('window-delivery','audio','elf-fast','stb-runtime'):
        before=ROOT/('native/gpu/'+name+'-v140');after=ROOT/('native/gpu/'+name+'-v141');assert not after.exists();after.mkdir()
        for source in before.iterdir():
            if source.is_file():
                if source.suffix in ('.py','.md'):(after/source.name).write_text(source.read_text().replace('1.40','1.41').replace('v140','v141'))
                else:shutil.copyfile(source,after/source.name)
    folder=ROOT/'native/gpu/window-delivery-v141'
    (folder/'stage-options-v6.py').rename(folder/'stage-audio-format-v7.py')
    (folder/'stb_gates_options_v5.py').rename(folder/'stb_gates_audio_format_v6.py')
    for path in (folder/'package.py',folder/'record.py'):edit(path,"'optionsPreviousSession','optionsPatch'","'optionsPreviousSession','optionsPatch',"+FIELDS)
    edit(folder/'package.py',"('native/nio-socket-options-v1'","('native/audio-format-subset-v1','native/audio-format-image-v1','native/audio-format-diagnostics-v141','native/nio-socket-options-v1'")
    edit(ROOT/'native/gpu/audio-v141/build.py','native/options-diagnostics-v141/build-session.py','native/audio-format-diagnostics-v141/build-session-v2.py')
    edit(folder/'package.py',"        files.update(self.session['optionsPayloads'])","        files.update(self.session['optionsPayloads'])\n        require(set(self.session['audioFormatPayloads'])=={'runtime/ps4-audio-format-runtime-probe.jar'} and not set(files)&set(self.session['audioFormatPayloads']),'Audio-format payload overlap/count')\n        files.update(self.session['audioFormatPayloads'])")
    edit(folder/'package.py','Target options remain unverified until a separate hardware receipt passes.','The preserved socket-option fixture passed separately in1.40. This candidate adds2 source-built AudioFormat types and32 metadata checks. Target AudioFormat remains unverified until a separate hardware receipt passes.')
    stage=folder/'stage-audio-format-v7.py'
    edit(stage,"    runtime_targets.update(report['optionsPayloads'])","    runtime_targets.update(report['optionsPayloads'])\n    require(set(report['audioFormatPayloads'])=={'runtime/ps4-audio-format-runtime-probe.jar'} and not runtime_targets&set(report['audioFormatPayloads']),'Audio-format payload set/overlap')\n    runtime_targets.update(report['audioFormatPayloads'])")
    edit(stage,'len(runtime_targets)==55','len(runtime_targets)==56')
    edit(stage,'Exact fifty-five Java runtime payloads required','Exact fifty-six Java runtime payloads required')
    edit(stage,'stb_gates_options_v5.py','stb_gates_audio_format_v6.py')
    gate=folder/'stb_gates_audio_format_v6.py'
    edit(gate,"session['runtimeImageBuild']==binding(ROOT/'artifacts/java-xml-image-v1.json') and session['runtimeImage']==read('java-xml-image-v1.json')['runtimeImage']","session['runtimeImageBuild']==binding(ROOT/'artifacts/java-audio-format-image-v2.json') and session['runtimeImage']==read('java-audio-format-image-v2.json')['runtimeImage']")
    edit(gate,"feature=read('hotspot-xml-vm-v1.json')","feature=read('hotspot-audio-format-vm-v1.json')")
    edit(gate,"feature['status']=='strict_linked_consistent_management_vm_with_actual_legacy_verifier'","feature['status']=='strict_linked_audio_format_image_gate_with_preserved_vm'")
    edit(gate,"feature['imageBuild']==binding(ROOT/'artifacts/java-xml-image-v1.json')","feature['imageBuild']==binding(ROOT/'artifacts/java-audio-format-image-v2.json')")
    edit(gate,"session['managementFeatureBuild']==binding(ROOT/'artifacts/hotspot-xml-vm-v1.json')","session['managementFeatureBuild']==binding(ROOT/'artifacts/hotspot-audio-format-vm-v1.json')")
    edit(gate,"'ps4java_gpu_java_options','DestroyJavaVM'","'ps4java_gpu_java_options','ps4java_gpu_java_audio_format','DestroyJavaVM'")
    edit(gate,'native/options-diagnostics-v141/delivery-gate.py','native/audio-format-diagnostics-v141/delivery-gate.py')
    linked=ROOT/'native/gpu/stb-runtime-v141/test-session-link-v3.py'
    edit(linked,"'ps4java_gpu_java_options']","'ps4java_gpu_java_options', 'ps4java_gpu_java_audio_format']")
    record=folder/'record.py'
    edit(record,"    options = value.pop('javaOptions', None)","    audio_format = value.pop('javaAudioFormat', None)\n    options = value.pop('javaOptions', None)")
    edit(record,"    result['javaOptions'] = management_summary(options)","    result['javaOptions'] = management_summary(options)\n    result['javaAudioFormat'] = management_summary(audio_format)")
    edit(record,"    validate_options_success(value,operations)","    validate_options_success(value,operations)\n    validate_audio_format_success(value,operations)")
    marker="if __name__ == '__main__':"
    function='''def validate_audio_format_success(row,operations):
    value=management_summary(row['javaAudioFormat'])
    require(value['code']==0 and value['result']==32 and all(value[k] is True for k in ('invoked','returned','localFramePushed','localFramePopped')) and value['exceptionType']=='','Audio format did not complete')
    names=['Java OPTIONS local frame end','Java AUDIO FORMAT local frame begin','Java AUDIO FORMAT invoke','Java AUDIO FORMAT returned','Java AUDIO FORMAT local frame end','Zero DestroyJavaVM begin']
    positions=[]
    for name in names:
        found=[i for i,event in enumerate(operations) if event.get('javaStage')==name]
        require(len(found)==1,'Missing/duplicate audio-format stage: '+name);positions.append(found[0])
    require(positions==sorted(positions),'Audio-format execution order')

'''
    edit(record,marker,function+marker)
    schema=folder/'schema-reference.py';text=schema.read_text()
    start=text.index('    option_start=checks');end=text.index('    inputs=',start)
    block=text[start:end].replace('option_start','audio_format_start').replace('option_negative','audio_format_negative').replace('option_events','audio_format_events').replace('validate_options_success','validate_audio_format_success').replace('javaOptions','javaAudioFormat').replace('ov','av').replace('Java TCP local frame end','Java OPTIONS local frame end').replace('Java OPTIONS local frame begin','Java AUDIO FORMAT local frame begin').replace('Java OPTIONS invoke','Java AUDIO FORMAT invoke').replace('Java OPTIONS returned','Java AUDIO FORMAT returned').replace('Java OPTIONS local frame end\'','Java AUDIO FORMAT local frame end\'').replace('result=41','result=32').replace("'41'","'32'")
    # The replaced predecessor is OPTIONS end, not AUDIO FORMAT end.
    block=block.replace("['Java AUDIO FORMAT local frame end'","['Java OPTIONS local frame end'")
    text=text[:end]+block+text[end:]
    text=text.replace('-tcp_negative-option_negative','-tcp_negative-option_negative-audio_format_negative').replace('optionNegativeChecks=option_negative)','optionNegativeChecks=option_negative,audioFormatNegativeChecks=audio_format_negative)')
    schema.write_text(text)
    link=ROOT/'native/audio-format-link-checks-v141';assert not link.exists();link.mkdir()
    (link/'test-verifier-link.py').write_text((ROOT/'native/options-link-checks-v140/test-verifier-link.py').read_text().replace('1.40','1.41').replace('v140','v141'))
    # The accepted predecessor is1.40, not the older1.39.
    for path in (folder/'freeze_inputs.py',folder/'test-freeze.py'):
        text=path.read_text().replace('1.39','1.40').replace('v139','v140');path.write_text(text)
    print('Created isolated1.41 tools; exact image/source delta gate is still required.')

if __name__=='__main__':main()
