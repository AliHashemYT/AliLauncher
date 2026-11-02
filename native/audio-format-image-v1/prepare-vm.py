"""Create one-member VM image-size update; preserve every completed old source."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
target=HERE/'build-vm.py';assert not target.exists()
text=(ROOT/'native/xml-image-v1/build-vm.py').read_text()
text=text.replace('hotspot-xml-vm-v1','hotspot-audio-format-vm-v1').replace('java-xml-image-v1','java-audio-format-image-v1').replace('gpu-java-window-build-1.35','gpu-java-window-build-1.40')
text=text.replace("old=read('hotspot-legacy-verifier-v1.json')", "old=read('hotspot-xml-vm-v1.json')")
text=text.replace("previousFeatureBuild=bind(ROOT/'artifacts/hotspot-legacy-verifier-v1.json')", "previousFeatureBuild=bind(ROOT/'artifacts/hotspot-xml-vm-v1.json')")
text=text.replace('zero-hotspot-primitives-xml.cpp','zero-hotspot-primitives-audio-format.cpp').replace('libhotspot-zero-xml.a','libhotspot-zero-audio-format.a').replace('xml-vm-candidate.elf','audio-format-vm-candidate.elf')
text=text.replace("scope='Same510-member enabled VM with exact source XML image size. Single primitives source constant changed,509 target members preserved. Strict link only; no target XML execution or logging stability claim.'", "status='strict_linked_audio_format_image_gate_with_preserved_vm',scope='Same510-member Zero VM with exact source audio-format image size. Single primitives source constant changed,509 target members preserved. Current1.40 registry/native/GPU/input/audio link retained. No target image execution, JIT or gameplay claim.'")
text=text.replace("print(json.dumps(dict(status=result['status'],report=str(target),vmMembers=510)))", "print(json.dumps(dict(status=result['status'],report=str(target),vmMembers=510)))")
target.write_text(text);print(target)
