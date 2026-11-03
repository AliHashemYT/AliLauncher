"""AliLauncher by AliHashemYT. Private2.38 packaging with full extraction."""
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game/package.py'
text=source.read_text(encoding='utf8').replace('dev235','dev238').replace('2.35','2.38')
text=text.replace('minecraft263-game-build-v1.json','minecraft263-game-build-v238.json').replace('minecraft263-game-checks-v1.json','minecraft263-game-checks-v238.json')
text=text.replace("'native/minecraft-263/game'","'native/minecraft-263/game238'")
anchor="    shutil.copytree(HERE/'game',stage/'sources/minecraft263-game',ignore=shutil.ignore_patterns('__pycache__'),dirs_exist_ok=True)";assert text.count(anchor)==1
text=text.replace(anchor,anchor+"\n    for revision in ['game236','game237','game238']:shutil.copytree(HERE/revision,stage/'sources'/('minecraft263-'+revision),ignore=shutil.ignore_patterns('__pycache__'),dirs_exist_ok=True)")
anchor="    for row in game['sources']:";assert text.count(anchor)==1
text=text.replace(anchor,"    retained=json.loads((ROOT/'artifacts/minecraft263-verifier-v237.json').read_text(encoding='utf8'))\n    for row in retained['sources']:\n        source=Path(row['path']);assert bind(source)==row\n        dest=stage/'sources/minecraft263-retained-verifier'/source.name;dest.parent.mkdir(exist_ok=True);shutil.copyfile(source,dest)\n"+anchor)
text=text.replace("ROOT/'docs/minecraft-26.3-real-client.md'","ROOT/'docs/minecraft263-dev238-bootstrap.md'")
exec(compile(text,str(source)+'-derived238','exec'))
