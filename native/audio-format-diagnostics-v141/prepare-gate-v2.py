"""Compare the copied module's bytes/hash while checking each location separately."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
target=HERE/'delivery-gate-v2.py';assert not target.exists()
text=(HERE/'delivery-gate.py').read_text()
before="subset['desktopJmod']==image['moduleArchives']['java.desktop']"
assert text.count(before)==1
text=text.replace(before,"all(subset['desktopJmod'][key]==image['moduleArchives']['java.desktop'][key] for key in ('bytes','sha256'))")
target.write_text(text)
folder=ROOT/'native/gpu/window-delivery-v141';target=folder/'stb_gates_audio_format_v7.py';assert not target.exists()
text=(folder/'stb_gates_audio_format_v6.py').read_text();assert text.count('native/audio-format-diagnostics-v141/delivery-gate.py')==1
target.write_text(text.replace('native/audio-format-diagnostics-v141/delivery-gate.py','native/audio-format-diagnostics-v141/delivery-gate-v2.py'))
target=folder/'stage-audio-format-v8.py';assert not target.exists()
target.write_text((folder/'stage-audio-format-v7.py').read_text().replace('stb_gates_audio_format_v6.py','stb_gates_audio_format_v7.py'))
target=HERE/'preflight-session-metadata-v3.py';assert not target.exists()
target.write_text((HERE/'preflight-session-metadata-v2.py').read_text().replace('stb_gates_audio_format_v6.py','stb_gates_audio_format_v7.py').replace('audio-format-session-metadata-preflight-v141-v2.json','audio-format-session-metadata-preflight-v141-v3.json'))
print('Created copied-module identity correction; previous gate/projections preserved.')
