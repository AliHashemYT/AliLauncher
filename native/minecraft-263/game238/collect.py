"""AliLauncher by AliHashemYT. Read-only, build-correlated2.38 evidence."""
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game/collect.py'
text=source.read_text(encoding='utf8').replace('dev235','dev238').replace('minecraft263-game-build-v1.json','minecraft263-game-build-v238.json').replace('minecraft263-game-console','minecraft263-game238-console')
exec(compile(text,str(source)+'-derived238','exec'))
