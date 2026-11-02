"""Use the checked CompiledMethod type, keeping the failed v1 attempt intact."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
text=(ROOT/'native/hotspot-c1-validation-v1/build.py').read_text(encoding='utf-8')
text=text.replace('hotspot-c1-validation-v1','hotspot-c1-validation-v2')
old="assert a['checks']==b['checks']==144"
text=text.replace(old,"assert a['checksum']==b['checksum']==-42015391744;assert a['checks']==b['checks']==144")
exec(compile(text,str(__file__),'exec'))
