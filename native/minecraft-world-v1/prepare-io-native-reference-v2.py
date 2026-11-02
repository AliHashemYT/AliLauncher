from pathlib import Path
HERE=Path(__file__).resolve().parent;p=HERE/'test-world-io-native-v2.py';assert not p.exists();t=(HERE/'test-world-io-native.py').read_text().replace('minecraft-world-io-native-reference-v1','minecraft-world-io-native-reference-v2')
t=t.replace("common=['-I',include","common=['-D_FILE_OFFSET_BITS=64','-I',include")
p.write_text(t)
