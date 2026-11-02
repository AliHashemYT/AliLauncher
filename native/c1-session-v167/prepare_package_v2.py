"""Bind the final, stronger validation revision without overwriting drafts."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
text=(HERE/'package.py').read_text(encoding='utf-8').replace('hotspot-c1-validation-v7.json','hotspot-c1-validation-v8.json')
text=text.replace('c1-standalone-build-1.67-v1.json','c1-standalone-build-1.67-v2.json').replace('c1-standalone-package-1.67-v1.json','c1-standalone-package-1.67-v2.json')
target=HERE/'package-v2.py';assert not target.exists();target.write_text(text,encoding='utf-8')
text=(HERE/'package-with-runtime.py').read_text(encoding='utf-8').replace("with_name('package.py')","with_name('package-v2.py')")
target=HERE/'package-with-runtime-v2.py';assert not target.exists();target.write_text(text,encoding='utf-8')
text=(HERE/'stage.py').read_text(encoding='utf-8').replace('c1-standalone-package-1.67-v1.json','c1-standalone-package-1.67-v2.json').replace('c1-standalone-delivery-1.67-v1.json','c1-standalone-delivery-1.67-v2.json')
target=HERE/'stage-v2.py';assert not target.exists();target.write_text(text,encoding='utf-8')
print('Prepared final v2 package/upload variants; old candidate and drafts preserved')
