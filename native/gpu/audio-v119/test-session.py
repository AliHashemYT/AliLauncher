"""Run the exact new joined Java worker through the real desktop AL reference."""
from pathlib import Path
path=Path(__file__).parent/'test-java.py'
source=path.read_text()
assert source.count('Ps4JavaOpenALProbe')==2
source=source.replace('Ps4JavaOpenALProbe','Ps4JavaAudioSession')
anchor="'-d',classes,fixture]";assert source.count(anchor)==1
source=source.replace(anchor,"'-d',classes,fixture,Path(__file__).parent/'Ps4JavaAudioSession.java']")
anchor='add(__file__);java=read';assert source.count(anchor)==1
source=source.replace(anchor,"add(__file__);add(Path(__file__).parent/'test-java.py');add(Path(__file__).parent/'Ps4JavaAudioSession.java');java=read")
source=source.replace('lwjgl-openal-java-reference-1.19','lwjgl-openal-session-reference-1.19').replace('openal-lwjgl-java-reference-1.19.json','openal-lwjgl-session-reference-1.19.json')
exec(compile(source,str(Path(__file__).resolve()),'exec'))
