"""AliLauncher by AliHashemYT: isolated 0.13 PKG, not a launcher upgrade."""
import sys,pathlib
P=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent))
from common import *
b=json.loads((ROOT/'artifacts/java25-lwjgl343-build-v013.json').read_text(encoding='utf8'))
assert b['appVersion']=='0.13' and not b['nativeDrawingHelperLinked']
for row in [*b['sources'],*b['shaderBinaries']]:assert bind(row['path'])==row,'Rebuild changed source before packaging'
assert b['sourceContext']['revisionSourcesTracked'] and not b['sourceContext']['trackedWorktreeDirty'],'Commit/rebuild the real candidate first'
text=(P.parent/'package_java25_lwjgl.py').read_text(encoding='utf8')
for a,b in [('java25-lwjgl343-build-v1.json','java25-lwjgl343-build-v013.json'),('java25-lwjgl343-package-v1.json','java25-lwjgl343-package-v013.json'),("output('java25-lwjgl343-package')","output('java25-lwjgl343-v013-package')"),('0.12','0.13'),('PORT-CHECK-0.13.txt','v013/PORT-CHECK.txt')]:
    assert a in text,a
    text=text.replace(a,b)
exec(compile(text,str(P.parent/'package_java25_lwjgl.py')+'[v013]','exec'),globals())
r=ROOT/'artifacts/java25-lwjgl343-package-v013.json'
shutil.copyfile(r,out/'package.json')
