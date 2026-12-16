"""AliLauncher by AliHashemYT. Which mods does the launcher choose for every Fabric version of versions.ini? (Modrinth, PC)"""
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import build_generic17  # noqa: E402,F401  (sets the path of common)
import mods_for  # noqa: E402

root = Path('G:/OrbisCraft-Builds/generic17-host/survey/root')
shutil.rmtree(root.parent, ignore_errors=True)
for line in (HERE.parent / 'versions.ini').read_text().splitlines():
    if line.startswith('#') or not line.endswith(' fabric'):
        continue
    v = line.split()[0]
    i = root / 'instances' / ('i-' + v.replace('.', '-'))
    (i / 'game').mkdir(parents=True)
    (i / 'instance.ini').write_text(f'schema=1\nid={i.name}\nname={v}\nminecraft={v}\nloader=vanilla\nheapMiB=2048\n', newline='\n')
    (i / 'port17-instance.ini').write_text(f'schema=1\nminecraft={v}\nnativeJava=17\nfreshProfile=true\n', newline='\n')
    print('  ', ', '.join(mods_for.install(v, i)), flush=True)
