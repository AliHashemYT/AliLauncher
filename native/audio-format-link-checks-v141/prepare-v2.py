"""Select the actual new VM/image in the inherited compiled-verifier inspection."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;target=HERE/'test-verifier-link-v2.py';assert not target.exists()
text=(HERE/'test-verifier-link.py').read_text()
assert text.count('hotspot-xml-vm-v1.json')==1
target.write_text(text.replace('hotspot-xml-vm-v1.json','hotspot-audio-format-vm-v1.json'))
print(target)
