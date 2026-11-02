"""Bundle the JNI exception-cleanup fix into the standalone C1 validation."""
from pathlib import Path
source=Path(__file__).with_name('build-v3.py')
text=source.read_text(encoding='utf-8')
text=text.replace("text=text.replace('hotspot-c1-validation-v3.json','hotspot-c1-validation-v4.json')","text=text.replace('hotspot-c1-validation-v3.json','hotspot-c1-validation-v5.json')")
text=text.replace('c1-standalone-build-1.65-v3.json','c1-standalone-build-1.65-v4.json')
exec(compile(text,str(__file__),'exec'))
