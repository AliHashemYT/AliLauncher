"""AliLauncher by AliHashemYT. The 26.4 start classes of 2.73: those of 2.71 with the changed and new ones of game25/."""
from pathlib import Path
import shutil
HERE = Path(__file__).resolve().parent
OLD = HERE.parent / 'mega271/game25'
NEW = HERE / 'game25'


def sources():
    return {**{p.name: p for p in sorted(OLD.glob('*.java'))}, **{p.name: p for p in sorted(NEW.glob('*.java'))}}


def merged(folder, fixed=True):
    if folder.exists(): shutil.rmtree(folder)
    folder.mkdir(parents=True)
    for name, p in (sources() if fixed else {p.name: p for p in OLD.glob('*.java')}).items(): shutil.copyfile(p, folder / name)
    return folder
