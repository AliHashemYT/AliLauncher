"""Validate dependencies for the physical failures against the extracted candidate."""
import json
import re
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'launcher-v251'))
from common import ROOT, bind, output, report, run


def verify(stage):
    game = json.loads((ROOT/'artifacts/minecraft263-game256.json').read_text())
    desktop = json.loads((ROOT/'artifacts/desktop256.json').read_text())
    image = stage/'jre25/lib/modules'
    assert bind(image)['sha256']==desktop['image']['sha256']==game['preflight'][0]['file']['sha256']
    out = output('menu-deps256')
    tool = ROOT/'.deps/jdk25-host/jdk-25.0.1+8/bin/jimage.exe'
    result = run([tool,'list',image],out,'list-packaged-image')
    available = set(Path(result['log']['path']).read_text(encoding='utf8').split())
    relevant = {'icu4j','commons-compress','commons-lang3','log4j-core','authlib'}
    findings = {}
    # Limit this gate to the text, bean and authentication libraries on the client route.
    # The full JNA desktop/window and dedicated-server Swing APIs require separate ports.
    names = re.compile(rb'java/(?:awt/font|beans)/[A-Za-z0-9_$]+')
    for row in game['preflight']:
        jar = Path(row['file']['path'])
        artifact = jar.name.rsplit('-',1)[0]
        if artifact not in relevant: continue
        assert bind(jar)==row['file']
        refs = set()
        with zipfile.ZipFile(jar) as z:
            for entry in z.namelist():
                if entry.endswith('.class'): refs.update(match.decode() for match in names.findall(z.read(entry)))
        missing = {ref for ref in refs if ref+'.class' not in available}
        if missing: raise RuntimeError(f'{artifact}: missing {sorted(missing)}')
        findings[artifact] = sorted(refs)
    assert findings.keys()==relevant and 'java/awt/font/NumericShaper' in findings['icu4j']
    report('menu-deps256.json',dict(imageSha256=desktop['image']['sha256'],jarReferences=findings,
                                   missing=[],hostOnly=True))


if __name__=='__main__':
    verify(Path(sys.argv[1]))
