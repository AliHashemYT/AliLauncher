"""Create version-private1.23 recipes, preserving every delivered1.22 byte."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
copies={
 'window-delivery':['package.py','stage.py','record.py','schema-reference.py','stb_gates.py'],
 'audio':['test-link.py','test-scoped-link.py','test-startup-link.py','test-dispatch-link.py','test-shutdown.py','test-tls.py'],
 'elf-fast':['elf_fast.py'],
 'stb':['stb_session.cpp','stb_session.h','observer_reference.cpp','test-observer.py'],
 'stb-delivery':['stb_receipt.py','test-stb-receipt.py'],
}
for name,names in copies.items():
 source=ROOT/'native/gpu'/f'{name}-v122';target=ROOT/'native/gpu'/f'{name}-v123';target.mkdir(exist_ok=True)
 for n in names:
  dest=target/n;assert not dest.exists(),dest
  text=(source/n).read_text().replace('1.22','1.23').replace('v122','v123')
  for artifact in ['gpu-stb-runtime-build','gpu-stb-runtime-reference','gpu-stb-java-reference']:
   text=text.replace(artifact+'-1.23.json',artifact+'-1.22.json')
  dest.write_text(text)
if not (ROOT/'native/gpu/stb-v123/reference').exists():
 import shutil
 shutil.copytree(ROOT/'native/gpu/stb-v122/reference',ROOT/'native/gpu/stb-v123/reference')
print('Private1.23 copies prepared')
