"""Finish the isolated scaffold after preserving its failed row-name assertion."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
folder=ROOT/'native/gpu/window-delivery-v141'

def edit(path,before,after):
    text=path.read_text();assert text.count(before)==1,(path,before,text.count(before));path.write_text(text.replace(before,after))

record=folder/'record.py'
edit(record,'    validate_options_success(row,operations)','    validate_options_success(row,operations)\n    validate_audio_format_success(row,operations)')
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
edit(record,"if __name__ == '__main__':",function+"if __name__ == '__main__':")
schema=folder/'schema-reference.py';text=schema.read_text()
start=text.index('    option_start=checks');end=text.index('    inputs=',start)
block=text[start:end].replace('option_start','audio_format_start').replace('option_negative','audio_format_negative').replace('option_events','audio_format_events').replace('validate_options_success','validate_audio_format_success').replace('javaOptions','javaAudioFormat').replace('ov','av').replace('Java TCP local frame end','PREDECESSOR').replace('Java OPTIONS','Java AUDIO FORMAT').replace('PREDECESSOR','Java OPTIONS local frame end').replace("'41'","'32'")
block="    audio_format_path=ROOT/'artifacts/audio-format-java-session-reference-v1.json';audio_format=json.loads(audio_format_path.read_text());av=audio_format['cases'][0]['result']['javaAudioFormat']\n    assert audio_format['expectedChecks']==32 and av['code']==0 and av['result']==32\n"+block
text=text[:end]+block+text[end:]
text=text.replace('tcp_path,options_path]]','tcp_path,options_path,audio_format_path]]').replace('-tcp_negative-option_negative','-tcp_negative-option_negative-audio_format_negative').replace('optionNegativeChecks=option_negative)','optionNegativeChecks=option_negative,audioFormatNegativeChecks=audio_format_negative)')
schema.write_text(text)
link=ROOT/'native/audio-format-link-checks-v141';assert not link.exists();link.mkdir()
(link/'test-verifier-link.py').write_text((ROOT/'native/options-link-checks-v140/test-verifier-link.py').read_text().replace('1.40','1.41').replace('v140','v141'))
for path in (folder/'freeze_inputs.py',folder/'test-freeze.py'):
    text=path.read_text().replace('1.39','1.40').replace('v139','v140');path.write_text(text)
(folder/'README.md').write_text('''# GPU1.41 audio-format candidate

Selected session: native/audio-format-diagnostics-v141/build-session-v2.py.
Selected package.py, stage-audio-format-v7.py, stb_gates_audio_format_v6.py,
record.py and schema-reference.py are in this directory. Older copied stages
are historical scaffolds, not selected. Exact source/image gate:
native/audio-format-diagnostics-v141/delivery-gate.py.

This candidate keeps the1.40 fixture, adds the source AudioFormat/Encoding
classes and32 Java metadata assertions, and changes the VM image-size constant.
Explicit runtime inventory56 files. No physical input exercise or console
control. A successful PC build is not a PS4 result; no game/JIT/performance claim.
''')
print('Finished isolated1.41 tools; exact image/source gate still required.')
