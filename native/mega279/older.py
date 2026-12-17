"""AliLauncher - created and maintained by AliHashemYT. The 2.74 recipes with the few lines 2.75 changes."""
from pathlib import Path
NATIVE = Path(__file__).resolve().parents[1]


def once(t, a, b):
    assert t.count(a) == 1, (t.count(a), a); return t.replace(a, b)


def recipe(name, pairs, folder=None):
    """The globals of a recipe of native/mega274 after the changes; it is loaded, not started."""
    path = NATIVE / 'mega274' / name; text = path.read_text(encoding='utf8')
    for a, b in pairs: text = once(text, a, b)
    scope = {'__name__': 'recipe275', '__file__': str(path)}; exec(compile(text, str(path), 'exec'), scope); return scope
