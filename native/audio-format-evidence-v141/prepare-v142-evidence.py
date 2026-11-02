"""Prepare isolated1.42 bounded evidence capture; never control the console."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
folder=ROOT/'native/zipfs-evidence-v142';assert not folder.exists();folder.mkdir()
t=(ROOT/'native/audio-format-evidence-v141/capture.py').read_text().replace('1.41','1.42').replace('v141','v142').replace("'javaAudioFormat','workerJoined'","'javaAudioFormat','javaZipfs','workerJoined'")
(folder/'capture.py').write_text(t)
print(folder/'capture.py')
