"""Negative-only155 reader checks using real154/host-game records as inputs."""
from pathlib import Path
import copy,hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/minecraft-console-reader-reference-1.55.json';assert not target.exists()
    spec=importlib.util.spec_from_file_location('game155_negative_reader',HERE/'record.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    baselinepath=ROOT/'artifacts/gpu-window-console-1.54-success.json';baseline=json.loads(baselinepath.read_text())['summary']
    hostpath=ROOT/'artifacts/minecraft-real-native-session-reference-v1.json';host=json.loads(hostpath.read_text())['observed'];checks=0
    assert m.previous_groups_verified(baseline);checks+=1
    assert not m.game_verified(host);checks+=1
    for name in ['javaManagement','javaXml','javaSelector','javaTcp','javaOptions','javaAudioFormat','javaZipfs','javaMinecraftEntry','javaEc','minecraftLibraries','minecraftSupport','nioFilesystem','javaTls','networkPrerequisites','javaWindow','javaStb','javaAudio']:
        for bad in [None,{},dict(baseline[name],code=1)]:
            row=copy.deepcopy(baseline);row[name]=bad
            try:accepted=m.previous_groups_verified(row)
            except (ValueError,KeyError,TypeError,AttributeError):accepted=False
            assert not accepted,(name,bad);checks+=1
    for name in ('javaManagement','javaXml','javaSelector','javaTcp','javaOptions','javaAudioFormat','javaZipfs','javaMinecraftEntry','javaEc','minecraftLibraries','minecraftSupport','nioFilesystem','javaTls'):
        for field in ('code','result' if name!='nioFilesystem' else 'mask'):
            row=copy.deepcopy(baseline);row[name][field]=False;assert not m.previous_groups_verified(row);checks+=1
        for field in ('invoked','returned','localFramePushed','localFramePopped'):
            row=copy.deepcopy(baseline);row[name][field]=False;assert not m.previous_groups_verified(row);checks+=1
    for key in list(host):
        row=dict(host);row.pop(key);assert not m.game_verified(row);checks+=1
    for value in (b'{"code":0,"code":0}',b'{"x":NaN}',b'{"x":Infinity}'):
        try:m.strict(value)
        except ValueError:checks+=1
        else:raise AssertionError('Malformed JSON accepted')
    result=dict(schema=1,status='negative_only_game_console_reader_reference_passed',validator=binding(HERE/'record.py'),source=binding(__file__),baseline=binding(baselinepath),
        actualHostNativeReference=binding(hostpath),checks=checks,actualPriorGroupsAccepted=True,actualHostTitleRejectedAsNative=True,
        completeNativePositiveConstructed=False,hardwarePositiveAccepted=False,realFtpUsed=False,consoleTested=False,nativePlay=False)
    target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(report=str(target),checks=checks)))
if __name__=='__main__':main()
