from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
text=(ROOT/'native/hotspot-c1-validation-v1/build.py').read_text(encoding='utf-8')
text=text.replace('hotspot-c1-validation-v1','hotspot-c1-validation-v3')
exec(compile(text,str(__file__),'exec'))
