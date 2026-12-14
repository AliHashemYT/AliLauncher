"""AliLauncher by AliHashemYT. 2.67: game-c2.bin relinked with the 2.67 frontend objects (front/build_front.py).

The 2.63 recipe (native/mega263/build_c2.py) run on frontend267.json: the same four objects are swapped into the
2.62 game-c2 link, so game-c2.bin and eboot.bin run identical launcher code (including the 2.67 store change).
"""
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
M263 = ROOT / 'native/mega263'
source = M263 / 'build_c2.py'
text = source.read_text(encoding='utf8')


def once(a, b):
    global text
    assert text.count(a) == 1, a
    text = text.replace(a, b)


once("\nHERE = Path(__file__).resolve().parent\n", "\nHERE = Path(" + repr(str(M263)) + ")\n")
once("receipt('frontend263.json')", "receipt('frontend267.json')")
once("output('alilauncher-c2-game263')", "output('alilauncher-c2-game267')")
once("'link-c2-263'", "'link-c2-267'")
once("report('game-c2-263.json'", "report('game-c2-267.json'")
exec(compile(text, str(source), 'exec'), {'__name__': '__main__', '__file__': str(source), 'source': source})
