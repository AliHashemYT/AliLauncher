"""Create the isolated exact-image-size VM update for the seven-module image."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
target=HERE/'build-vm.py';assert not target.exists()
text=(ROOT/'native/audio-format-image-v1/build-vm-v2.py').read_text()
text=text.replace('hotspot-audio-format-vm-v1','@NEW_VM@').replace('hotspot-xml-vm-v1','hotspot-audio-format-vm-v1').replace('@NEW_VM@','hotspot-zipfs-vm-v1')
text=text.replace('java-audio-format-image-v2','java-zipfs-image-v2').replace('gpu-java-window-build-1.40','gpu-java-window-build-1.41')
text=text.replace('zero-hotspot-primitives-audio-format.cpp','zero-hotspot-primitives-zipfs.cpp').replace('libhotspot-zero-audio-format.a','libhotspot-zero-zipfs.a').replace('audio-format-vm-candidate.elf','zipfs-vm-candidate.elf')
text=text.replace('strict_linked_audio_format_image_gate_with_preserved_vm','strict_linked_zipfs_image_gate_with_preserved_vm').replace('source audio-format image size','source seven-module ZIP-provider image size').replace('Current1.40 registry/native/GPU/input/audio link retained','Current1.41 registry/native/GPU/input/audio link retained')
target.write_text(text);print(target)
