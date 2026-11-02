"""Prepare metadata-only early gates; never supply their cache to staging."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
for old,new in [('preflight-session-metadata-v3.py','preflight-session-metadata.py'),('preflight-package-metadata.py','preflight-package-metadata.py')]:
 p=ROOT/'native/zipfs-diagnostics-v142'/new;assert not p.exists()
 t=(ROOT/'native/audio-format-diagnostics-v141'/old).read_text()
 t=t.replace('1.40','OLD_VERSION').replace('1.41','1.42').replace('v140','OLDTAG').replace('v141','v142').replace('OLD_VERSION','1.41').replace('OLDTAG','v141')
 t=t.replace('audio-format','zipfs').replace('audio_format','zipfs').replace('audioFormatPayloads','zipfsPayloads').replace('stb_gates_zipfs_v7.py','stb_gates_zipfs_v1.py')
 p.write_text(t)
 print(p)
