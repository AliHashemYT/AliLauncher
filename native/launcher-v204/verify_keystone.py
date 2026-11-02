from common import ROOT,bind
from pathlib import Path
import json,zipfile

target=ROOT/'artifacts/launcher-keystone-reference-2.04-v3.json';assert not target.exists()
p=json.loads((ROOT/'artifacts/native-launcher-package-2.04-v6.json').read_text());tree=Path(p['outputDirectory'])/'extracted/uroot'
key=tree/'sce_sys/keystone';assert key.stat().st_size==96
assert bind(key)['sha256']=='d09eb8ab5f3b700164fc8ad85c54c2acbad71244e942aeedf7e3e7eb56408aac'
mods=list((tree/'runtime/fabric/fabulously-optimized-5.2.8/mods').glob('*.jar'));assert len(mods)==49
control=tree/'runtime/fabric/fabulously-optimized-5.2.8/mods/Controlify-1.6.0+1.20.jar';assert bind(control)['sha256']=='dc15458c8b628ae500533cab988122512ab58c0206ee49e253db837dbfa35eb7'
pool=json.loads((ROOT/'artifacts/launcher-archive-pool-1.99-v2.json').read_text())
for name,row in pool['payloads'].items():assert bind(tree/name)['sha256']==row['sha256']
font=tree/'launcher/font.bin';assert font.stat().st_size==137317
target.write_text(json.dumps(dict(schema=1,status='extracted_own_app_key_FO_Controlify_archive_pool_and_font_preserved',package=p['package'],keystoneBytes=96,keystoneSha256=bind(key)['sha256'],foModJars=49,archivePoolClasses=len(pool['payloads']),loadingFontBytes=font.stat().st_size,physicalPs4Verified=False),indent=2)+'\n');print(target)
