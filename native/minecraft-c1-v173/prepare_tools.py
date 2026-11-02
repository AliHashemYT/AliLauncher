"""Derive additive delivery/evidence tooling, preserving the prior scripts."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
OLD = ROOT / 'native/minecraft-c1-v172'

def main():
    names = ['package.py', 'package-with-runtime.py', 'stage.py', 'collect.py', 'evidence.py', 'test_evidence.py']
    for name in names:
        target = HERE / name
        assert not target.exists()
        text = (OLD / name).read_text().replace('v172', 'v173').replace('1.72', '1.73')
        if name == 'package.py':
            text = text.replace('minecraft-c1-build-1.73-v3.json', 'minecraft-c1-build-1.73-v1.json')
            text = text.replace('minecraft-c1-reference-1.73-v1.json', 'minecraft-c1-reference-1.73-v2.json')
            text = text.replace("purpose='Interactive", "purpose='Fixes confirmed1.72 ECANCELED worker sentinel before Java; preserves the bundled normal-mode changes. Interactive")
            text = text.replace('requested internal pthread-object pool4MiB', 'requested internal pthread-object pool4MiB')
            text = text.replace('OrbisCraft Minecraft JIT 1.73\\nNormal', 'OrbisCraft Minecraft JIT 1.73\\nCorrects1.72 startup cancellation before Java. Preserves its resource/audio changes, whose console behavior is still pending. Normal')
            needle = "for name in ['c1-console-1.68-success-v1.json'"
            assert text.count(needle) == 1
            text = text.replace(needle, "for name in ['minecraft-c1-1.72-outcome-v1.json','c1-console-1.68-success-v1.json'")
        target.write_text(text)
    text = (HERE / 'verify.py').read_text()
    text = text.replace('minecraft-c1-reference-1.73-v1.json', 'minecraft-c1-reference-1.73-v2.json')
    text = text.replace("label = Path(old['log']['path']).stem", "label = Path(old['log']['path']).stem\n        if old.get('cwd'): label += '-' + Path(old['cwd']).name")
    text = text.replace("bind(HERE / 'worker_reference.c'), bind(__file__)", "bind(HERE / 'worker_reference.c'), bind(__file__), bind(HERE / 'verify.py')")
    target = HERE / 'verify_v2.py'; assert not target.exists(); target.write_text(text)

if __name__ == '__main__': main()
