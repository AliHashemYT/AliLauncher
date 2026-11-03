"""AliLauncher by AliHashemYT. Collect2.36 using the preserved log workflow."""
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game/collect.py'
text=source.read_text(encoding='utf8').replace('dev235','dev236').replace('minecraft263-game-build-v1.json','minecraft263-game-build-v236.json').replace('minecraft263-game-console','minecraft263-game236-console')
exec(compile(text,str(source)+'-derived236','exec'))
