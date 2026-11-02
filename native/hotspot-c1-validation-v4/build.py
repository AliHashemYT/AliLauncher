from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
text=(ROOT/'native/hotspot-c1-validation-v1/build.py').read_text(encoding='utf-8').replace('hotspot-c1-validation-v1','hotspot-c1-validation-v4')
exec(compile(text,str(__file__),'exec'))
