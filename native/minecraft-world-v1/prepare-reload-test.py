"""New immutable reload test using a copy of the completed host world fixture."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
old=HERE/'test-world-host.py';new=HERE/'test-world-reload.py';assert not new.exists()
t=old.read_text().replace('minecraft-world-host-v1','minecraft-world-reload-v1')
t=t.replace('import hashlib,json,os,subprocess,zipfile','import hashlib,json,os,subprocess,zipfile,shutil')
a="(game/'options.txt').write_text(";assert t.count(a)==1
t=t.replace(a,"previous=json.loads((ROOT/'artifacts/minecraft-world-host-v1.json').read_text());assert previous['worldAndSaveVerifiedOnHost'];shutil.copytree(Path(previous['outputDirectory'])/'game/saves',game/'saves')\n "+a)
t=t.replace("'actual_signed_host_world_and_save_passed'","'actual_signed_host_saved_world_reloaded_and_saved'")
new.write_text(t);print(str(new))
