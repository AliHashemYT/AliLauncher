"""AliLauncher by AliHashemYT. PC runs with mods: the packaged launcher service picks and installs them itself."""
import json
import os
import subprocess
from pathlib import Path

from common import JDK, ROOT

HERE = Path(__file__).resolve().parent


def install(version, instance):
    """Returns the names of the jars that the launcher chose."""
    package = json.loads((ROOT / 'artifacts/alilauncher-dev270-package-v1.json').read_text(encoding='utf8'))
    jar = json.loads((ROOT / 'artifacts/frontend271.json').read_text(encoding='utf8'))['jar']['path']
    classes = instance.parents[2] / 'pick-classes'
    env = {k: v for k, v in os.environ.items() if k not in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'CLASSPATH')}
    subprocess.run([str(JDK / 'javac.exe'), '-encoding', 'UTF-8', '-cp', jar, '-d', str(classes), str(HERE / 'PickMods.java')], check=True, env=env)
    for name in ('mods', 'config', 'saves', 'resourcepacks', 'shaderpacks'):
        (instance / 'game' / name).mkdir(parents=True, exist_ok=True)
    r = subprocess.run([str(JDK / 'java.exe'), '-cp', str(classes) + os.pathsep + jar, 'org.ps4java.services.PickMods',
                        str(Path(package['outputDirectory']) / 'extracted/uroot'), str(instance.parents[1]), instance.name], capture_output=True, text=True, env=env)
    print(version, r.stdout.strip()[-900:], r.stderr.strip()[-900:], flush=True)
    assert r.returncode == 0
    return sorted(p.name for p in (instance / 'game/mods').glob('*.jar'))
