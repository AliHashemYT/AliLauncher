"""AliLauncher by AliHashemYT. The 26.4 start classes of 2.74: those of 2.73 with the changed ones of game25/."""
from pathlib import Path
import importlib.util
HERE = Path(__file__).resolve().parent
NEW = HERE / 'game25'
spec = importlib.util.spec_from_file_location('sources273', HERE.parent / 'mega273/sources.py')
older = importlib.util.module_from_spec(spec); spec.loader.exec_module(older)
def sources(): return {**older.sources(), **{p.name: p for p in sorted(NEW.glob('*.java'))}}
