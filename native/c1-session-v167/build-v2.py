"""Use completed v8 validation, preserving the undelivered v7-linked candidate."""
from pathlib import Path
text=Path(__file__).with_name('build.py').read_text(encoding='utf-8')
text=text.replace('hotspot-c1-validation-v7.json','hotspot-c1-validation-v8.json')
text=text.replace('c1-standalone-build-1.67-v1.json','c1-standalone-build-1.67-v2.json')
text=text.replace("+[bind(__file__)]","+[bind(__file__),bind(HERE/'build.py')]")
exec(compile(text,str(__file__),'exec'))
