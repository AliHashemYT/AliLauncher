"""AliLauncher by AliHashemYT. Read-only build-correlated2.39 evidence."""
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game/collect.py'
text=source.read_text(encoding='utf8').replace('dev235','dev239').replace('minecraft263-game-build-v1.json','minecraft263-game-build-v239.json').replace('minecraft263-game-console','minecraft263-game239-console')
exec(compile(text,str(source)+'-derived239','exec'))
