"""AliLauncher by AliHashemYT. Isolated2.36 packaging, frozen2.35 recipe."""
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game/package.py'
text=source.read_text(encoding='utf8').replace('dev235','dev236').replace('2.35','2.36')
text=text.replace('minecraft263-game-build-v1.json','minecraft263-game-build-v236.json').replace('minecraft263-game-checks-v1.json','minecraft263-game-checks-v236.json')
text=text.replace("'native/minecraft-263/game'","'native/minecraft-263/game236'")
anchor="    shutil.copytree(HERE/'game',stage/'sources/minecraft263-game',ignore=shutil.ignore_patterns('__pycache__'),dirs_exist_ok=True)"
assert text.count(anchor)==1
text=text.replace(anchor,anchor+"\n    shutil.copytree(HERE/'game236',stage/'sources/minecraft263-game236',ignore=shutil.ignore_patterns('__pycache__'),dirs_exist_ok=True)")
text=text.replace("ROOT/'docs/minecraft-26.3-real-client.md'","ROOT/'docs/minecraft263-dev236-startup-fix.md'")
exec(compile(text,str(source)+'-derived236','exec'))
