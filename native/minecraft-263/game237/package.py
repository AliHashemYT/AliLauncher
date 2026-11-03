"""AliLauncher by AliHashemYT. Private2.37 packaging from verified recipe."""
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game/package.py'
text=source.read_text(encoding='utf8').replace('dev235','dev237').replace('2.35','2.37')
text=text.replace('minecraft263-game-build-v1.json','minecraft263-game-build-v237.json').replace('minecraft263-game-checks-v1.json','minecraft263-game-checks-v237.json')
text=text.replace("'native/minecraft-263/game'","'native/minecraft-263/game237'")
anchor="    shutil.copytree(HERE/'game',stage/'sources/minecraft263-game',ignore=shutil.ignore_patterns('__pycache__'),dirs_exist_ok=True)";assert text.count(anchor)==1
text=text.replace(anchor,anchor+"\n    for revision in ['game236','game237']:shutil.copytree(HERE/revision,stage/'sources'/('minecraft263-'+revision),ignore=shutil.ignore_patterns('__pycache__'),dirs_exist_ok=True)")
text=text.replace("ROOT/'docs/minecraft-26.3-real-client.md'","ROOT/'docs/minecraft263-dev237-verifier.md'")
exec(compile(text,str(source)+'-derived237','exec'))
